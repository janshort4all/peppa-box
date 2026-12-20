"""Einstellungen der Peppa Box (Lautstärke-Grenzen, Ruhezeit, Auto-Aus) und kleine Laufzeit-Dateien.

Gemeinsam genutzt vom Player (führt die Automatik aus) und von der Eltern-Seite (ändert die Werte).
Nur Standardbibliothek.

  Einstellungen   ~/.config/peppa-box/einstellungen.json   bleibt bei Updates und Neustarts erhalten,
                  liegt nur auf dem Pi (nicht im Repository)
  Laufzeit        /dev/shm/peppa-box-<name>.json            im Arbeitsspeicher (schont die SD-Karte),
                  nach einem Neustart der Box weg: Schlummer-Timer, "Ruhezeit ausgesetzt", Status

Für Tests lassen sich die Orte umlenken: HOME und PEPPA_LAUF_DIR.
"""
import datetime
import json
import os
import re
import time

LAUF = os.environ.get("PEPPA_LAUF_DIR", "/dev/shm")

AUSGABEN = ("kopfhoerer", "lautsprecher")

STANDARD = {
    # Höchstlautstärke und Startlautstärke je Ausgang, in Prozent des Reglers (wie alsamixer -M)
    "lautstaerke": {
        "kopfhoerer": {"max": 60, "start": 30},
        "lautsprecher": {"max": 70, "start": 40},
    },
    # Ruhezeit (Abendmodus): "leiser" = Lautstärke höchstens leise_max, "aus" = keine Musik
    "ruhezeit": {"an": False, "von": "19:30", "bis": "06:30", "modus": "leiser", "leise_max": 25},
    # Box ausschalten, wenn so lange nichts gespielt wird. Standard aus, damit sie nicht mitten in
    # einer Wartung (Update, Test) von selbst herunterfährt.
    "auto_aus": {"an": False, "minuten": 30},
    # Sparzustand (Ein-Taste 2 s halten, oder Auto-Aus): WLAN, Raspotify, Player und Eltern-Seite sind aus,
    # nur die Ein-Taste wird beachtet. Nach dieser Zeit schaltet sich die Box ganz aus (Akku schonen).
    "sparzustand": {"aus_nach_h": 6},
    # Bedienung am Gerät (Touchfelder, Drehknopf, Kopfhörer-Erkennung)
    "bedienung": {
        # MPR121: Berührung zählt, wenn der Messwert um so viel unter der Grundlinie liegt;
        # kleiner = empfindlicher. Loslassen muss kleiner sein als Berühren.
        "touch_schwelle": 8,
        "touch_loslassen": 4,
        # welche Elektrode (E0 ... E3 des MPR121) welches Feld ist (Verdrahtungsplan 08.11.2026)
        "felder": {"zurueck": 0, "play": 1, "vor": 2, "schlaf": 3},
        "drehknopf_schritt": 2,               # Prozent je Raste
        "drehknopf_umkehren": False,          # falls rechts herum leiser wird
        "kopfhoerer_erkennung": True,
        "klinke_eingesteckt_bei": "hoch",     # Pegel an P26 bei eingestecktem Stecker
        # Klick beim Antippen von zurück, Play und vor: Prozent der Aufnahme (klaenge/klick.wav), 0 = aus
        "klick": 30,
        # Töne beim Halten der Ein-Taste (Spieluhr bis zum Sparzustand, Ticken bis „ganz aus“)
        "haltetoene": True,
    },
    # Klang des Lautsprechers: Equalizer mit 10 Bändern (31 Hz … 16 kHz), je -24 … +6 dB (klang.py)
    "klang": {"baender": [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]},
    # Etiketten für die Karten. format: "einschub" = Cover 60 × 60 mm zum Ausschneiden, papier "a4" (12 pro Blatt,
    # Druck zu Hause) oder "10x15" (2 pro Fotoabzug)
    # (Karte mit Schiebeplatte, seit 20.12.2026); "sticker" = alte Karte, Freiform-Sticker. Die übrigen Werte gelten
    # nur für "sticker" (Bogen 90 × 140 mm): Kantenlänge,
    # Mindestabstand zum Bogenrand und zwischen den Stickern (Annahmen, mit dem Testbogen prüfen),
    # weißer Rand um das Cover (Schnittzugabe) und Eckenradius, alles in Millimetern
    "etikett": {"format": "einschub", "papier": "a4", "groesse_mm": 40, "rand_mm": 3, "abstand_mm": 4, "weiss_mm": 0.5, "ecke_mm": 3},
}
KLANG_MIN_DB, KLANG_MAX_DB = -24, 6

FELDER = ("zurueck", "play", "vor", "schlaf")
MIN_LAUT = 5                                  # darunter ist die Box praktisch stumm
ZEIT = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
_cache = {"mtime": None, "daten": None}


def pfad():
    return os.path.join(os.path.expanduser("~/.config/peppa-box"), "einstellungen.json")


# ---------------------------------------------------------------- Prüfen und Zusammenführen

def _ganzzahl(wert, name, lo, hi):
    if isinstance(wert, bool) or not isinstance(wert, (int, float)) or wert != int(wert):
        raise ValueError(f"{name}: ganze Zahl erwartet")
    wert = int(wert)
    if not lo <= wert <= hi:
        raise ValueError(f"{name}: erlaubt sind {lo} bis {hi}")
    return wert


def _zahl(wert, name, lo, hi):
    """Kommazahl (z. B. Millimeter), auf 0,1 gerundet."""
    if isinstance(wert, bool) or not isinstance(wert, (int, float)) or wert != wert:
        raise ValueError(f"{name}: Zahl erwartet")
    if not lo <= wert <= hi:
        raise ValueError(f"{name}: erlaubt sind {lo:g} bis {hi:g}")
    return round(float(wert), 1)


def _zeit(wert, name):
    if not isinstance(wert, str) or not ZEIT.match(wert):
        raise ValueError(f"{name}: Uhrzeit im Format HH:MM erwartet")
    return wert


def _wahrheit(wert, name):
    if not isinstance(wert, bool):
        raise ValueError(f"{name}: an/aus erwartet")
    return wert


def bereinigen(neu, basis):
    """Legt die Änderungen `neu` (auch nur ein Teil) über `basis`, prüft alles und gibt das Ergebnis
    zurück. Wirft ValueError mit deutschem Text bei ungültigen Werten; `basis` bleibt unverändert."""
    if not isinstance(neu, dict):
        raise ValueError("Einstellungen: Objekt erwartet")
    erg = json.loads(json.dumps(basis))

    laut = neu.get("lautstaerke")
    if laut is not None:
        if not isinstance(laut, dict):
            raise ValueError("lautstaerke: Objekt erwartet")
        for aus, werte in laut.items():
            if aus not in AUSGABEN or not isinstance(werte, dict):
                raise ValueError(f"lautstaerke: unbekannter Ausgang '{aus}'")
            for k, v in werte.items():
                if k not in ("max", "start"):
                    raise ValueError(f"lautstaerke.{aus}: unbekannter Wert '{k}'")
                erg["lautstaerke"][aus][k] = _ganzzahl(v, f"Lautstärke {aus} {k}", MIN_LAUT, 100)
    for aus in AUSGABEN:                      # Start nie über dem Maximum
        z = erg["lautstaerke"][aus]
        z["start"] = min(z["start"], z["max"])

    ruhe = neu.get("ruhezeit")
    if ruhe is not None:
        if not isinstance(ruhe, dict):
            raise ValueError("ruhezeit: Objekt erwartet")
        for k, v in ruhe.items():
            if k == "an":
                erg["ruhezeit"]["an"] = _wahrheit(v, "Ruhezeit an")
            elif k in ("von", "bis"):
                erg["ruhezeit"][k] = _zeit(v, f"Ruhezeit {k}")
            elif k == "modus":
                if v not in ("leiser", "aus"):
                    raise ValueError("Ruhezeit modus: 'leiser' oder 'aus' erwartet")
                erg["ruhezeit"]["modus"] = v
            elif k == "leise_max":
                erg["ruhezeit"]["leise_max"] = _ganzzahl(v, "Ruhezeit leise_max", MIN_LAUT, 100)
            else:
                raise ValueError(f"ruhezeit: unbekannter Wert '{k}'")
    if erg["ruhezeit"]["von"] == erg["ruhezeit"]["bis"]:
        raise ValueError("Ruhezeit: Beginn und Ende dürfen nicht gleich sein")

    auto = neu.get("auto_aus")
    if auto is not None:
        if not isinstance(auto, dict):
            raise ValueError("auto_aus: Objekt erwartet")
        for k, v in auto.items():
            if k == "an":
                erg["auto_aus"]["an"] = _wahrheit(v, "Auto-Aus an")
            elif k == "minuten":
                erg["auto_aus"]["minuten"] = _ganzzahl(v, "Auto-Aus minuten", 5, 240)
            else:
                raise ValueError(f"auto_aus: unbekannter Wert '{k}'")

    spar = neu.get("sparzustand")
    if spar is not None:
        if not isinstance(spar, dict):
            raise ValueError("sparzustand: Objekt erwartet")
        for k, v in spar.items():
            if k == "aus_nach_h":
                erg["sparzustand"]["aus_nach_h"] = _ganzzahl(v, "Sparzustand aus_nach_h", 1, 48)
            else:
                raise ValueError(f"sparzustand: unbekannter Wert '{k}'")

    bed = neu.get("bedienung")
    if bed is not None:
        if not isinstance(bed, dict):
            raise ValueError("bedienung: Objekt erwartet")
        ziel = erg["bedienung"]
        for k, v in bed.items():
            if k == "touch_schwelle":
                ziel[k] = _ganzzahl(v, "Touch-Schwelle", 2, 40)
            elif k == "touch_loslassen":
                ziel[k] = _ganzzahl(v, "Touch loslassen", 1, 39)
            elif k == "klick":
                ziel[k] = _ganzzahl(v, "Klick-Lautstärke", 0, 100)
            elif k == "drehknopf_schritt":
                ziel[k] = _ganzzahl(v, "Drehknopf-Schritt", 1, 10)
            elif k in ("drehknopf_umkehren", "kopfhoerer_erkennung", "haltetoene"):
                ziel[k] = _wahrheit(v, k)
            elif k == "klinke_eingesteckt_bei":
                if v not in ("hoch", "tief"):
                    raise ValueError("Klinke: 'hoch' oder 'tief' erwartet")
                ziel[k] = v
            elif k == "felder":
                if not isinstance(v, dict) or set(v) - set(FELDER):
                    raise ValueError("Felder: zurueck, play, vor, schlaf erwartet")
                felder = dict(ziel["felder"])
                for name, nr in v.items():
                    felder[name] = _ganzzahl(nr, f"Feld {name}", 0, 3)
                if sorted(felder.values()) != [0, 1, 2, 3]:
                    raise ValueError("Felder: jede Elektrode E0 bis E3 genau einmal vergeben")
                ziel["felder"] = felder
            else:
                raise ValueError(f"bedienung: unbekannter Wert '{k}'")
    klang = neu.get("klang")
    if klang is not None:
        if not isinstance(klang, dict) or set(klang) - {"baender"}:
            raise ValueError("klang: Objekt mit 'baender' erwartet")
        if "baender" in klang:
            v = klang["baender"]
            if not isinstance(v, list) or len(v) != 10:
                raise ValueError("Klang: 10 Bänder erwartet")
            erg["klang"]["baender"] = [_ganzzahl(x, "Klang-Band", KLANG_MIN_DB, KLANG_MAX_DB) for x in v]
    etikett = neu.get("etikett")
    if etikett is not None:
        if not isinstance(etikett, dict):
            raise ValueError("etikett: Objekt erwartet")
        grenzen = {"groesse_mm": ("Etikett-Größe", 20, 80), "rand_mm": ("Etikett-Bogenrand", 0, 20),
                   "abstand_mm": ("Etikett-Abstand", 0, 20), "weiss_mm": ("Etikett-Weißrand", 0, 3),
                   "ecke_mm": ("Etikett-Ecken", 0, 12)}
        for k, v in etikett.items():
            if k == "format":
                if v not in ("einschub", "sticker"):
                    raise ValueError("Etikett-Format: 'einschub' oder 'sticker'")
                erg["etikett"]["format"] = v
                continue
            if k == "papier":
                if v not in ("a4", "10x15"):
                    raise ValueError("Etikett-Papier: 'a4' oder '10x15'")
                erg["etikett"]["papier"] = v
                continue
            if k not in grenzen:
                raise ValueError(f"etikett: unbekannter Wert '{k}'")
            erg["etikett"][k] = _zahl(v, *grenzen[k])
        e = erg["etikett"]
        if e["groesse_mm"] > 90 - 2 * e["rand_mm"]:
            raise ValueError("Etikett: so groß passt es nicht auf den Bogen (90 mm breit, Rand abziehen)")
        if e["ecke_mm"] > e["groesse_mm"] / 2 - 1:
            raise ValueError("Etikett: Ecken zu rund für diese Größe")
    b = erg["bedienung"]
    if b["touch_loslassen"] >= b["touch_schwelle"]:
        b["touch_loslassen"] = max(1, b["touch_schwelle"] // 2)

    unbekannt = set(neu) - {"lautstaerke", "ruhezeit", "auto_aus", "sparzustand", "bedienung", "klang", "etikett"}
    if unbekannt:
        raise ValueError("Unbekannte Einstellung: " + ", ".join(sorted(unbekannt)))
    return erg


# ---------------------------------------------------------------- Laden und Speichern

def laden():
    """Aktuelle Einstellungen. Fehlt die Datei oder ist sie kaputt, gelten die Standardwerte.
    Wird nur neu gelesen, wenn sich die Datei geändert hat (der Player fragt jede Sekunde)."""
    p = pfad()
    try:
        mtime = os.stat(p).st_mtime_ns
    except OSError:
        return json.loads(json.dumps(STANDARD))
    if _cache["mtime"] == mtime and _cache["daten"] is not None:
        return json.loads(json.dumps(_cache["daten"]))
    try:
        with open(p, encoding="utf-8") as f:
            daten = bereinigen(json.load(f), STANDARD)
    except (OSError, ValueError):
        daten = json.loads(json.dumps(STANDARD))
    _cache.update(mtime=mtime, daten=daten)
    return json.loads(json.dumps(daten))


def speichern(aenderung):
    """Prüft `aenderung` (auch nur ein Teil), führt sie mit den bisherigen Werten zusammen und
    schreibt die Datei. Gibt die gespeicherten Einstellungen zurück, wirft ValueError bei Fehlern."""
    neu = bereinigen(aenderung, laden())
    p = pfad()
    os.makedirs(os.path.dirname(p), mode=0o700, exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(neu, f, indent=2, ensure_ascii=False)
    os.replace(tmp, p)
    _cache["mtime"] = None
    return neu


# ---------------------------------------------------------------- Ruhezeit

def _minuten(text):
    h, m = text.split(":")
    return int(h) * 60 + int(m)


def in_ruhezeit(cfg, jetzt):
    """Liegt `jetzt` (Sekunden seit 1970) im Zeitfenster der Ruhezeit? Das Fenster darf über
    Mitternacht gehen (19:30 bis 06:30). Ignoriert, ob die Ruhezeit ein- oder ausgeschaltet ist."""
    r = cfg["ruhezeit"]
    t = datetime.datetime.fromtimestamp(jetzt)
    jetzt_min = t.hour * 60 + t.minute
    von, bis = _minuten(r["von"]), _minuten(r["bis"])
    if von < bis:
        return von <= jetzt_min < bis
    return jetzt_min >= von or jetzt_min < bis


def naechstes_ende(cfg, jetzt):
    """Zeitpunkt (Sekunden seit 1970), zu dem die Ruhezeit das nächste Mal endet."""
    h, m = cfg["ruhezeit"]["bis"].split(":")
    t = datetime.datetime.fromtimestamp(jetzt).replace(hour=int(h), minute=int(m), second=0, microsecond=0)
    if t.timestamp() <= jetzt:
        t += datetime.timedelta(days=1)
    return t.timestamp()


def ruhezeit_aktiv(cfg, jetzt):
    """Ist jetzt Ruhezeit? Nur wenn eingeschaltet, im Zeitfenster und nicht für heute ausgesetzt."""
    if not cfg["ruhezeit"]["an"] or not in_ruhezeit(cfg, jetzt):
        return False
    ausgesetzt = lauf_lesen("ruhe") or {}
    return jetzt >= ausgesetzt.get("bis", 0)


def wirksames_max(cfg, ausgang, jetzt):
    """Höchstlautstärke, die gerade gilt: Grenze des Ausgangs, in der Ruhezeit ('leiser') niedriger."""
    grenze = cfg["lautstaerke"][ausgang]["max"]
    if ruhezeit_aktiv(cfg, jetzt) and cfg["ruhezeit"]["modus"] == "leiser":
        grenze = min(grenze, cfg["ruhezeit"]["leise_max"])
    return grenze


def musik_gesperrt(cfg, jetzt):
    """Ruhezeit mit Modus 'aus': dann wird keine Musik gestartet und laufende Musik pausiert."""
    return ruhezeit_aktiv(cfg, jetzt) and cfg["ruhezeit"]["modus"] == "aus"


# ---------------------------------------------------------------- Ganz aus: über das Ausschalten hinweg merken

def aus_pfad():
    """Liegt neben den Einstellungen (SD-Karte), nicht in /dev/shm: muss das Ausschalten überstehen."""
    return os.path.join(os.path.dirname(pfad()), "ausgeschaltet.json")


def aus_merken(grund, zeit=None):
    """Vor `systemctl poweroff`: Grund und Uhrzeit festhalten. Beim nächsten Start schreibt der Player sie ins
    Protokoll – so sieht man, ob die Box danach von selbst wieder angegangen ist (Befund 15.11.2026)."""
    p = aus_pfad()
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"grund": str(grund), "zeit": time.time() if zeit is None else zeit}, f, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, p)
    except OSError:
        pass


def aus_abholen():
    """Gemerktes Ausschalten lesen und löschen (einmal je Start). None, wenn es keins gibt."""
    p = aus_pfad()
    try:
        with open(p, encoding="utf-8") as f:
            daten = json.load(f)
    except (OSError, ValueError):
        daten = None
    try:
        os.remove(p)
    except OSError:
        pass
    if not isinstance(daten, dict) or not isinstance(daten.get("zeit"), (int, float)):
        return None
    return daten


# ---------------------------------------------------------------- Laufzeit-Dateien

def lauf_pfad(name):
    return os.path.join(LAUF, f"peppa-box-{name}.json")


def lauf_lesen(name):
    try:
        with open(lauf_pfad(name), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def lauf_schreiben(name, daten):
    p = lauf_pfad(name)
    try:
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(daten, f, ensure_ascii=False)
        os.replace(tmp, p)
    except OSError:
        pass


def lauf_loeschen(name):
    try:
        os.remove(lauf_pfad(name))
    except OSError:
        pass


def lauf_alter(name, jetzt=None):
    """Sekunden seit der letzten Änderung der Laufzeit-Datei, None wenn es sie nicht gibt.
    `jetzt` nur für Tests mit simulierter Uhr."""
    try:
        return max(0.0, (time.time() if jetzt is None else jetzt) - os.stat(lauf_pfad(name)).st_mtime)
    except OSError:
        return None


def lauf_beruehren(name):
    """Legt die Laufzeit-Datei an oder setzt ihre Zeit auf jetzt (z. B. 'Eltern-Seite ist offen')."""
    p = lauf_pfad(name)
    try:
        with open(p, "a"):
            os.utime(p)
    except OSError:
        pass
