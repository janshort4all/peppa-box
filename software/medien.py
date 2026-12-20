"""Eigene Audiodateien auf der Box (Konzept plan/KONZEPT_LOKALE_DATEIEN.md, Umsetzung 20.12.2026).

Ein *Inhalt* ist eine Sammlung hochgeladener Dateien in einer festen Reihenfolge (ein Hörbuch, ein Album, eine
CD). Eine Karte spielt einen Inhalt auf zwei Wegen:
  Box-Karte      auf der Karte steht http://peppabox.local/k/<kennung> (intern peppa:lokal:<kennung>)
  Spotify-Karte  der Inhalt trägt den Spotify-Link der Karte ("spotify"): die Karte spielt dann die Dateien
                 statt Spotify (Entscheidung Jan E1: Dateien immer, nicht nur ohne Internet)

Ablage (nur auf dem Pi, nicht im Repository), Ordner ~/peppa-medien (PEPPA_MEDIEN zum Testen):
  dateien/<sha256>.<endung>      jede Datei genau einmal (gleiche Datei zweimal = einmal gespeichert)
  dateien/<sha256>.cover.jpg     eingebettetes Cover der Datei (falls vorhanden)
  inhalte/<kennung>.json         Inhalt: Titel, Spotify-Link, Dateien in Abspielreihenfolge, Lautheit
  hochladen/<schluessel>/        unfertige Hochladung: daten (Datei, Stücke an ihrer Stelle), <nr>.ok je Stück
Cover und Anzeigetitel stehen wie bei Spotify-Karten in ~/.config/peppa-box/cover/lokal_<kennung>.* (karten.py),
damit Etiketten und Kartenliste ohne Sonderweg funktionieren.

Hochladen in Stücken (STUECK, robust gegen WLAN-Aussetzer): anmelden() legt je Datei einen Schlüssel aus Name,
Größe und Änderungszeit an. Dieselbe Datei später noch einmal gewählt = derselbe Schlüssel = es geht dort weiter,
wo es aufgehört hat. stueck_schreiben() schreibt ein Stück direkt an seine Stelle (nie die ganze Datei in den
Arbeitsspeicher, der Pi 3A+ hat 512 MB) und prüft die Prüfsumme. Ist die Datei vollständig, übernimmt sie der
Aufbereiter (aufbereiter.py): Prüfsumme der ganzen Datei, prüfen, Lautheit messen, Cover.

Alle Schreibvorgänge unter einer Dateisperre und atomar (erst .tmp, dann umbenennen). Nur Standardbibliothek.
"""
import fcntl
import hashlib
import json
import math
import os
import re
import secrets
import shutil
import time

STUECK = 4 * 1024 * 1024              # Größe eines Stücks beim Hochladen
RESERVE = 2 * 1024 ** 3               # so viel bleibt auf der SD-Karte immer frei (System, Protokoll, Updates)
MAX_DATEI = 8 * 1024 ** 3             # größte Datei
MAX_DATEIEN = 500                     # Dateien je Anmeldung
HOCHLADEN_ALTER_S = 7 * 86400         # unfertige Hochladungen werden danach weggeräumt
ZIEL_LUFS = -14.0                     # Lautheit, auf die angeglichen wird (Bezugswert von Spotify, E2)
GAIN_MAX = 12.0                       # höchstens so viel lauter/leiser
BILD_MAX = 8_000_000                  # mitgeladenes Coverbild (cover.jpg, folder.jpg)
BILD_ENDUNGEN = (".jpg", ".jpeg", ".png")
BOX_LINK = "http://peppabox.local/k/"
PRAEFIX = "peppa:lokal:"
KENNUNG = re.compile(r"^[0-9a-f]{12}$")
SCHLUESSEL = re.compile(r"^[0-9a-f]{24}$")
LINK = re.compile(r"^https?://[^/\s]+/k/([0-9a-f]{12})/?(?:[?#].*)?$", re.I)
SHA = re.compile(r"^[0-9a-f]{64}$")

# Zustände einer Datei: laedt (Stücke fehlen) -> pruefen (vollständig, wartet auf den Aufbereiter) -> ok | fehler
FERTIG = ("ok", "fehler")


def basis():
    return os.environ.get("PEPPA_MEDIEN") or os.path.expanduser("~/peppa-medien")


def _ordner(name):
    p = os.path.join(basis(), name)
    os.makedirs(p, mode=0o700, exist_ok=True)
    return p


def dateien_ordner():
    return _ordner("dateien")


def inhalte_ordner():
    return _ordner("inhalte")


def hochladen_ordner():
    return _ordner("hochladen")


class Sperre:
    def __enter__(self):
        os.makedirs(basis(), mode=0o700, exist_ok=True)
        self.f = open(os.path.join(basis(), "medien.lock"), "a")
        fcntl.flock(self.f, fcntl.LOCK_EX)
        return self

    def __exit__(self, *a):
        fcntl.flock(self.f, fcntl.LOCK_UN)
        self.f.close()


def _json_schreiben(pfad, daten):
    tmp = pfad + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(daten, f, ensure_ascii=False, indent=1)
    os.replace(tmp, pfad)


def _json_lesen(pfad):
    try:
        with open(pfad, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None


# ---------------------------------------------------------------- Adressen

def uri(kennung):
    return PRAEFIX + kennung


def ist_lokal(u):
    return isinstance(u, str) and u.startswith(PRAEFIX) and bool(KENNUNG.match(u[len(PRAEFIX):]))


def kennung_aus_uri(u):
    if not ist_lokal(u):
        raise ValueError("Keine Box-Adresse: " + str(u))
    return u[len(PRAEFIX):]


def link(kennung):
    return BOX_LINK + kennung


def uri_aus_link(text):
    """Box-Link von einer Karte -> peppa:lokal:<kennung>; None, wenn es kein Box-Link ist."""
    m = LINK.match((text or "").strip())
    return uri(m.group(1).lower()) if m else None


def schluessel_fuer(name, groesse, zeit):
    """Gleiche Datei (Name, Größe, Änderungszeit) = gleicher Schlüssel: Weitermachen nach einem Abbruch."""
    roh = f"{name}\0{int(groesse)}\0{int(zeit or 0)}".encode("utf-8", "replace")
    return hashlib.sha256(roh).hexdigest()[:24]


def anzahl_stuecke(groesse):
    return max(1, math.ceil(int(groesse) / STUECK))


def stueck_laenge(groesse, nr):
    return min(STUECK, int(groesse) - nr * STUECK)


def endung(name):
    e = os.path.splitext(os.path.basename(name or ""))[1].lower()
    return e if re.match(r"^\.[a-z0-9]{1,5}$", e) else ".bin"


def ist_bild(name):
    return endung(name) in BILD_ENDUNGEN


def natuerlich(text):
    """Sortierschlüssel „Folge 2“ vor „Folge 10“."""
    return [(0, int(t), "") if t.isdigit() else (1, 0, t) for t in re.split(r"(\d+)", (text or "").lower()) if t]


# ---------------------------------------------------------------- Inhalte

def _ipfad(kennung):
    if not KENNUNG.match(kennung or ""):
        raise ValueError("Ungültige Kennung")
    return os.path.join(inhalte_ordner(), kennung + ".json")


def laden(kennung):
    """Inhalt oder None."""
    try:
        d = _json_lesen(_ipfad(kennung))
    except ValueError:
        return None
    if not d or d.get("id") != kennung or not isinstance(d.get("dateien"), list):
        return None
    return d


def alle():
    erg = []
    try:
        namen = sorted(os.listdir(inhalte_ordner()))
    except OSError:
        return erg
    for n in namen:
        if n.endswith(".json") and KENNUNG.match(n[:-5]):
            d = laden(n[:-5])
            if d:
                erg.append(d)
    return erg


def speichern(inhalt):
    inhalt["geaendert"] = int(time.time())
    _json_schreiben(_ipfad(inhalt["id"]), inhalt)


def neu(titel=None, spotify=None, jetzt=None):
    k = secrets.token_hex(6)
    inhalt = {"id": k, "titel": None, "titel_eigen": False, "spotify": None, "spotify_titel": None,
              "angelegt": int(jetzt or time.time()), "reihenfolge_eigen": False, "cover_wahl": "auto",
              "dateien": [], "gain_db": None}
    if titel and str(titel).strip():
        inhalt["titel"], inhalt["titel_eigen"] = " ".join(str(titel).split())[:80], True
    if spotify:
        inhalt["spotify"] = spotify
    speichern(inhalt)
    return inhalt


def aendern(kennung, fn):
    """Inhalt unter der Sperre ändern: fn(inhalt) ändert ihn; gibt den gespeicherten Inhalt zurück (None = unbekannt)."""
    with Sperre():
        inhalt = laden(kennung)
        if inhalt is None:
            return None
        fn(inhalt)
        neu_ordnen(inhalt)
        speichern(inhalt)
        return inhalt


def zu_spotify(spotify_uri):
    """Inhalt mit Dateien zu diesem Spotify-Link (Spotify-Karte + Dateien auf der Box), sonst None.
    Gibt es mehrere, gewinnt der fertige, dann der neueste."""
    if not spotify_uri:
        return None
    treffer = [i for i in alle() if i.get("spotify") == spotify_uri and audio(i)]
    if not treffer:
        return None
    treffer.sort(key=lambda i: (zustand(i) == "bereit", i.get("angelegt", 0)), reverse=True)
    return treffer[0]


def fuer_karte(karten_uri):
    """Welcher Inhalt gehört zu dieser Kartenadresse? Box-Adresse -> ihr Inhalt; Spotify-Adresse -> Inhalt mit
    diesem Spotify-Link. None, wenn es keinen gibt (dann spielt Spotify wie bisher)."""
    if ist_lokal(karten_uri):
        return laden(kennung_aus_uri(karten_uri))
    return zu_spotify(karten_uri)


def audio(inhalt):
    return [d for d in inhalt.get("dateien", []) if d.get("art") != "bild"]


def zustand(inhalt):
    """leer | in_arbeit | bereit | fehler (keine einzige Datei spielbar)."""
    a = audio(inhalt)
    if not a:
        return "leer"
    if any(d.get("zustand") not in FERTIG for d in inhalt.get("dateien", [])):
        return "in_arbeit"
    return "bereit" if any(d.get("zustand") == "ok" for d in a) else "fehler"


def titelliste(inhalt):
    """Was gespielt wird, in Reihenfolge. Kapitel einer langen Datei (z. B. .m4b) werden einzelne Titel.
    [{"datei": "<sha>.<endung>", "name", "start_ms", "ende_ms" (None = bis zum Ende), "dauer_ms", "kennung"}]"""
    erg = []
    namen = _titelnamen(inhalt)
    for d in audio(inhalt):
        if d.get("zustand") != "ok" or not d.get("datei"):
            continue
        kapitel = d.get("kapitel") or []
        if len(kapitel) >= 2:
            for k in kapitel:
                s, e = int(k["start_ms"]), int(k["ende_ms"])
                if e - s < 1000:
                    continue
                erg.append({"datei": d["datei"], "name": k.get("titel") or namen.get(d["schluessel"]) or d["name"],
                            "start_ms": s, "ende_ms": e, "dauer_ms": e - s, "kennung": f"{d['datei']}#{s}"})
        else:
            erg.append({"datei": d["datei"], "name": namen.get(d["schluessel"]) or _stamm(d["name"]), "start_ms": 0,
                        "ende_ms": None, "dauer_ms": int(d.get("dauer_ms") or 0), "kennung": f"{d['datei']}#0"})
    return erg


def _stamm(name):
    return os.path.splitext(os.path.basename(name or ""))[0] or (name or "")


def dateipfad(datei):
    """Absoluter Pfad einer abgelegten Datei ('<sha>.<endung>'); ValueError bei Unsinn."""
    if not re.match(r"^[0-9a-f]{64}\.[a-z0-9]{1,5}$", datei or ""):
        raise ValueError("Ungültiger Dateiname")
    return os.path.join(dateien_ordner(), datei)


# Ordnernamen, die nichts über den Inhalt sagen (Windows, Android, Download-Programme)
ALLGEMEINE_ORDNER = {"music", "musik", "download", "downloads", "audio", "mp3", "hörbuch", "hörbücher", "hoerbuch",
                     "hörspiel", "hörspiele", "neuer ordner", "new folder", "documents", "dokumente", "cd", "cd1", "cd 1"}


def _gemeinsamer_anfang(namen):
    """„Pettersson und Findus - Morgen, Findus - Teil 1“, „… - Teil 2“ -> „Pettersson und Findus - Morgen, Findus“."""
    if len(namen) < 2:
        return None
    anfang = os.path.commonprefix(namen)
    anfang = re.sub(r"[\s\-_.,:;(\[#]*(teil|folge|kapitel|track|titel|cd|part|chapter|episode|nr\.?)?[\s\-_.#]*\d*$", "",
                    anfang, flags=re.I).strip(" -_.,:;([")
    return anfang if len(anfang) >= 4 else None


def anzeige_titel(inhalt):
    """Selbst eingegeben > von Spotify > Album aus den Dateien > gleicher Titel in allen Dateien > gemeinsamer Anfang der
    Dateinamen > Ordnername (nicht „Music“, „Download“ …) > erste Datei."""
    if inhalt.get("titel_eigen") and inhalt.get("titel"):
        return inhalt["titel"]
    if inhalt.get("spotify_titel"):
        return inhalt["spotify_titel"]
    a = audio(inhalt)
    alben = [d.get("tags", {}).get("album") for d in a if d.get("tags", {}).get("album")]
    if alben:
        return max(set(alben), key=alben.count)[:80]
    titel = {d.get("tags", {}).get("title") for d in a if d.get("zustand") == "ok"}
    if len(a) >= 2 and len(titel) == 1 and None not in titel:      # alle Teile tragen denselben Titel = Name des Hörbuchs
        return titel.pop()[:80]
    anfang = _gemeinsamer_anfang([_stamm(d["name"]) for d in a])
    if anfang:
        return anfang[:80]
    ordner = {d["name"].split("/")[-2] for d in inhalt.get("dateien", []) if "/" in d.get("name", "")}
    if len(ordner) == 1:
        o = ordner.pop()
        if o.strip().lower() not in ALLGEMEINE_ORDNER:
            return o[:80]
    if a:
        return _stamm(a[0]["name"])[:80]
    return inhalt.get("titel") or "Eigene Dateien"


def _titelnamen(inhalt):
    """Name je Datei in der Titelliste: Titel aus den Angaben, außer alle Dateien tragen denselben (dann wären 36 Zeilen
    gleich) – dann der Dateiname ohne den gemeinsamen Anfang („Teil 1“, „Teil 2“ …)."""
    a = [d for d in audio(inhalt) if d.get("zustand") == "ok"]
    titel = [d.get("anzeige") for d in a if d.get("anzeige")]
    doppelt = len(titel) >= 2 and len(set(titel)) < len(titel)
    staemme = [_stamm(d["name"]) for d in audio(inhalt)]
    anfang = re.sub(r"\d+$", "", os.path.commonprefix(staemme)) if len(staemme) >= 2 else ""   # „Teil 1“ in „Teil 10…19“
    erg = {}
    for d in audio(inhalt):
        stamm = _stamm(d["name"])
        kurz = stamm[len(anfang):].strip(" -_.,") if anfang and len(stamm) > len(anfang) else stamm
        if anfang and re.match(r"^\d+$", kurz):                     # nur noch die Zahl übrig: Wort davor dazu
            wort = re.search(r"(teil|folge|kapitel|track|titel|part|cd)\s*$", anfang, re.I)
            kurz = f"{wort.group(1)} {kurz}" if wort else stamm
        erg[d["schluessel"]] = kurz if doppelt or not d.get("anzeige") else d["anzeige"]
    return erg


def _nummer(text):
    m = re.match(r"\s*(\d+)", str(text or ""))
    return int(m.group(1)) if m else None


def neu_ordnen(inhalt):
    """Reihenfolge (CD, Titelnummer, natürlicher Name), Lautheit des Ganzen, Anzeigetitel. Hat jemand die
    Reihenfolge selbst gezogen, bleibt sie; neue Dateien kommen sortiert ans Ende."""
    ds = inhalt.get("dateien", [])

    def schl(d):
        t = d.get("tags") or {}
        cd, nr = _nummer(t.get("disc")), _nummer(t.get("track"))
        return (cd if cd is not None else 0, nr if nr is not None else 10 ** 6, natuerlich(d.get("name")))
    if not inhalt.get("reihenfolge_eigen"):
        ds.sort(key=lambda d: (d.get("art") == "bild", schl(d)))
    else:
        bekannt = [d for d in ds if d.get("geordnet")]
        neu_ = sorted([d for d in ds if not d.get("geordnet")], key=schl)
        ds[:] = bekannt + neu_
    for d in ds:
        d["geordnet"] = True
    # Lautheit: Mittel der Energie, nach Dauer gewichtet (leise Zwischenstücke bleiben leise)
    summe, dauer = 0.0, 0.0
    for d in audio(inhalt):
        lufs, ms = d.get("lufs"), d.get("dauer_ms") or 0
        if d.get("zustand") == "ok" and isinstance(lufs, (int, float)) and lufs > -70 and ms > 0:
            summe += ms * 10 ** (lufs / 10)
            dauer += ms
    if dauer > 0:
        gesamt = 10 * math.log10(summe / dauer)
        inhalt["lufs"] = round(gesamt, 1)
        inhalt["gain_db"] = round(max(-GAIN_MAX, min(GAIN_MAX, ZIEL_LUFS - gesamt)), 1)
    else:
        inhalt["lufs"] = inhalt["gain_db"] = None
    inhalt["titel"] = anzeige_titel(inhalt)


# ---------------------------------------------------------------- Speicherplatz

def frei_bytes():
    try:
        return max(0, shutil.disk_usage(basis() if os.path.isdir(basis()) else os.path.expanduser("~")).free - RESERVE)
    except OSError:
        return 0


def _groesse(pfad):
    try:
        return os.path.getsize(pfad)
    except OSError:
        return 0


def inhalt_bytes(inhalt):
    gesehen, n = set(), 0
    for d in inhalt.get("dateien", []):
        if d.get("datei") and d["datei"] not in gesehen:
            gesehen.add(d["datei"])
            n += _groesse(os.path.join(dateien_ordner(), d["datei"]))
    return n


def speicher():
    belegt = 0
    try:
        for n in os.listdir(dateien_ordner()):
            belegt += _groesse(os.path.join(dateien_ordner(), n))
    except OSError:
        pass
    try:
        gesamt = shutil.disk_usage(basis()).total
    except OSError:
        gesamt = 0
    return {"frei": frei_bytes(), "belegt": belegt, "gesamt": gesamt, "reserve": RESERVE}


# ---------------------------------------------------------------- Hochladen

def _hpfad(schluessel):
    if not SCHLUESSEL.match(schluessel or ""):
        raise ValueError("Ungültige Datei")
    return os.path.join(hochladen_ordner(), schluessel)


def stuecke_da(schluessel):
    try:
        return sorted(int(n[:-3]) for n in os.listdir(_hpfad(schluessel)) if re.match(r"^\d+\.ok$", n))
    except OSError:
        return []


def _hmeta(schluessel):
    return _json_lesen(os.path.join(_hpfad(schluessel), "meta.json"))


def anmelden(dateien, kennung=None, titel=None, spotify=None, jetzt=None):
    """Hochladen anmelden. dateien = [{"name", "groesse", "zeit"}]. Ohne Kennung entsteht ein neuer Inhalt.
    Gibt {"ok", "inhalt", "dateien": [{"schluessel", "name", "stuecke", "vorhanden", "fertig"}], "frei"} zurück."""
    if not isinstance(dateien, list) or not dateien:
        return {"ok": False, "meldung": "Keine Dateien ausgewählt."}
    if len(dateien) > MAX_DATEIEN:
        return {"ok": False, "meldung": f"Bitte höchstens {MAX_DATEIEN} Dateien auf einmal."}
    sauber = []
    for d in dateien:
        if not isinstance(d, dict):
            return {"ok": False, "meldung": "Ungültige Dateiliste."}
        name = str(d.get("name") or "").replace("\\", "/").strip("/")[:255]
        try:
            groesse = int(d.get("groesse"))
            zeit = int(d.get("zeit") or 0)
        except (TypeError, ValueError):
            return {"ok": False, "meldung": "Ungültige Dateiliste."}
        if not name or ".." in name.split("/"):
            return {"ok": False, "meldung": "Ungültiger Dateiname."}
        if groesse <= 0:
            return {"ok": False, "meldung": f"„{os.path.basename(name)}“ ist leer."}
        if groesse > MAX_DATEI:
            return {"ok": False, "meldung": f"„{os.path.basename(name)}“ ist zu groß (höchstens 8 GB)."}
        if ist_bild(name) and groesse > BILD_MAX:
            continue                                            # großes Foto im Ordner: kein Cover, überspringen
        sauber.append((name, groesse, zeit))
    if not sauber:
        return {"ok": False, "meldung": "Keine passenden Dateien ausgewählt."}
    with Sperre():
        inhalt = laden(kennung) if kennung else None
        if kennung and inhalt is None:
            return {"ok": False, "meldung": "Diesen Inhalt gibt es auf der Box nicht mehr."}
        noetig = 0
        plan = []
        vorhanden_in = {d["schluessel"]: d for d in (inhalt or {}).get("dateien", [])}
        # dieselbe Datei liegt schon fertig in einem anderen Inhalt: nicht noch einmal hochladen
        woanders = {d["schluessel"]: d for i in alle() for d in i["dateien"]
                    if d.get("zustand") == "ok" and d.get("datei")
                    and os.path.exists(os.path.join(dateien_ordner(), d["datei"]))}
        for name, groesse, zeit in sauber:
            s = schluessel_fuer(name, groesse, zeit)
            eintrag = vorhanden_in.get(s)
            if eintrag is None and s in woanders:
                eintrag = vorhanden_in[s] = dict(woanders[s], geordnet=False)
                if inhalt is not None:
                    inhalt["dateien"].append(eintrag)
                else:
                    vorhanden_in[s]["_neu"] = True
            fertig = bool(eintrag) and eintrag.get("zustand") != "laedt"
            da = [] if fertig else stuecke_da(s)
            if not fertig:
                noetig += groesse - sum(stueck_laenge(groesse, n) for n in da)
            plan.append((s, name, groesse, zeit, da, fertig))
        frei = frei_bytes()
        if noetig > frei:
            return {"ok": False, "platz": True, "fehlt": noetig - frei, "frei": frei,
                    "meldung": f"Auf der Box ist zu wenig Platz: es fehlen {_mb(noetig - frei)}. "
                               "Unter Einstellungen → Speicher kannst du Inhalte löschen."}
        if inhalt is None:
            inhalt = neu(titel=titel, spotify=spotify, jetzt=jetzt)
        elif spotify and not inhalt.get("spotify"):
            inhalt["spotify"] = spotify
        for s, name, groesse, zeit, da, fertig in plan:
            if vorhanden_in.get(s, {}).pop("_neu", False):
                inhalt["dateien"].append(vorhanden_in[s])
            if s not in vorhanden_in:
                inhalt["dateien"].append({"schluessel": s, "name": name, "groesse": groesse,
                                          "art": "bild" if ist_bild(name) else "audio", "zustand": "laedt"})
                vorhanden_in[s] = inhalt["dateien"][-1]
            if not fertig:
                ordner = _hpfad(s)
                os.makedirs(ordner, mode=0o700, exist_ok=True)
                if not os.path.exists(os.path.join(ordner, "meta.json")):
                    _json_schreiben(os.path.join(ordner, "meta.json"),
                                    {"name": name, "groesse": groesse, "zeit": zeit, "angelegt": int(time.time())})
                pfad = os.path.join(ordner, "daten")
                fd = os.open(pfad, os.O_RDWR | os.O_CREAT, 0o600)
                try:
                    if os.fstat(fd).st_size != groesse:
                        os.ftruncate(fd, groesse)
                finally:
                    os.close(fd)
        neu_ordnen(inhalt)
        speichern(inhalt)
    return {"ok": True, "inhalt": inhalt["id"], "frei": frei,
            "stueck": STUECK,
            "dateien": [{"schluessel": s, "name": name, "groesse": groesse, "stuecke": anzahl_stuecke(groesse),
                         "vorhanden": da, "fertig": fertig} for s, name, groesse, zeit, da, fertig in plan]}


def _mb(n):
    return f"{n / 1024 ** 3:.1f} GB".replace(".", ",") if n >= 1024 ** 3 else f"{max(1, round(n / 1024 ** 2))} MB"


def stueck_schreiben(schluessel, nr, pruefsumme, lesen, laenge):
    """Ein Stück an seine Stelle schreiben. lesen(n) liefert höchstens n Bytes (Anfragetext). Prüfsumme =
    SHA-256 des Stücks (hex). Gibt {"ok", "fertig": alle Stücke da?} zurück."""
    meta = _hmeta(schluessel)
    if not meta:
        return {"ok": False, "neu_anmelden": True, "meldung": "Die Box kennt diese Datei nicht (mehr). Bitte neu starten."}
    groesse = int(meta["groesse"])
    if not isinstance(nr, int) or nr < 0 or nr >= anzahl_stuecke(groesse):
        return {"ok": False, "meldung": "Ungültiges Stück."}
    if laenge != stueck_laenge(groesse, nr):
        return {"ok": False, "meldung": "Das Stück hat die falsche Länge."}
    if not re.match(r"^[0-9a-f]{64}$", pruefsumme or ""):
        return {"ok": False, "meldung": "Prüfsumme fehlt."}
    ordner = _hpfad(schluessel)
    h = hashlib.sha256()
    fd = os.open(os.path.join(ordner, "daten"), os.O_WRONLY)
    try:
        pos, rest = nr * STUECK, laenge
        while rest > 0:
            teil = lesen(min(256 * 1024, rest))
            if not teil:
                return {"ok": False, "meldung": "Die Übertragung ist abgebrochen."}
            h.update(teil)
            geschrieben = 0
            while geschrieben < len(teil):
                geschrieben += os.pwrite(fd, teil[geschrieben:], pos + geschrieben)
            pos += len(teil)
            rest -= len(teil)
    finally:
        os.close(fd)
    if h.hexdigest() != pruefsumme:
        return {"ok": False, "wiederholen": True, "meldung": "Das Stück kam beschädigt an."}
    with open(os.path.join(ordner, f"{nr}.ok"), "w"):
        pass
    fertig = len(stuecke_da(schluessel)) >= anzahl_stuecke(groesse)
    if fertig:
        with open(os.path.join(ordner, "komplett"), "w"):
            pass
    return {"ok": True, "fertig": fertig}


def fertige_hochladungen():
    """Schlüssel vollständig hochgeladener Dateien, die der Aufbereiter noch übernehmen muss."""
    try:
        return [s for s in sorted(os.listdir(hochladen_ordner()))
                if SCHLUESSEL.match(s) and os.path.exists(os.path.join(hochladen_ordner(), s, "komplett"))]
    except OSError:
        return []


def _sha_datei(pfad):
    h = hashlib.sha256()
    with open(pfad, "rb") as f:
        while True:
            b = f.read(1024 * 1024)
            if not b:
                return h.hexdigest()
            h.update(b)


def uebernehmen(schluessel):
    """Vollständige Hochladung in die Ablage übernehmen (Name = Prüfsumme des Inhalts). Alle Inhalte mit
    dieser Datei bekommen sie (Zustand 'pruefen'). Gibt den Dateinamen zurück oder None."""
    ordner = _hpfad(schluessel)
    meta = _hmeta(schluessel)
    pfad = os.path.join(ordner, "daten")
    if not meta or not os.path.exists(pfad):
        shutil.rmtree(ordner, ignore_errors=True)
        return None
    sha = _sha_datei(pfad)
    datei = sha + endung(meta["name"])
    ziel = os.path.join(dateien_ordner(), datei)
    if os.path.exists(ziel):
        os.remove(pfad)                                         # gleiche Datei schon da: einmal speichern
    else:
        os.replace(pfad, ziel)
    with Sperre():
        for inhalt in alle():
            geaendert = False
            for d in inhalt["dateien"]:
                if d.get("schluessel") == schluessel and d.get("zustand") == "laedt":
                    d.update(datei=datei, sha=sha, zustand="pruefen")
                    geaendert = True
            if geaendert:
                speichern(inhalt)
    shutil.rmtree(ordner, ignore_errors=True)
    return datei


def zu_pruefen():
    """[(kennung, schluessel, datei)] aller Dateien, die der Aufbereiter noch prüfen muss."""
    erg = []
    for inhalt in alle():
        for d in inhalt["dateien"]:
            if d.get("zustand") == "pruefen" and d.get("datei"):
                erg.append((inhalt["id"], d["schluessel"], d["datei"]))
    return erg


def ergebnis_eintragen(datei, werte):
    """Ergebnis der Prüfung für eine Datei in allen Inhalten eintragen (gleiche Datei in mehreren Inhalten)."""
    geaendert = []
    with Sperre():
        for inhalt in alle():
            treffer = False
            for d in inhalt["dateien"]:
                if d.get("datei") == datei and d.get("zustand") == "pruefen":
                    d.update(werte)
                    treffer = True
            if treffer:
                neu_ordnen(inhalt)
                speichern(inhalt)
                geaendert.append(inhalt["id"])
    return geaendert


# ---------------------------------------------------------------- Löschen und Aufräumen

def datei_entfernen(kennung, schluessel):
    def fn(inhalt):
        inhalt["dateien"] = [d for d in inhalt["dateien"] if d.get("schluessel") != schluessel]
    erg = aendern(kennung, fn)
    aufraeumen()
    return erg


def loeschen(kennung):
    with Sperre():
        try:
            os.remove(_ipfad(kennung))
        except OSError:
            return False
    aufraeumen()
    return True


def aufraeumen(jetzt=None):
    """Dateien, die kein Inhalt mehr braucht, und alte unfertige Hochladungen löschen."""
    jetzt = jetzt or time.time()
    with Sperre():
        inhalte = alle()
        gebraucht = {d["datei"] for i in inhalte for d in i["dateien"] if d.get("datei")}
        laedt = {d["schluessel"] for i in inhalte for d in i["dateien"] if d.get("zustand") == "laedt"}
        try:
            for n in os.listdir(dateien_ordner()):
                stamm = n.split(".")[0]
                if not any(g.split(".")[0] == stamm for g in gebraucht) and not n.endswith(".tmp"):
                    try:
                        os.remove(os.path.join(dateien_ordner(), n))
                    except OSError:
                        pass
        except OSError:
            pass
        try:
            for s in os.listdir(hochladen_ordner()):
                p = os.path.join(hochladen_ordner(), s)
                meta = _json_lesen(os.path.join(p, "meta.json")) or {}
                alt = jetzt - meta.get("angelegt", 0) > HOCHLADEN_ALTER_S
                if (s not in laedt and not os.path.exists(os.path.join(p, "komplett"))) or alt:
                    shutil.rmtree(p, ignore_errors=True)
        except OSError:
            pass


# ---------------------------------------------------------------- Für die Eltern-Seite

def kurz(inhalt):
    """Überblick eines Inhalts für die Kartenliste."""
    tl = titelliste(inhalt)
    a = audio(inhalt)
    return {"id": inhalt["id"], "titel": inhalt.get("titel") or anzeige_titel(inhalt), "zustand": zustand(inhalt),
            "titel_anzahl": len(tl), "dauer_ms": sum(t["dauer_ms"] for t in tl),
            "dateien": len(a), "fertig": sum(1 for d in a if d.get("zustand") in FERTIG),
            "fehler": sum(1 for d in a if d.get("zustand") == "fehler"), "spotify": inhalt.get("spotify")}


def ansicht(inhalt):
    """Alles zu einem Inhalt für die Eltern-Seite."""
    erg = kurz(inhalt)
    namen = _titelnamen(inhalt)
    erg.update(titel_eigen=bool(inhalt.get("titel_eigen")), cover_wahl=inhalt.get("cover_wahl", "auto"),
               gain_db=inhalt.get("gain_db"), lufs=inhalt.get("lufs"), bytes=inhalt_bytes(inhalt),
               reihenfolge_eigen=bool(inhalt.get("reihenfolge_eigen")),
               uri=uri(inhalt["id"]), link=link(inhalt["id"]),
               liste=[{"schluessel": d["schluessel"], "name": namen.get(d["schluessel"]) or _stamm(d["name"]),
                       "datei": os.path.basename(d["name"]), "art": d.get("art", "audio"),
                       "zustand": d.get("zustand"), "meldung": d.get("meldung"), "dauer_ms": d.get("dauer_ms"),
                       "groesse": d.get("groesse"), "kapitel": len(d.get("kapitel") or []),
                       "fortschritt": (len(stuecke_da(d["schluessel"])) / anzahl_stuecke(d.get("groesse") or 1))
                       if d.get("zustand") == "laedt" else 1.0}
                      for d in inhalt["dateien"]])
    return erg
