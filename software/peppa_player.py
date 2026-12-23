#!/usr/bin/env python3
"""Peppa Box – Player: Karte auflegen = Spotify-Link auf der Karte spielt, Karte weg = Pause,
dieselbe Karte wieder auflegen = weiter, andere Karte = neue Playlist.
Den Link schreibt die Box selbst auf die Karte (Eltern-Seite -> Karten -> Neue Karte bespielen, hier:
_auftrag_ausfuehren) oder man schreibt ihn mit einer Handy-App (z. B. NFC Tools: Schreiben -> URL).
Hat eine Karte keinen lesbaren Link, gilt die Zuordnung Kartennummer -> Playlist aus karten.json (karten.py).
Eigene Dateien (seit 20.12.2026): Box-Link auf der Karte (http://peppabox.local/k/…) oder eine Spotify-Karte, zu der
Dateien auf der Box liegen; die Weiche (weiche.py) lässt dann lokal.py spielen statt Spotify.

Im Player laufen (je ein Faden, alle überwacht und bei Ausfall neu gestartet):
  Kartenleser     Hauptschleife, 1 × je Sekunde (rc522.py); liest der Leser wiederholt falsch oder
                  fehlt er beim Start, wird er immer wieder neu eingerichtet – alles andere läuft weiter
  Steuerung       Spotify-Befehle mit Selbstreparatur (steuerung.py)
  Bedienung       Touchfelder, Ein-Taste, Kopfhörer, Akku (bedienung.py, ausgang.py, akku.py), 20 ms
  Drehknopf       Kernel-Eingabegerät des Overlays rotary-encoder (drehgeber.py)
  Lautstärke      Drehknopf -> amixer (bedienung.Regler)
  Ansagen         toene.Ansager: „bereit“, Akkustand, Timer, „Einen Moment …“, „Tschüss“ …
  Klick           toene.Klicker: leiser Klick beim Antippen von zurück, Play und vor
  Automatik       Schlummer-Timer, Ruhezeit, Auto-Aus, Grenzen (automatik.py), in der Hauptschleife
Zustand für die Eltern-Seite: /dev/shm/peppa-box-status.json (jede Sekunde) und
/dev/shm/peppa-box-bedienung.json (Bedienelemente live).
Hängt ein Faden über 30 s, beendet sich der Player; systemd startet ihn neu (Restart=always). Hängt
die Hauptschleife, startet ihn der systemd-Watchdog neu (WatchdogSec=30).
Ausschalten (Ein-Taste, Auto-Aus, Akku leer): Musik pausieren, ggf. Ansage, Touch-Chip und
Kartenleser schlafen legen, dann systemctl poweroff. Ein-Taste 2 s und Auto-Aus gehen stattdessen in den
Sparzustand (sparzustand.py): gleiche Schritte, dann Dienst peppa-standby (WLAN aus, dieser Player endet).

Start von Hand: python3 ~/peppa-box/software/peppa_player.py   (läuft sonst als Dienst peppa-player)
"""
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time

import akku
import ausgang
import automatik
import bedienung
import drehgeber
import einstellungen
import fernbedienung
import fortschritt
import i2c
import karten
import klang
import lautstaerke
import lokal
import medien
import rueckmeldung
import sitzungswache
import titelfolge
import titelliste
import spotify
import toene
from steuerung import LibrespotLast, Steuerung
from weiche import Weiche

GERAET = "Peppa Box"          # Name in /etc/raspotify/conf (LIBRESPOT_NAME)
ABFRAGE = 1.0                 # Sekunden zwischen zwei Abfragen des Lesers
# Audit 12.11.2026, Befund 6: Vorher reichten zwei einzelne Fehlversuche des Lesers für "Karte weg" -> die
# Musik setzte kurz aus, obwohl die Karte lag. Jetzt bis zu LESE_VERSUCHE Versuche je Abfrage und "weg"
# erst nach drei verpassten Abfragen. Die Musik stoppt nach dem Herausnehmen dadurch ca. 1,5 s später.
WEG_NACH = 3.0                # Sekunden ohne Karte, bis "entfernt" gilt (= drei verpasste Abfragen)
# 03.12.2026 (Jan: Musik stoppt spät nach dem Herausnehmen und startet spät nach dem Einstecken): Am Lautsprecher
# wird die Karte 4-mal je Sekunde abgefragt, „weg“ nach 1 s (= vier verpasste Abfragen mit je LESE_VERSUCHE).
# Mit Kopfhörern bleibt es bei 1-mal je Sekunde und 3 s: dort rauschte das Funkfeld des Lesers hörbar (25.10.).
KARTE_TAKT_S = 0.25           # Abstand der Kartenabfragen am Lautsprecher
WEG_NACH_SCHNELL = 1.0        # Sekunden ohne Karte bis "entfernt" am Lautsprecher
LESE_VERSUCHE = 3             # Versuche je Abfrage, wenn eine Karte liegen müsste
LESE_PAUSE_S = 0.03
# Befund 5: Beim Einschieben ist die Karte kurz am Rand des Funkfelds: Nummer lesbar, Link noch nicht. So lange
# wird der Link weiter versucht, erst dann kommt "Auf dieser Karte ist noch keine Musik".
LINK_GEDULD_S = 3.0
LESER_NEU_NACH = 5            # so viele Lesefehler in Folge -> Leser neu einrichten
LESER_NEU_VERSUCH_S = 10      # fehlt der Leser: so oft neu versuchen
BEREIT_KARTE_S = 1.0       # so lange nach „Spotify kennt die Box“ noch auf eine liegende Karte achten, dann „bereit“ sagen
MOMENT_NACH_S = 8             # Karte wartet so lange auf Musik -> „Einen Moment …“
MOMENT_WIEDER_S = 45          # wartet sie weiter, „Einen Moment …“ in diesem Abstand wiederholen (Befund 03.12.2026:
MOMENT_MAX = 4                # nach dem Start dauerte es gut 2 min; danach sonst Stille) – höchstens so oft je Karte
SPAREN_RUHE_S = 0.3           # Sparzustand: so lange nach dem Loslassen der Ein-Taste nicht auf sie achten (Prellen)
SPAREN_PROBEN = 3             # … danach so viele Proben in Folge gedrückt (je ca. 50 ms) = neuer Druck: Box bleibt wach
KEIN_NETZ_NACH_S = 25         # … und so lange bei Netz-/Anmeldefehler -> „kein Internet“ / „Anmeldung“
FADEN_HAENGT_S = 30
STATUS_DATEI = einstellungen.lauf_pfad("status")    # im Arbeitsspeicher, schont die SD-Karte
SYSTEMCTL = shutil.which("systemctl") or "/usr/bin/systemctl"


def log(text):
    print(time.strftime("%H:%M:%S"), text, flush=True)


def status_schreiben(zustand):
    """Zustand fuer die Eltern-Seite ablegen (atomar: erst temporaere Datei, dann umbenennen)."""
    try:
        tmp = STATUS_DATEI + ".tmp"
        with open(tmp, "w") as f:
            json.dump(dict(zustand, zeit=time.time()), f, default=str)
        os.replace(tmp, STATUS_DATEI)
    except OSError:
        pass


def systemd_melden(text):
    """sd_notify ohne Zusatzpaket (READY=1, WATCHDOG=1). Ohne systemd-Watchdog wirkungslos."""
    adresse = os.environ.get("NOTIFY_SOCKET")
    if not adresse:
        return
    if adresse.startswith("@"):
        adresse = "\0" + adresse[1:]
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as s:
            s.connect(adresse)
            s.sendall(text.encode())
    except OSError:
        pass


class SpotifyFuerAutomatik:
    """Automatik (Timer, Ruhezeit) pausiert über diese Hülle: Die Steuerung weiß dann, dass die Pause
    gewollt ist, und „repariert“ sie nicht. Ohne bekanntes Gerät wird nichts pausiert (sonst träfe
    die Pause womöglich das Handy der Eltern)."""

    def __init__(self, st, sp=spotify, geraet=None, weiche=None):
        self.st, self.sp, self.geraet, self.weiche = st, sp, geraet, weiche

    def _lokal(self):
        return self.weiche is not None and self.weiche.aktiv == "lokal"

    def spielt(self, dev):
        if self._lokal():                       # eigene Dateien: ohne Netz, direkt beim Spieler fragen
            return self.weiche.lokal.spielt()
        return self.sp.spielt(dev) if dev else False

    def pause(self, dev):
        """Gibt (Status, Daten) zurück; Status 0 = nicht gesendet, weil die Gerätekennung fehlt (die
        Automatik versucht es dann weiter; vorher galt das als erledigt, Audit 12.11.2026, Befund 3)."""
        if self._lokal():
            self.weiche.lokal.extern_pausiert()
            return 204, None
        self.st.extern_pausiert()
        if not dev and self.geraet and hasattr(self.sp, "geraet_id"):
            try:
                dev = self.sp.geraet_id(self.geraet)
            except Exception:
                dev = None
        if not dev:
            return 0, None
        return self.sp.pause(dev)

    def abgelaufen(self):
        """Schlummer-Timer ist durch: kein Musikwunsch mehr, auch kein wartender (Störung, Karte zu Ende)."""
        (self.weiche or self.st).extern_pausiert()

    def gewollt(self):
        """Will jemand (wieder) Musik? Karte aufgelegt oder Play, auch wenn sie noch nicht spielt."""
        w = (self.weiche.lokal if self._lokal() else self.st).wunsch
        return w == "spielen" or (isinstance(w, tuple) and w[0] == "spielen")

    def stopp_erzwingen(self):
        """Letztes Mittel des Schlummer-Timers: Die Pause wirkt nicht, es fließt weiter Ton. Raspotify neu
        starten beendet die Musik sicher; angespielt wird danach nichts (kein Spielen-Wunsch mehr)."""
        if self._lokal():
            self.weiche.lokal.stopp()
            return
        self.st.extern_pausiert()
        self.st.reparatur_anfordern("Schlummer-Timer: Musik lief trotz Pause weiter")


class GpioDerBedienung:
    """Der Drehknopf-Rückfall liest die Pegel über den GPIO-Zugang des Bedienungs-Fadens."""

    def __init__(self, hw):
        self.hw = hw

    def pegel_alle(self):
        g = self.hw.gpio
        if g is None:
            raise OSError("GPIO nicht offen")
        return g.pegel_alle()


def leser_einrichten():
    from rc522 import RC522                     # spidev erst hier: ohne Leser läuft der Rest trotzdem
    leser = RC522()
    version = leser.version()
    if version in (0x00, 0xFF):
        leser.close()
        raise OSError(f"Kartenleser antwortet nicht (Version 0x{version:02X})")
    log(f"RC522 Version 0x{version:02X}.")
    return leser


def lokaler_beleg(rueck, cpu):
    """Spielt Raspotify wirklich? Zuerst der Tonfluss aus ausgabe.py; ohne die Ausgabe (alte
    Einrichtung) die Rechenzeit von librespot wie bisher."""
    def messen():
        wert = rueck.lokal()
        return wert if wert is not None else cpu()
    return messen


def akku_lesen_gesperrt():
    with i2c.SPERRE:                            # nie gleichzeitig mit dem Touch-Chip
        return akku.lesen()


ZEIT_ABGEGLICHEN = "/run/systemd/timesync/synchronized"   # legt systemd-timesyncd nach dem Zeitabgleich an


def laufzeit():
    """Sekunden seit dem Einschalten (/proc/uptime)."""
    with open("/proc/uptime", encoding="ascii") as f:
        return float(f.read().split()[0])


def poweroff():
    r = subprocess.run(["sudo", "-n", SYSTEMCTL, "poweroff"], capture_output=True, text=True, timeout=60)
    return r.returncode == 0, (r.stdout + r.stderr).strip()


def in_sparzustand():
    """Dienst peppa-standby starten (WLAN aus, Betrieb beenden, Wache für die Ein-Taste). --no-block: der
    Dienst beendet unter anderem diesen Player, der Aufruf darf nicht darauf warten."""
    r = subprocess.run(["sudo", "-n", SYSTEMCTL, "start", "--no-block", "peppa-standby.service"],
                       capture_output=True, text=True, timeout=30)
    return r.returncode == 0, (r.stdout + r.stderr).strip()


class Player:
    def __init__(self, sp=spotify, leser_fabrik=leser_einrichten, ansager=None, hardware=None, klicker=None,
                 ausschalten=poweroff, jetzt=time.monotonic, schlaf=time.sleep, log=log, sparen=in_sparzustand):
        self.sp, self.leser_fabrik, self.ausschalten_befehl = sp, leser_fabrik, ausschalten
        self.sparen_befehl = sparen
        self.jetzt, self.schlaf, self.log = jetzt, schlaf, log
        self.zustand = {"karte": None, "link": None, "spotify_bereit": False, "problem": None, "leser": None}
        self.ansager = ansager or toene.Ansager(log=log)
        self.klicker = klicker or toene.Klicker(log=log)
        # Rückmeldung der Tonausgabe (ausgabe.py) und der librespot-Ereignisse (ereignis.py)
        self.rueck = rueckmeldung.Rueckmeldung(log=log)
        # Weiterspielen an der unterbrochenen Stelle (Wunsch Jan 09.11.2026)
        self.fortschritt = fortschritt.Fortschritt(log=log) if sp is spotify else None
        # Titelreihenfolge der Karten (librespot überspringt Titel / falscher Titel beim Weiterspielen, 17.11.2026)
        self.listen = titelliste.Titellisten(api=spotify.api, log=log) if sp is spotify else None
        self.st = Steuerung(sp, geraet=GERAET, log=log, titelliste=self.listen.liste if self.listen else None,
                            lokal=lokaler_beleg(self.rueck, LibrespotLast()) if sp is spotify else None,
                            fortschritt=self.fortschritt, zu_ende=self._karte_zu_ende,
                            ton=self._tonfluss if sp is spotify else None,
                            stumm=lambda an: self.ausgang.zwangsstumm(an),
                            sagen=lambda name: self.ansager.sagen(name))
        # librespot verliert die Verbindung, ohne es zu melden (Befund 17.11.2026): Protokoll mitlesen
        self.sitzung = sitzungswache.Sitzungswache(self.st.verbindung_verloren, log=log) if sp is spotify else None
        self.titelfolge = titelfolge.Titelfolge(self.st, self.rueck, self.listen, log=log) if self.listen else None
        # Eigene Dateien auf der Box (lokal.py) und die Weiche zwischen Spotify und Dateien (weiche.py)
        self.weiche = Weiche(self.st, None, rueck=self.rueck, log=log, sagen=lambda name: self.ansager.sagen(name),
                             jetzt=jetzt)
        self.lokal = lokal.LokalSpieler(log=log, sagen=lambda name: self.ansager.sagen(name),
                                        spotify_frei=self.weiche.spotify_frei,
                                        spotify_abwuergen=self.weiche.spotify_abwuergen)
        self.weiche.lokal = self.lokal
        self._spielte = None                    # Karte, die im letzten Durchlauf lief
        self._link_offen = None                 # (Kartennummer, seit wann): Link der Karte wird noch versucht
        self.auto = automatik.Automatik(SpotifyFuerAutomatik(self.st, sp, GERAET, weiche=self.weiche), lautstaerke,
                                        einstellungen,
                                        log=log, dauer=time.monotonic,
                                        ausschalten=lambda: self.sparzustand("Auto-Aus", None),
                                        ton=self._ton_irgendwo if sp is spotify else None,
                                        wartet=self.weiche.wartezeit,
                                        # ohne Ansage: das Kind schläft (Jan 24.12.2026)
                                        nach_timer=lambda: self.herunterfahren("Schlummer-Timer abgelaufen", None))
        self.regler = bedienung.Regler(lautstaerke, einstellungen, log=log)
        self.akkuwache = akku.Akkuwache(lesen=akku_lesen_gesperrt, ansage=self.ansager.sagen,
                                        ausschalten=self.herunterfahren, log=log,
                                        zaehler=akku.Ladezaehler(datei=akku.LERN_DATEI, log=log))
        self.ausgang = ausgang.Ausgang(self.weiche, lautstaerke, einstellungen, rueck=self.rueck, log=log,
                                       klang_da=klang.eingerichtet if sp is spotify else None)
        self.bed = bedienung.Bedienung(self.weiche, self.auto, self.regler, einstellungen, sagen=self.ansager.sagen,
                                       akku_info=lambda: self.akkuwache.status,
                                       herunterfahren=self.herunterfahren, karte=self.karte_info,
                                       log=log, laut=lautstaerke, klick=self.klicker.klick,
                                       sparzustand=self.sparzustand, signal=self.klicker.signal)
        self.fern = fernbedienung.Empfaenger(self._fern, log=log)     # Befehle aus der Eltern-App
        self.drehgeber = drehgeber.Drehgeber(self.bed.drehen, log=log)
        self.hw = hardware or bedienung.Hardware(self.bed, self.ausgang, self.akkuwache, einstellungen,
                                                 drehgeber=self.drehgeber, log=log)
        self.drehgeber.leser = GpioDerBedienung(self.hw)
        self._dreh_faden = None
        self.leser = None
        self._leser_sperre = threading.Lock()
        self._leser_naechster = 0.0
        self.aktuell, self.letzte_sicht, self.lesefehler = None, 0.0, 0
        self._aus_sperre = threading.Lock()
        self.faehrt_runter = False
        self._warte_kennung, self._moment_gesagt, self._netz_gesagt = None, False, False
        self._moment_anzahl, self._moment_zuletzt = 0, None
        self._bereit_seit = None                # Spotify kennt die Box seit …, „bereit“ ist noch zu entscheiden
        self.st.bei_bereit = self._bereit

    # ------------------------------------------------------------ Hilfen für andere Teile

    def karte_info(self):
        """(liegt eine Karte?, Link oder None) – für die Ansage beim Play-Feld ohne Musik."""
        return self.aktuell is not None, self.zustand.get("link")

    def _fern(self, befehl):
        """Befehl aus der Eltern-App (fernbedienung.py), wirkt wie die Geste an der Box."""
        if self.faehrt_runter:
            self.log(f"App: Befehl „{befehl}“ ignoriert, die Box geht gerade aus.")
            return
        self.bed.fern(befehl)

    def _bereit(self):
        """Von der Steuerung (deren Faden): Spotify kennt die Box. Ob „bereit“ gesagt wird, entscheidet die
        Hauptschleife (_bereit_ansagen), denn nur sie weiß, ob schon eine Karte liegt."""
        self._bereit_seit = self.jetzt()

    def _bereit_ansagen(self):
        """„Peppa Box bereit“, einmal je Einschalten – aber nur, wenn die Box auf eine Karte wartet (Befund Jan
        24.12.2026: Ansage lag über der Musik oder kam Sekunden nach deren Beginn). Liegt schon eine Karte oder
        läuft Ton, ist die Musik die Rückmeldung und die Ansage entfällt für dieses Einschalten.
        Nicht in der Ruhezeit „keine Musik“."""
        if self._bereit_seit is None:
            return
        belegt = self.aktuell is not None or self.rueck.fliesst_irgendwo()
        if not belegt and self.jetzt() - self._bereit_seit < BEREIT_KARTE_S:
            return                                  # dem Kartenleser erst Zeit geben, eine liegende Karte zu finden
        self._bereit_seit = None
        if self.faehrt_runter or self.auto.sperrt():
            return
        if belegt:
            toene.einmal_je_einschalten("bereit", log=self.log, spieler=lambda name: self.log(
                "Ansage „bereit“ entfällt: Es liegt schon eine Karte oder Musik läuft."))
        else:
            toene.einmal_je_einschalten("bereit", log=self.log, spieler=self.ansager.sagen)

    def _dreh_starten(self):
        self._dreh_faden = threading.Thread(target=self.drehgeber.lauf, name="drehknopf", daemon=True)
        self._dreh_faden.start()

    # ------------------------------------------------------------ Start

    def starten(self):
        if self.sp is spotify:
            self.rueck.starten()                # vor allem anderen: Meldungen von Raspotify nicht verpassen
            self.sitzung.starten()
        self.ausgang.start()                    # Umschalten eingerichtet? Beginnt mit dem Lautsprecher
        try:
            if klang.eingerichtet():            # Klang (Equalizer) wie gespeichert
                klang.anwenden(einstellungen.laden()["klang"]["baender"], log=self.log)
        except Exception as e:
            self.log(f"Klang nicht gesetzt: {e!r}")
        try:
            self.auto.beim_start()              # Startlautstärke, bevor irgendetwas spielt
        except Exception as e:
            self.log(f"Startlautstärke nicht gesetzt: {e!r}")
        self.ansager.starten()
        self.klicker.starten()
        self.regler.starten()
        self.st.starten()
        self.hw.starten()
        fernbedienung.aufraeumen()              # Befehle von vor dem Start gelten nicht
        self.fern.starten()
        self._dreh_starten()
        self.ansager.vorbereiten()
        self._leser_pruefen(self.jetzt())
        status_schreiben(self.zustand)
        systemd_melden("READY=1")
        self._aus_melden_start()
        self.log("Warte auf Spotify, Karten werden schon gelesen.")

    def _faeden_pruefen(self):
        for name, lebt, starten in (("Spotify-Steuerung", self.st.lebt, self.st.starten),
                                    ("Bedienung", self.hw.lebt, self.hw.starten),
                                    ("Lautstärke", self.regler.lebt, self.regler.starten),
                                    ("Ansagen", self.ansager.lebt, self.ansager.starten),
                                    ("Klick", self.klicker.lebt, self.klicker.starten),
                                    ("Rückmeldung", lambda: self.sp is not spotify or self.rueck.lebt(),
                                     self.rueck.starten),
                                    ("Sitzungswache", lambda: getattr(self, "sitzung", None) is None or self.sitzung.lebt(),
                                     lambda: self.sitzung.starten()),
                                    ("Fernbedienung", lambda: getattr(self, "fern", None) is None or self.fern.lebt(),
                                     lambda: self.fern.starten()),
                                    ("Drehknopf", lambda: self._dreh_faden is not None and self._dreh_faden.is_alive(),
                                     self._dreh_starten)):
            if not lebt():
                self.log(f"{name} lief nicht mehr, neu gestartet.")
                starten()
        jetzt = self.jetzt()
        for name, zeichen in (("Bedienung", self.hw.lebenszeichen), ("Drehknopf", self.drehgeber.lebenszeichen)):
            if jetzt - zeichen > FADEN_HAENGT_S:
                self.log(f"{name} hängt seit über {FADEN_HAENGT_S} s – Player startet neu.")
                sys.stdout.flush()
                os._exit(1)

    # ------------------------------------------------------------ Kartenleser

    def _leser_pruefen(self, jetzt):
        if self.leser is not None or jetzt < self._leser_naechster:
            return
        try:
            self.leser = self.leser_fabrik()
            self.zustand["leser"] = None
        except Exception as e:
            self.leser = None
            self._leser_naechster = jetzt + LESER_NEU_VERSUCH_S
            text = f"Kartenleser nicht bereit: {e}"
            if self.zustand.get("leser") != text:
                self.log(text + f" – neuer Versuch alle {LESER_NEU_VERSUCH_S} s.")
            self.zustand["leser"] = text

    def _leser_neu(self):
        with self._leser_sperre:
            try:
                self.leser.close()
            except Exception:
                pass
            self.leser = None
        self._leser_naechster = 0.0
        self._leser_pruefen(self.jetzt())
        if self.leser is not None:
            self.log("Kartenleser neu eingerichtet.")

    def _karte_lesen(self):
        if self.leser is None:
            return
        with self._leser_sperre:
            try:
                self.leser.antenne(True)
                self.schritt()
                self.lesefehler = 0
            except Exception as e:                  # Lesefehler: melden, weiterlaufen
                self.lesefehler += 1
                self.log(f"Lesefehler: {e!r} – laufe weiter")
            finally:
                try:
                    self.leser.antenne(False)       # Funkfeld zwischen den Abfragen aus
                except Exception:
                    pass
        if self.lesefehler >= LESER_NEU_NACH:
            self.lesefehler = 0
            self._leser_neu()

    def _link_lesen(self):
        """Link von der aufgelegten Karte, mit ein paar Versuchen (Lesen kann mal haken)."""
        for _ in range(5):
            karte = self.leser.read_card()
            if karte and karte[1]:
                return karte[1]
            self.schlaf(0.05)
        return None

    def schritt(self):
        """Ein Durchlauf: Karte lesen und bei Wechsel der Steuerung den Wunsch melden (wartet nie auf das Netz)."""
        uid = self.leser.read_uid()
        if not uid and self.aktuell:                    # eine Karte müsste da sein: nicht dem ersten Fehlversuch glauben
            for _ in range(LESE_VERSUCHE - 1):
                self.schlaf(LESE_PAUSE_S)
                uid = self.leser.read_uid()
                if uid:
                    break
        jetzt = self.jetzt()
        if uid:
            self.letzte_sicht = jetzt
            try:
                auftrag = karten.auftrag_offen()
            except Exception as e:                      # ein kaputter Auftrag darf das Kartenlesen nie stoppen
                self.log(f"Auftrag lesen: {e!r}")
                auftrag = None
            if auftrag:
                self._link_offen = None
                self._auftrag_ausfuehren(uid, auftrag)
                return
            if uid != self.aktuell:
                self.aktuell = uid
                self._link_offen = None
                self.log(f"Karte {uid} erkannt.")
                self._karte_neu(uid, jetzt, erste=True)
            elif self._link_offen and self._link_offen[0] == uid:
                self._karte_neu(uid, jetzt, erste=False)
        elif self.aktuell and jetzt - self.letzte_sicht > (WEG_NACH_SCHNELL if self._karte_schnell() else WEG_NACH):
            self.log(f"Karte weg ({jetzt - self.letzte_sicht:.1f} s nicht gelesen).")
            self.weiche.karte_weg()
            self.aktuell = None
            self._link_offen = None
            self.zustand["link"] = None

    def _karte_neu(self, uid, jetzt, erste):
        """Link der Karte lesen und der Steuerung den Wunsch melden. Ist (noch) kein Link lesbar, wird es
        LINK_GEDULD_S lang bei jeder Abfrage wieder versucht, erst dann gilt die Karte als leer."""
        link = self._link_lesen()
        if not link:                                    # kein Link auf der Karte: Zuordnung in der Box (karten.json)
            link = karten.link_fuer_uid(uid)
        self.zustand["link"] = link
        uri = None
        if not link:
            if erste:
                self._link_offen = (uid, jetzt)
                self.weiche.karte_weg()                     # eine vorher spielende Karte ist auf jeden Fall weg
                return
            if jetzt - self._link_offen[1] < LINK_GEDULD_S:
                return
            self._link_offen = None
            self.log(f"Karte {uid}: kein Link gefunden. In der Eltern-Seite unter „Karten“ bespielen.")
            self.ansager.sagen("karte_leer")
        else:
            if not erste:
                self.log(f"Karte {uid}: Link erst beim wiederholten Lesen gefunden.")
            self._link_offen = None
            try:
                uri = medien.uri_aus_link(link) or self.sp.link_zu_uri(link)
            except ValueError:
                self.log(f"Karte {uid}: Link ist kein Spotify-Link: {link}")
                self.ansager.sagen("karte_leer")
        if uri and self.auto.sperrt():
            self.log(f"Karte {uid}: Ruhezeit, es wird nicht abgespielt.")
            self.ansager.sagen("ruhezeit")
            uri = None
        if uri:
            self.ansager.abbrechen("bereit")          # Karte während der Ansage aufgelegt: Musik geht vor
            self.weiche.karte_auf(uri)
        else:
            self.weiche.karte_weg()                         # Karte ohne Link ersetzt eine spielende Karte

    # ------------------------------------------------------------ Karte bespielen (Auftrag der Eltern-Seite)

    def _auftrag_ausfuehren(self, uid, auftrag):
        """Die Eltern-Seite hat "Karte bespielen" gestartet und jetzt liegt eine Karte im Fach: Link auf die
        Karte schreiben (NTAG), die Zuordnung zusätzlich in karten.json merken (gilt auch, wenn sich die Karte
        nicht beschreiben lässt) und das Ergebnis zurückmelden. Eine Karte mit anderem Link wird nur nach
        ausdrücklicher Bestätigung überschrieben. Spielt nichts ab: die Karte wird gerade neu bespielt."""
        self.aktuell = uid
        self.weiche.karte_weg()
        try:
            vorher = self._link_lesen() or karten.link_fuer_uid(uid)
            if vorher and vorher.rstrip("/") != auftrag["link"] and not auftrag.get("ueberschreiben"):
                try:
                    vorher_uri = medien.uri_aus_link(vorher) or self.sp.link_zu_uri(vorher)
                except ValueError:
                    vorher_uri = None
                self.log(f"Karte {uid}: trägt schon einen anderen Link, wartet auf Bestätigung zum Überschreiben.")
                karten.auftrag_ergebnis(auftrag, status="belegt", uid=uid, vorher_link=vorher, vorher_uri=vorher_uri,
                                        meldung="Auf dieser Karte ist schon etwas anderes. Überschreiben?")
                return
            if vorher and vorher.rstrip("/") == auftrag["link"]:
                erg = {"ok": True, "grund": "schon", "typ": None, "meldung": "Die Karte war schon richtig bespielt."}
            else:
                erg = self.leser.beschreiben(auftrag["link"])
                if erg.get("grund") == "keine_karte":   # Karte kurz weg: beim nächsten Durchlauf noch einmal
                    return
            auf_karte = bool(erg.get("ok"))
            if not auf_karte and erg.get("grund") in ("lesefehler", "schreibfehler", "pruefung", "zu_gross"):
                self.log(f"Karte {uid}: Schreiben ging nicht ({erg['grund']}).")
                karten.auftrag_ergebnis(auftrag, status="fehler", uid=uid, grund=erg["grund"], meldung=erg["meldung"])
                return
            meta = karten.meta_lesen(auftrag["uri"]) or {}
            karten.eintragen(uid, auftrag["uri"], titel=meta.get("titel"), auf_karte=auf_karte, typ=erg.get("typ"))
            self.zustand["link"] = auftrag["link"]
            hinweis = erg["meldung"] if auf_karte else (
                erg["meldung"] + " Die Box hat sich die Karte gemerkt: Sie spielt diese Playlist, aber nur an dieser Box.")
            self.log(f"Karte {uid}: bespielt ({'auf der Karte' if auf_karte else 'nur in der Box'}, {erg.get('typ')}).")
            karten.auftrag_ergebnis(auftrag, status="fertig", uid=uid, auf_karte=auf_karte, typ=erg.get("typ"),
                                    grund=erg.get("grund"), meldung=hinweis)
        except Exception as e:                          # nie das Kartenlesen mitreißen
            self.log(f"Karte bespielen: Fehler {e!r}")
            karten.auftrag_ergebnis(auftrag, status="fehler", uid=uid, grund="intern",
                                    meldung="Beim Bespielen ist ein Fehler aufgetreten. Bitte noch einmal versuchen.")

    # ------------------------------------------------------------ Rückmeldung, wenn Musik auf sich warten lässt

    def _warten_ansagen(self):
        w = self.weiche.wartezeit()
        kennung = self.weiche.wunsch_zeit
        if w is None or kennung != self._warte_kennung:
            self._warte_kennung = kennung
            self._moment_gesagt = self._netz_gesagt = False
            self._moment_anzahl, self._moment_zuletzt = 0, None
            if w is None:
                return
        if self.rueck.fliesst_irgendwo():                   # Musik ist schon zu hören (Tonausgabe meldet Ton), nur die
            self._moment_gesagt = True              # Prüfung bestätigt noch: kein „Einen Moment …“ (Befund 09.11.)
            self._moment_anzahl = MOMENT_MAX
        if w >= MOMENT_NACH_S and not self._moment_gesagt:
            self._moment_gesagt = True
            self._moment_anzahl, self._moment_zuletzt = 1, w
            self.ansager.sagen("moment")
        elif (self._moment_zuletzt is not None and self._moment_anzahl < MOMENT_MAX
              and w - self._moment_zuletzt >= MOMENT_WIEDER_S and not self._netz_gesagt):
            self._moment_anzahl += 1                # wartet weiter (z. B. Raspotify meldet sich erst an): nicht still
            self._moment_zuletzt = w
            self.ansager.sagen("moment")
        art = self.weiche.problem_art
        if w >= KEIN_NETZ_NACH_S and not self._netz_gesagt and art in ("netz", "anmeldung"):
            self._netz_gesagt = True
            self.ansager.sagen("anmeldung" if art == "anmeldung" else "kein_internet")

    # ------------------------------------------------------------ Ausschalten

    def sparzustand(self, grund, ansage="tschuess"):
        """In den Sparzustand (Ein-Taste 2 s, Auto-Aus): wie Ausschalten, aber der Pi läuft weiter, WLAN und
        Dienste sind aus, nur die Ein-Taste wacht (sparzustand.py). Aufwachen wie ein Einschalten:
        Startlautstärke und „bereit“ gelten wieder."""
        self.herunterfahren(grund, ansage, ziel="sparen")

    def _fuers_aufwachen_zuruecksetzen(self):
        einstellungen.lauf_loeschen("gestartet")                      # Startlautstärke wieder setzen
        try:                                    # sonst stoppt der alte Timer nach dem Wecken die Musik (24.12.2026)
            automatik.timer_abbrechen(lautstaerke, einstellungen)
        except Exception as e:
            self.log(f"Schlummer-Timer nicht gelöscht: {e!r}")
        try:
            os.remove(einstellungen.lauf_pfad("ansage-bereit"))      # „bereit“ wieder ansagen
        except OSError:
            pass

    def herunterfahren(self, grund, ansage="tschuess", ziel="aus"):
        with self._aus_sperre:
            if self.faehrt_runter:
                return
            self.faehrt_runter = True
        sparen = ziel == "sparen"
        self.log(f"{'Sparzustand' if sparen else 'Ausschalten'} ({grund}).")
        lief = self.weiche.pausieren()
        dev = self.st.dev if self.weiche.aktiv != "lokal" else None

        def pause():
            try:
                if dev:
                    self.sp.pause(dev)
            except Exception:
                pass
        p = threading.Thread(target=pause, daemon=True)
        p.start()
        geweckt = False
        if sparen:
            geweckt = self._warten_auf_taste(ansage, 6 if ansage else 5)
        elif ansage:
            self.ansager.sagen_und_warten(ansage, 6)
        else:
            self.ansager.warten(5)              # z. B. „Tschüss“ der Ein-Taste zu Ende sprechen lassen
        p.join(3)
        if geweckt:
            self._wach_bleiben(lief)
            return
        self.aufraeumen()
        if sparen:
            self._fuers_aufwachen_zuruecksetzen()
        if not sparen:
            einstellungen.aus_merken(grund)     # beim nächsten Start ins Protokoll (Befund 15.11.2026)
        ok, aus = (self.sparen_befehl if sparen else self.ausschalten_befehl)()
        if not ok:
            if not sparen:
                einstellungen.aus_abholen()
            self.log(f"{'Sparzustand' if sparen else 'Ausschalten'} fehlgeschlagen: {aus}")
            try:
                self.hw.wecken()                # Touchfelder wieder an (sie lagen schon schlafen)
            except Exception:
                pass
            with self._aus_sperre:
                self.faehrt_runter = False

    def _warten_auf_taste(self, ansage, zeit):
        """Sparzustand: Ansage („Tschüss“) zu Ende sprechen lassen und dabei auf die Ein-Taste achten. True =
        neuer Druck, die Box bleibt wach (Befund 03.12.2026: Drücke beim Einschlafen gingen verloren, weil bis zum
        Start der Wache niemand auf die Taste achtete). Ohne lesbare Taste wie bisher nur warten."""
        lesen = getattr(self.hw, "taste_jetzt", None)
        if lesen is None:
            if ansage:
                self.ansager.sagen_und_warten(ansage, zeit)
            else:
                self.ansager.warten(zeit)
            return False
        if ansage:
            self.ansager.sagen(ansage)
        beginn, tief = time.monotonic(), 0
        while True:
            fertig = self.ansager.warten(0.05)
            vergangen = time.monotonic() - beginn
            if vergangen >= SPAREN_RUHE_S:
                try:
                    gedrueckt = bool(lesen())
                except Exception:
                    gedrueckt = False
                tief = tief + 1 if gedrueckt else 0
                if tief >= SPAREN_PROBEN:
                    return True
            if vergangen >= zeit or (fertig and vergangen >= SPAREN_RUHE_S + 0.2 and tief == 0):
                return False
            if fertig:
                time.sleep(0.05)

    def _wach_bleiben(self, lief):
        """Ein-Taste beim Einschlafen gedrückt: Sparzustand abbrechen, Musik zur liegenden Karte geht weiter.
        Raspotify wurde noch nicht beendet: die Musik ist ohne Wartezeit wieder da."""
        self.log("Ein-Taste beim Einschlafen gedrückt: Box bleibt wach.")
        try:
            self.bed.taste_gesperrt = True      # dieser Druck ist verbraucht (sonst beim Loslassen Akku-Ansage)
        except Exception:
            pass
        self.ansager.sagen("start")
        lief = lief or bool(getattr(self.bed, "lief_vor_aus", False))
        if lief and self.weiche.karte_uri:
            self.weiche.karte_auf(self.weiche.karte_uri)
        with self._aus_sperre:
            self.faehrt_runter = False

    def aufraeumen(self):
        """Touch-Chip und Kartenleser schlafen legen (vor dem Ausschalten und beim Beenden)."""
        if getattr(self, "fortschritt", None) is not None:
            self.fortschritt.sichern(sofort=True)   # Stelle der Musik nicht verlieren
        try:
            self.hw.schlafen()
        except Exception:
            pass
        if self._leser_sperre.acquire(timeout=2):
            try:
                if self.leser is not None:
                    self.leser.schlafen()
            except Exception:
                pass
            finally:
                self._leser_sperre.release()

    # ------------------------------------------------------------ Start nach „ganz aus“ (Befund 15.11.2026)

    def _aus_melden_start(self):
        """War die Box zuletzt ganz aus? Grund und Uhrzeit ins Protokoll. Wie lange sie aus war, steht erst nach
        dem Zeitabgleich fest (keine Echtzeituhr): das meldet _aus_dauer_melden."""
        self._aus_marke = einstellungen.aus_abholen()
        if self._aus_marke:
            zeit = time.strftime("%d.%m. %H:%M:%S", time.localtime(self._aus_marke["zeit"]))
            self.log(f"Start nach „ganz aus“ ({self._aus_marke.get('grund')}, ausgeschaltet {zeit}).")

    def _aus_dauer_melden(self):
        marke = getattr(self, "_aus_marke", None)
        if not marke:
            return
        if not os.path.exists(ZEIT_ABGEGLICHEN):
            if laufzeit() > 600:                # ohne Zeitabgleich nach 10 min aufgeben
                self._aus_marke = None
            return
        self._aus_marke = None
        an = time.time() - laufzeit()           # Einschaltzeitpunkt nach richtiger Uhr
        minuten = (an - marke["zeit"]) / 60
        if minuten < 0:
            return
        self.log(f"Die Box war {minuten:.0f} min ganz aus (aus {time.strftime('%H:%M:%S', time.localtime(marke['zeit']))}, "
                 f"wieder an {time.strftime('%H:%M:%S', time.localtime(an))})."
                 + (" Sehr kurz – hat jemand gedrückt, oder ist sie von selbst angegangen?" if minuten < 3 else ""))

    # ------------------------------------------------------------ Hauptschleife

    def durchlauf(self):
        beginn = self.jetzt()
        self._leser_pruefen(beginn)
        self._karte_lesen()
        try:
            self._bereit_ansagen()
        except Exception as e:
            self._bereit_seit = None
            self.log(f"Ansage „bereit“: Fehler {e!r}")
        self._faeden_pruefen()
        try:
            self.auto.tick(self.st.dev)
        except Exception as e:                      # die Automatik darf die Kartenabfrage nie lahmlegen
            self.log(f"Automatik-Fehler: {e!r} – laufe weiter")
        try:
            self.weiche.tick()                      # eigene Dateien: Wächter, Spotify-App gestartet?
        except Exception as e:
            self.log(f"Weiche: Fehler {e!r}")
        try:
            self._warten_ansagen()
        except Exception as e:
            self.log(f"Rückmeldung: Fehler {e!r}")
        try:
            if getattr(self, "titelfolge", None):
                self.titelfolge.tick()
        except Exception as e:                      # darf nie die Kartenabfrage stören
            self.log(f"Titelfolge: Fehler {e!r}")
        try:
            self._stelle_merken()
        except Exception as e:                      # Merken darf nie die Kartenabfrage stören
            self.log(f"Stelle merken: Fehler {e!r}")
        try:
            self._aus_dauer_melden()
        except Exception as e:
            self._aus_marke = None
            self.log(f"Ausschaltdauer nicht bestimmbar: {e!r}")
        self.zustand.update(self.auto.status)
        self.zustand.update(self.weiche.status)
        self.zustand["karte"] = self.aktuell
        self.zustand["akku"] = self.akkuwache.status
        self.zustand["ausgang"] = self.ausgang.status
        self.zustand["raspotify"] = self.rueck.status
        self.zustand["ansage"] = self.ansager.zuletzt
        self.zustand["faehrt_runter"] = self.faehrt_runter
        status_schreiben(self.zustand)
        systemd_melden("WATCHDOG=1")
        return beginn

    def _tonfluss(self):
        """Fließt gerade Ton durch die Tonausgabe? True/False; None, wenn es niemand sicher weiß (Tonausgabe
        nicht eingerichtet oder der Empfang ihrer Meldungen läuft nicht) – dann wird nichts daraus gefolgert."""
        if not self.rueck.empfang_ok:
            return None
        return self.rueck.lokal()

    def _ton_irgendwo(self):
        """Wie _tonfluss, aber Spotify oder eigene Dateien (Automatik: Auto-Aus, Schlummer-Timer)."""
        if not self.rueck.empfang_ok:
            return None
        if self.rueck.lokal_fliesst():
            return True
        return self.rueck.lokal()

    def _karte_zu_ende(self):
        """Ist die Karte zu Ende gehört (letzter Titel lief aus)? Aus den Ereignissen von librespot."""
        return self.rueck.am_ende()

    def _stelle_merken(self):
        """Jede Sekunde: Wo ist die Musik der liegenden Karte? (aus den librespot-Ereignissen)"""
        if self.fortschritt is None:
            return
        ist = self.st.ist
        karte = ist[1] if ist and ist[0] == "spielt" else None
        if karte:
            stelle = self.rueck.stelle()
            if stelle:
                self.fortschritt.merken(karte, *stelle)
            alter = self.rueck.status.get("ereignis_vor_s")
            if alter is not None and alter > 5 and self.rueck.am_ende():
                self.fortschritt.vergessen(karte)   # zu Ende gehört: nächstes Mal von vorn
        elif self._spielte:
            self.fortschritt.sichern(sofort=True)   # Pause/Karte weg: Stelle gleich auf die Karte schreiben
        self._spielte = karte

    def _karte_schnell(self):
        """Karte häufig abfragen? Nur am Lautsprecher (mit Kopfhörern rauschte das Funkfeld hörbar)."""
        return getattr(getattr(self, "ausgang", None), "eingesteckt", None) is not True

    def bis_zum_naechsten_durchlauf(self, beginn):
        """Zeit bis zum nächsten Durchlauf (ABFRAGE): am Lautsprecher dazwischen die Karte alle KARTE_TAKT_S lesen."""
        while True:
            rest = ABFRAGE - (self.jetzt() - beginn)
            if rest <= 0.05 or not self._karte_schnell():
                self.schlaf(max(0.05, rest))
                return
            self.schlaf(min(KARTE_TAKT_S, rest))
            if ABFRAGE - (self.jetzt() - beginn) > 0.05:      # sonst liest gleich der Durchlauf selbst
                self._karte_lesen()

    def lauf(self):
        self.starten()
        while True:
            beginn = self.durchlauf()
            self.bis_zum_naechsten_durchlauf(beginn)


def main():
    player = Player()

    def beenden(signum, frame):
        raise SystemExit(0)
    signal.signal(signal.SIGTERM, beenden)
    try:
        player.lauf()
    finally:
        player.aufraeumen()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
