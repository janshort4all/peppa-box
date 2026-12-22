"""Fernbedienung: die Funktionen der Bedienelemente an der Box auch aus der Eltern-App (Wunsch Jan 05.12.2026).

Die Eltern-Seite (peppa_web, eigener Dienst) legt je Befehl eine kleine Datei im Arbeitsspeicher ab
(/dev/shm/peppa-box-befehl-<Zeit>.json). Der Player holt sie alle 0,15 s ab und führt sie genau so aus wie die
Geste an der Box (bedienung.Bedienung.fern). Abholen heißt umbenennen: Wer die Datei umbenennen konnte, führt
sie aus – so wird kein Befehl doppelt ausgeführt und keiner geht verloren, auch wenn schnell hintereinander
getippt wird. Befehle, die älter als GUELTIG_S sind (z. B. weil der Player gerade neu startete), verfallen:
Nach einem Neustart soll nicht plötzlich die Musik pausieren.
"""
import glob
import json
import os
import re
import threading
import time

import einstellungen

# Befehl -> was an der Box dasselbe tut
BEFEHLE = {
    "play": "Play-Feld antippen (Pause / weiter)",
    "vor": "vor antippen (nächster Titel)",
    "zurueck": "zurück antippen (vorheriger Titel)",
    "vorspulen": "vor halten (15 s vorspulen)",
    "zurueckspulen": "zurück halten (15 s zurückspulen)",
    "von_vorn": "Play 2 s halten (Karte von vorn)",
    "akku": "Ein-Taste kurz / Mond 5 s halten (Akkustand ansagen)",
    "sparzustand": "Ein-Taste 2 s halten (Sparzustand)",
}
# Dazu ein Befehl mit Angaben, den es an der Box nicht gibt (Titelliste der App, nur eigene Dateien):
# "titel:<Inhalt>:<Titelkennung>", beides wie in medien.titelliste
TITEL = re.compile(r"titel:([0-9a-f]{12}):([0-9a-f]{64}\.[a-z0-9]{1,5}#[0-9]{1,10})")
GUELTIG_S = 10.0
TAKT_S = 0.15
PRAEFIX = "befehl-"


def titel_lesen(befehl):
    """(Inhalt, Titelkennung) oder None."""
    m = TITEL.fullmatch(befehl) if isinstance(befehl, str) else None
    return m.groups() if m else None


def bekannt(befehl):
    return isinstance(befehl, str) and (befehl in BEFEHLE or titel_lesen(befehl) is not None)


def _muster():
    return einstellungen.lauf_pfad(PRAEFIX + "*")


def senden(befehl, jetzt=None):
    """Befehl ablegen (Eltern-Seite). Wirft ValueError bei unbekanntem Befehl."""
    if not bekannt(befehl):
        raise ValueError(f"Unbekannter Befehl: {befehl!r}")
    jetzt = time.time() if jetzt is None else jetzt
    name = einstellungen.lauf_pfad(f"{PRAEFIX}{time.time_ns():020d}")
    tmp = name + ".tmp"                      # .tmp passt nicht zum Muster *.json: halbe Dateien sieht niemand
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"befehl": befehl, "zeit": jetzt}, f)
    os.replace(tmp, name)


def abholen(jetzt=None):
    """Alle offenen Befehle in der Reihenfolge, in der sie kamen (Player). Jeder wird genau einmal geliefert."""
    jetzt = time.time() if jetzt is None else jetzt
    erg = []
    for pfad in sorted(p for p in glob.glob(_muster()) if p.endswith(".json")):
        geholt = pfad + ".geholt"
        try:
            os.rename(pfad, geholt)          # wer umbenennt, besitzt den Befehl
        except OSError:
            continue
        try:
            with open(geholt, encoding="utf-8") as f:
                d = json.load(f)
        except (OSError, ValueError):
            d = None
        finally:
            try:
                os.remove(geholt)
            except OSError:
                pass
        if not isinstance(d, dict) or not bekannt(d.get("befehl")):
            continue
        zeit = d.get("zeit")
        if not isinstance(zeit, (int, float)) or abs(jetzt - zeit) > GUELTIG_S:
            erg.append((d["befehl"], False))  # verfallen: melden, nicht ausführen
            continue
        erg.append((d["befehl"], True))
    return erg


def aufraeumen():
    """Beim Start des Players: liegengebliebene Befehle (auch halb geschriebene) verwerfen."""
    for pfad in glob.glob(_muster() + "*"):         # auch .tmp und .geholt
        try:
            os.remove(pfad)
        except OSError:
            pass


class Empfaenger:
    """Eigener Faden im Player: holt Befehle ab und übergibt sie an `ausfuehren(befehl)`."""

    def __init__(self, ausfuehren, log=print, takt=TAKT_S):
        self.ausfuehren, self.log, self.takt = ausfuehren, log, takt
        self._faden = None

    def starten(self):
        self._faden = threading.Thread(target=self.lauf, name="fernbedienung", daemon=True)
        self._faden.start()

    def lebt(self):
        return self._faden is not None and self._faden.is_alive()

    def schritt(self):
        for befehl, gueltig in abholen():
            if not gueltig:
                self.log(f"App: Befehl „{befehl}“ verfallen (zu alt), nicht ausgeführt.")
                continue
            try:
                self.ausfuehren(befehl)
            except Exception as e:           # ein Befehl darf den Empfang nie beenden
                self.log(f"App: Befehl „{befehl}“ fehlgeschlagen: {e!r}")

    def lauf(self):
        while True:
            try:
                self.schritt()
            except Exception as e:
                self.log(f"Fernbedienung: Fehler {e!r} – laufe weiter")
            time.sleep(self.takt)
