"""Aufbereiter: übernimmt vollständig hochgeladene Dateien und macht sie abspielbereit (läuft in der Eltern-Seite).

Je Datei, im Hintergrund und mit niedrigster Priorität (nice 19, ionice idle), damit laufende Musik nicht stockt:
  1. übernehmen   Prüfsumme der ganzen Datei, Ablage unter dateien/<sha256>.<endung> (medien.uebernehmen)
  2. prüfen       ffprobe: ist es Ton? Dauer, Angaben (Titel, Album, Titel-/CD-Nummer), Kapitel, Cover;
                  kopiergeschützte Dateien (Audible .aax, iTunes .m4p) mit klarer Meldung ablehnen
  3. umwandeln    nur wenn nötig (E3): MP3, AAC/M4A/M4B, Ogg/Opus, Vorbis und FLAC bleiben unverändert; andere
                  Formate (WMA, AIFF, ALAC, WAV …) werden Opus 128 kbit/s
  4. Lautheit     EBU R128 (ffmpeg ebur128); der Inhalt bekommt einen Ausgleich auf −14 LUFS (medien.neu_ordnen)
                  – das ist zugleich die Probe, ob sich die Datei vollständig lesen lässt
  5. Cover        eingebettetes Bild als dateien/<sha256>.cover.jpg; das Cover des Inhalts wählt cover_waehlen()
Bilder (cover.jpg, folder.jpg aus einem Ordner) werden nur geprüft und als Cover-Kandidat gemerkt.

Abgeschottet: jedes Programm mit Zeitgrenze; ein Fehler betrifft nur diese eine Datei, alle anderen laufen weiter.
Nach Stromausfall: beim Start werden fertige Hochladungen und ungeprüfte Dateien wieder aufgenommen.

Schonend (20.12.2026, Box startete beim Aufbereiten neu): ffmpeg mit einem Faden; solange noch Stücke hochgeladen
werden, wartet der Aufbereiter (beides zusammen ist die größte Last für Pi 3A+, WLAN und Stromversorgung); spielt
Musik, macht er nach jeder Datei eine Pause. Schutz vor einer Neustart-Schleife: Vor jeder Datei steht ein Vermerk
in ~/peppa-medien/in_arbeit.json. Findet ein neu gestarteter Aufbereiter dort dieselbe Datei, wurde er bei ihr
unterbrochen (Neustart der Box oder der Eltern-Seite); beim zweiten Mal wird die Datei mit Meldung übersprungen.
"""
import json
import os
import re
import shutil
import subprocess
import threading
import time

import karten
import medien

FFMPEG = shutil.which("ffmpeg") or "/usr/bin/ffmpeg"
FFPROBE = shutil.which("ffprobe") or "/usr/bin/ffprobe"
BEHALTEN = {"mp3", "aac", "opus", "vorbis", "flac"}      # Codecs, die unverändert bleiben
GESCHUETZT_ENDUNGEN = {".aax", ".aa", ".m4p", ".aaxc"}
GESCHUETZT_TAGS = {"drms", "aavd", "enca"}
MIN_DAUER_MS = 1000
UNTERBRECHUNGEN_MAX = 2        # so oft darf die Box bei derselben Datei neu starten, dann wird sie übersprungen
HOCHLADEN_RUHE_S = 15          # so lange nach dem letzten Stück wird nicht aufbereitet
MUSIK_PAUSE_S = 10             # Pause nach jeder Datei, solange Musik spielt


def _leise():
    """Niedrigste Priorität für alle Hilfsprogramme."""
    vor = ["nice", "-n", "19"] if shutil.which("nice") else []
    if shutil.which("ionice"):
        vor += ["ionice", "-c", "3"]
    return vor


def ausfuehren(args, zeit, eingabe=None):
    return subprocess.run(_leise() + args, capture_output=True, timeout=zeit, input=eingabe)


def verfuegbar():
    return bool(shutil.which("ffmpeg") and shutil.which("ffprobe")) or (os.path.exists(FFMPEG) and os.path.exists(FFPROBE))


# ---------------------------------------------------------------- Prüfen

def pruefen(pfad, name):
    """ffprobe-Auswertung: {"ok": True, "dauer_ms", "codec", "tags", "kapitel", "cover"} oder {"ok": False, "meldung"}."""
    if medien.endung(name) in GESCHUETZT_ENDUNGEN:
        return {"ok": False, "meldung": "Kopiergeschützt (z. B. Audible). Solche Dateien lassen sich nicht abspielen."}
    try:
        r = ausfuehren([FFPROBE, "-v", "error", "-print_format", "json", "-show_format", "-show_streams",
                        "-show_chapters", pfad], 120)
    except subprocess.TimeoutExpired:
        return {"ok": False, "meldung": "Die Datei ließ sich nicht lesen (Zeitüberschreitung)."}
    try:
        d = json.loads(r.stdout or b"{}")
    except ValueError:
        d = {}
    fehlertext = (r.stderr or b"").decode("utf-8", "replace").lower()
    if "activation_bytes" in fehlertext or "drm" in fehlertext:
        return {"ok": False, "meldung": "Kopiergeschützt. Solche Dateien lassen sich nicht abspielen."}
    stroeme = d.get("streams") or []
    ton = next((s for s in stroeme if s.get("codec_type") == "audio"), None)
    if not ton:
        return {"ok": False, "meldung": "Das ist keine Audiodatei."}
    if str(ton.get("codec_tag_string", "")).lower() in GESCHUETZT_TAGS:
        return {"ok": False, "meldung": "Kopiergeschützt. Solche Dateien lassen sich nicht abspielen."}
    fmt = d.get("format") or {}
    try:
        dauer = float(fmt.get("duration") or ton.get("duration") or 0)
    except ValueError:
        dauer = 0
    if dauer * 1000 < MIN_DAUER_MS:
        return {"ok": False, "meldung": "Die Datei ist leer oder kürzer als eine Sekunde."}
    tags = {}
    for quelle in (fmt.get("tags") or {}, ton.get("tags") or {}):
        for k, v in quelle.items():
            k = k.lower()
            if k in ("title", "album", "artist", "track", "disc", "tracknumber", "discnumber") and k not in tags:
                tags[{"tracknumber": "track", "discnumber": "disc"}.get(k, k)] = str(v)[:200]
    kapitel = []
    for k in d.get("chapters") or []:
        try:
            kapitel.append({"start_ms": int(float(k["start_time"]) * 1000), "ende_ms": int(float(k["end_time"]) * 1000),
                            "titel": str((k.get("tags") or {}).get("title") or "")[:200] or None})
        except (KeyError, ValueError):
            continue
    cover = any(s.get("codec_type") == "video" and ((s.get("disposition") or {}).get("attached_pic") == 1
                                                     or s.get("codec_name") in ("mjpeg", "png"))
                for s in stroeme)
    return {"ok": True, "dauer_ms": int(dauer * 1000), "codec": ton.get("codec_name"), "tags": tags,
            "kapitel": kapitel if len(kapitel) >= 2 else [], "cover": cover}


def lautheit(pfad, dauer_ms):
    """Integrierte Lautheit in LUFS (None, wenn nicht messbar). Wirft RuntimeError, wenn die Datei kaputt ist."""
    zeit = max(120, dauer_ms / 1000 * 0.6)
    r = ausfuehren([FFMPEG, "-nostdin", "-nostats", "-hide_banner", "-threads", "1", "-i", pfad, "-vn", "-af",
                    "ebur128=framelog=quiet", "-threads", "1", "-filter_threads", "1", "-f", "null", "-"], zeit)
    text = (r.stderr or b"").decode("utf-8", "replace")
    if r.returncode != 0:
        raise RuntimeError(text.strip().splitlines()[-1] if text.strip() else f"ffmpeg {r.returncode}")
    werte = re.findall(r"^\s*I:\s+(-?\d+(?:\.\d+)?) LUFS", text, re.M)
    if not werte:
        return None
    w = float(werte[-1])
    return None if w <= -69.9 else w


def umwandeln(pfad, ziel, dauer_ms):
    """Nach Opus 128 kbit/s (Stereo, 48 kHz). True bei Erfolg."""
    tmp = ziel + ".tmp"
    r = ausfuehren([FFMPEG, "-nostdin", "-v", "error", "-y", "-threads", "1", "-i", pfad, "-vn", "-map_metadata", "0",
                    "-threads", "1", "-c:a", "libopus", "-b:a", "128k", "-ac", "2", "-f", "ogg", tmp], max(300, dauer_ms / 1000 * 3))
    if r.returncode != 0 or not os.path.exists(tmp) or os.path.getsize(tmp) == 0:
        try:
            os.remove(tmp)
        except OSError:
            pass
        return False
    os.replace(tmp, ziel)
    return True


def cover_holen(pfad):
    """Eingebettetes Cover als JPEG-Bytes oder None."""
    try:
        r = ausfuehren([FFMPEG, "-nostdin", "-v", "error", "-i", pfad, "-an", "-map", "0:v:0", "-frames:v", "1",
                        "-c:v", "mjpeg", "-f", "image2pipe", "-"], 60)
    except subprocess.TimeoutExpired:
        return None
    return r.stdout if r.returncode == 0 and r.stdout[:3] == b"\xff\xd8\xff" else None


def _bild_normal(daten):
    try:
        import cover
        return cover._bild_normal(daten)
    except Exception:
        return daten if daten and daten[:3] == b"\xff\xd8\xff" else None


# ---------------------------------------------------------------- eine Datei

def datei_aufbereiten(datei, name, log=print):
    """Prüft eine abgelegte Datei und gibt die Werte für medien.ergebnis_eintragen zurück."""
    pfad = medien.dateipfad(datei)
    if medien.ist_bild(name):
        try:
            with open(pfad, "rb") as f:
                jpeg = _bild_normal(f.read())
        except OSError:
            jpeg = None
        if not jpeg:
            return {"zustand": "fehler", "meldung": "Das Bild lässt sich nicht lesen."}
        stamm = datei.split(".")[0]
        with open(os.path.join(medien.dateien_ordner(), stamm + ".cover.jpg"), "wb") as f:
            f.write(jpeg)
        return {"zustand": "ok", "cover": True, "meldung": "Cover-Bild"}
    p = pruefen(pfad, name)
    if not p["ok"]:
        return {"zustand": "fehler", "meldung": p["meldung"]}
    werte = {"dauer_ms": p["dauer_ms"], "tags": p["tags"], "kapitel": p["kapitel"], "codec": p["codec"],
             "cover": False, "anzeige": p["tags"].get("title")}
    if p["codec"] not in BEHALTEN:
        stamm = datei.split(".")[0]
        neu = stamm + ".opus"
        log(f"Umwandeln: {name} ({p['codec']}) -> Opus")
        if not umwandeln(pfad, medien.dateipfad(neu), p["dauer_ms"]):
            return {"zustand": "fehler", "meldung": f"Das Format ({p['codec']}) ließ sich nicht umwandeln."}
        werte["datei"], werte["umgewandelt"] = neu, p["codec"]
        alt, pfad = pfad, medien.dateipfad(neu)
    else:
        alt = None
    try:
        werte["lufs"] = lautheit(pfad, p["dauer_ms"])
    except (RuntimeError, subprocess.TimeoutExpired) as e:
        return {"zustand": "fehler", "meldung": f"Die Datei ist beschädigt und lässt sich nicht abspielen ({str(e)[:120]})."}
    if p["cover"]:
        jpeg = cover_holen(pfad if alt is None else alt)
        jpeg = _bild_normal(jpeg) if jpeg else None
        if jpeg:
            with open(os.path.join(medien.dateien_ordner(), datei.split(".")[0] + ".cover.jpg"), "wb") as f:
                f.write(jpeg)
            werte["cover"] = True
    if alt:
        try:
            os.remove(alt)                                      # Original nach dem Umwandeln nicht doppelt speichern
        except OSError:
            pass
    werte["zustand"] = "ok"
    return werte


# ---------------------------------------------------------------- Cover und Titel des Inhalts

def _datei_cover(inhalt):
    """Erstes Cover aus den Dateien (eingebettet), sonst ein mitgeladenes Bild (cover.jpg, folder.jpg …)."""
    bilder = [d for d in inhalt["dateien"] if d.get("zustand") == "ok" and d.get("cover") and d.get("datei")]
    bilder.sort(key=lambda d: (d.get("art") != "bild" or not re.search(r"(cover|folder|front)", d["name"], re.I),
                               d.get("art") == "bild"))
    for d in bilder:
        p = os.path.join(medien.dateien_ordner(), d["datei"].split(".")[0] + ".cover.jpg")
        try:
            with open(p, "rb") as f:
                return f.read()
        except OSError:
            continue
    return None


def cover_waehlen(inhalt):
    """Cover und Titel der Box-Adresse setzen (karten.meta wie bei Spotify, damit Etiketten gleich funktionieren).
    Wahl 'auto': Spotify-Cover, wenn ein Link da ist und eines gefunden wurde, sonst aus der Datei. Ein eigenes
    Bild (hochgeladen) bleibt immer. Gibt die Quelle des Covers zurück."""
    u = medien.uri(inhalt["id"])
    meta = karten.meta_lesen(u) or {}
    titel = inhalt.get("titel") or medien.anzeige_titel(inhalt)
    wahl = inhalt.get("cover_wahl") or "auto"
    if meta.get("eigen") and meta.get("hat_cover") and wahl != "datei":
        karten.meta_schreiben(u, titel=titel)
        return "eigen"
    sp = inhalt.get("spotify")
    if sp and wahl in ("auto", "spotify"):
        bild = karten.cover_bytes(sp)
        if bild:
            karten.meta_schreiben(u, titel=titel, bild=bild, quelle="spotify")
            return "spotify"
    if wahl in ("auto", "datei"):
        bild = _datei_cover(inhalt)
        if bild:
            karten.meta_schreiben(u, titel=titel, bild=bild, quelle="datei")
            return "datei"
    karten.meta_schreiben(u, titel=titel)
    return meta.get("quelle") if meta.get("hat_cover") else None


# ---------------------------------------------------------------- Hintergrund

def _vermerk_pfad():
    return os.path.join(medien.basis(), "in_arbeit.json")


def vermerk_lesen():
    try:
        with open(_vermerk_pfad(), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None


def vermerk_schreiben(daten):
    p = _vermerk_pfad()
    if daten is None:
        try:
            os.remove(p)
        except OSError:
            pass
        return
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(daten, f)
        f.flush()
        os.fsync(f.fileno())                    # muss einen harten Neustart überstehen
    os.replace(p + ".tmp", p)


class Aufbereiter:
    """Ein Faden, der Hochladungen übernimmt und Dateien prüft. anstossen() weckt ihn sofort.
    beschaeftigt(): True, solange gerade hochgeladen wird (dann warten); musik(): True, wenn Musik spielt."""

    def __init__(self, log=print, schlaf_s=30, beschaeftigt=None, musik=None, schlaf=time.sleep, kennung=None):
        self.log, self.schlaf_s = log, schlaf_s
        self.beschaeftigt, self.musik, self.schlaf = beschaeftigt, musik, schlaf
        self.kennung = kennung or f"{os.getpid()}-{time.time():.0f}"     # dieser Lauf (Neustart = neue Kennung)
        self.wartet = None                      # warum gerade nicht aufbereitet wird (für die App)
        self._wecker = threading.Event()
        self._faden = None
        self.arbeitet = None                    # Name der Datei, die gerade aufbereitet wird
        self.fehlt_ffmpeg = False

    def starten(self):
        if self._faden is None or not self._faden.is_alive():
            self._faden = threading.Thread(target=self._lauf, name="aufbereiter", daemon=True)
            self._faden.start()

    def anstossen(self):
        self._wecker.set()
        self.starten()

    def _lauf(self):
        try:
            medien.aufraeumen()
        except Exception as e:
            self.log(f"Medien aufräumen: {e!r}")
        while True:
            warte = self.schlaf_s
            try:
                while True:
                    erg = self.schritt()
                    if erg == "warten":
                        warte = 5
                        break
                    if not erg:
                        break
            except Exception as e:                       # darf nie sterben
                self.log(f"Aufbereiter: Fehler {e!r}")
            self._wecker.wait(warte)
            self._wecker.clear()

    def _frage(self, fn):
        try:
            return bool(fn and fn())
        except Exception:
            return False

    def schritt(self):
        """Eine Aufgabe erledigen; True, wenn es etwas zu tun gab; "warten", wenn gerade hochgeladen wird."""
        if self._frage(self.beschaeftigt):
            if medien.fertige_hochladungen() or medien.zu_pruefen():
                self.wartet = "hochladen"
                return "warten"
        self.wartet = None
        fertig = medien.fertige_hochladungen()
        if fertig:
            s = fertig[0]
            datei = medien.uebernehmen(s)
            self.log(f"Hochgeladen: {datei}" if datei else f"Hochladung {s} verworfen (unvollständig).")
            return True
        offen = medien.zu_pruefen()
        if not offen:
            self.arbeitet = None
            return False
        kennung, schluessel, datei = offen[0]
        inhalt = medien.laden(kennung) or {"dateien": []}
        name = next((d["name"] for d in inhalt["dateien"] if d.get("schluessel") == schluessel), datei)
        v = vermerk_lesen() or {}
        versuche = int(v.get("versuche") or 0) if v.get("datei") == datei else 0
        if v.get("datei") == datei and v.get("lauf") != self.kennung:
            versuche += 1                                   # dieser Lauf wurde bei genau dieser Datei unterbrochen
            self.log(f"Aufbereiter: bei „{os.path.basename(name)}“ unterbrochen (Neustart), Versuch {versuche + 1}.")
        if versuche >= UNTERBRECHUNGEN_MAX:
            werte = {"zustand": "fehler", "meldung": "Bei dieser Datei hat sich die Box zweimal neu gestartet. "
                                                     "Sie wird übersprungen. Bitte melde das (Diagnose kopieren)."}
            self.log(f"Aufbereiter: „{os.path.basename(name)}“ übersprungen (Box startete {versuche}x dabei neu).")
        elif not verfuegbar():
            self.fehlt_ffmpeg = True
            werte = {"zustand": "fehler", "meldung": "Auf der Box fehlt das Programm ffmpeg. Einmal am Pi "
                                                     "'sh ~/peppa-box/software/dienst_einrichten.sh' ausführen."}
        else:
            self.arbeitet = os.path.basename(name)
            beginn = time.monotonic()
            vermerk_schreiben({"datei": datei, "lauf": self.kennung, "versuche": versuche, "seit": int(time.time())})
            try:
                werte = datei_aufbereiten(datei, name, log=self.log)
            except Exception as e:
                werte = {"zustand": "fehler", "meldung": f"Die Datei ließ sich nicht prüfen ({e!r})."}
            self.log(f"Aufbereitet: {os.path.basename(name)} – {werte.get('zustand')}"
                     f"{' (' + werte['meldung'] + ')' if werte.get('zustand') == 'fehler' else ''}"
                     f" in {time.monotonic() - beginn:.1f} s")
        for k in medien.ergebnis_eintragen(datei, werte):
            i = medien.laden(k)
            if i:
                try:
                    cover_waehlen(i)
                except Exception as e:
                    self.log(f"Cover für Inhalt {k}: {e!r}")
        vermerk_schreiben(None)
        if self._frage(self.musik):
            self.wartet = "musik"
            self.schlaf(MUSIK_PAUSE_S)                  # Musik hat Vorrang
            self.wartet = None
        return True
