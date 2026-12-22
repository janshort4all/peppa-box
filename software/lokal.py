"""Spieler für eigene Dateien auf der Box (medien.py). Gleiche Schnittstelle wie die Spotify-Steuerung
(karte_auf, karte_weg, taste_play, von_vorn, pausieren, taste_springen, taste_spulen, extern_pausiert, wartezeit,
status), damit Bedienung, Fernbedienung und Automatik ohne Sonderweg funktionieren (die Weiche verteilt, weiche.py).

Ton: je Titel ein ffmpeg (S16_LE, 44,1 kHz, Stereo, Lautheitsausgleich, bei Anheben ein Begrenzer gegen Übersteuern)
in **dieselbe Tonausgabe wie Spotify** (ausgabe.py, Zusatz PEPPA_QUELLE=lokal). Equalizer, Kopfhörer-Umschaltung,
Musik-Absenken bei Ansagen, Klick und Haltetöne gelten damit automatisch. Die Tonausgabe bleibt zwischen den Titeln
offen: keine Lücke, kein Knacken. Die Stelle ist exakt bekannt (weitergereichte Bytes, 176 400 je Sekunde).

Regeln wie bei Spotify: „zurück“ in den ersten 3 s = voriger Titel, sonst Titel von vorn; nach dem letzten Titel Stille,
die gemerkte Stelle wird vergessen (zu Ende gehört); sonst Weiterspielen an der gemerkten Stelle 3 s davor
(fortschritt.py, eigene Datei fortschritt-lokal.json). Pause beendet ffmpeg und die Tonausgabe sofort (SIGINT, die
Tonausgabe räumt dann sauber auf und gibt die Pi-Klinke frei).

Wächter: Fließt bei gewünschter Musik 6 s kein Ton, startet die Wiedergabe an der Stelle neu (höchstens zweimal, zählt
neu nach 5 min Musik oder jeder Bedienung). Ein Titel, der sich nicht lesen lässt, wird übersprungen.
"""
import os
import signal
import subprocess
import sys
import threading
import time

import fortschritt as fortschritt_mod
import medien

ORDNER = os.path.dirname(os.path.abspath(__file__))
FFMPEG = "/usr/bin/ffmpeg" if os.path.exists("/usr/bin/ffmpeg") else "ffmpeg"
BYTES_JE_S = 44100 * 2 * 2
BLOCK = BYTES_JE_S // 10                 # 0,1 s je Stück
ZURUECK_GRENZE_MS = 3000                 # „zurück“ später im Titel = Titel von vorn (wie Spotify)
STILL_S = 6.0                            # so lange kein Ton bei gewünschter Musik -> neu starten
WAECHTER_MAX = 2
WAECHTER_FRISCH_S = 300.0
SPOTIFY_GEDULD_S = 3.0                   # so lange auf das Ende der Spotify-Tonausgabe warten …
SPOTIFY_ZWANG_S = 8.0                    # … danach Spotify abwürgen und noch so lange warten
STOPP_WARTEN_S = 3.0
PUFFER_MS = 400                          # so viel Ton steckt beim Anhalten noch in Tonausgabe und aplay (geht verloren):
                                         # die Stelle wird um so viel zurückgesetzt, damit beim Weiterspielen nichts fehlt
LIMIT = 0.891                            # −1 dBFS


def ausgabe_befehl():
    """Die Tonausgabe aus dem Repository (läuft unter dem Player-Benutzer; die root-Kopie ist für Raspotify)."""
    return [sys.executable, "-I", os.path.join(ORDNER, "ausgabe.py")]


def ausgabe_umgebung():
    import toene
    return dict(os.environ, PEPPA_QUELLE="lokal", PEPPA_AUSGABE_STATUS=toene.MISCH_STATUS_LOKAL)


def ffmpeg_befehl(pfad, start_ms, dauer_ms, gain_db, ffmpeg=FFMPEG):
    args = [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error"]
    if start_ms > 0:
        args += ["-ss", f"{start_ms / 1000:.3f}"]
    args += ["-i", pfad]
    if dauer_ms is not None:
        args += ["-t", f"{max(0, dauer_ms) / 1000:.3f}"]
    args += ["-vn", "-map", "0:a:0"]
    if gain_db:
        f = f"volume={gain_db:.1f}dB"
        if gain_db > 0:
            f += f",alimiter=limit={LIMIT}:level=0"
        args += ["-af", f]
    return args + ["-f", "s16le", "-ar", "44100", "-ac", "2", "pipe:1"]


def fortschritt_datei():
    return os.path.join(os.path.expanduser("~/.config/peppa-box"), "fortschritt-lokal.json")


class LokalSpieler:
    def __init__(self, log=print, sagen=None, jetzt=time.monotonic, fortschritt=None, ffmpeg=FFMPEG,
                 ausgabe=ausgabe_befehl, umgebung=ausgabe_umgebung, spotify_frei=None, spotify_abwuergen=None,
                 schlaf=time.sleep):
        self.log, self.sagen, self.jetzt, self.schlaf = log, sagen, jetzt, schlaf
        self.ffmpeg, self.ausgabe, self.umgebung = ffmpeg, ausgabe, umgebung
        self.spotify_frei = spotify_frei          # () -> True, wenn die Spotify-Tonausgabe den Ausgang freigegeben hat
        self.spotify_abwuergen = spotify_abwuergen
        self.fortschritt = fortschritt if fortschritt is not None else fortschritt_mod.Fortschritt(
            datei=fortschritt_datei(), log=log, praefix="lokal:")
        self._sperre = threading.Condition()
        self.karte_uri = None       # Adresse der liegenden Karte (Box- oder Spotify-Adresse)
        self.kennung = None         # Inhalt (medien.py)
        self.liste, self.gain = [], 0.0
        self.titel = None           # Titel des Inhalts (Anzeige)
        self.wunsch = None          # None | "spielen"
        self.wunsch_zeit = None
        self.index, self.pos_ms = 0, 0
        self._sprung = False        # Titel/Stelle wurde von außen geändert: aktuelles ffmpeg beenden
        self._nr = 0                # Nummer der aktuellen Sitzung (eine Sitzung = ein Wiedergabe-Faden)
        self._faden = None
        self._faden_nr = None
        self._aus = None            # Prozess der Tonausgabe
        self._ff = None             # Prozess des Dekoders
        self.ton_zeit = None        # wann zuletzt Ton weitergereicht wurde
        self.problem = None
        self.waechter_versuche = 0
        self.musik_seit = None
        self._gemerkt = 0.0

    # ------------------------------------------------------------ von der Weiche

    def karte_auf(self, uri, kennung):
        """Karte mit diesem Inhalt liegt: an der gemerkten Stelle spielen. False, wenn der Inhalt nicht spielbar ist."""
        inhalt = medien.laden(kennung)
        liste = medien.titelliste(inhalt) if inhalt else []
        if not liste:
            return False
        with self._sperre:
            neu = kennung != self.kennung
            self.karte_uri, self.kennung = uri, kennung
            self.liste, self.gain = liste, float(inhalt.get("gain_db") or 0.0)
            self.titel = inhalt.get("titel")
            if neu or self.wunsch != "spielen":
                self._stelle_setzen()
            self.problem = None
            self._spielen()
        return True

    def _stelle_setzen(self):
        self.index, self.pos_ms = 0, 0
        try:
            st = self.fortschritt.stelle("lokal:" + self.kennung)
        except Exception:
            st = None
        if st:
            kennung = st["titel"][len("lokal:"):]
            for i, t in enumerate(self.liste):
                if t["kennung"] == kennung:
                    self.index, self.pos_ms = i, int(st["position_ms"])
                    break

    def karte_weg(self):
        with self._sperre:
            self.karte_uri = None
            if self.wunsch == "spielen":
                self._anhalten()
        self._warten_bis_still()

    def taste_play(self):
        with self._sperre:
            if self.wunsch == "spielen":
                self._anhalten()
                return "pause"
            if self.karte_uri and self.kennung:
                self.waechter_versuche = 0
                self._spielen()
                return "weiter"
            return "keine_karte"

    def von_vorn(self):
        with self._sperre:
            if not self.karte_uri or not self.kennung:
                return False
            self.index, self.pos_ms = 0, 0
            self._sprung = True
            self.waechter_versuche = 0
            self._spielen()
        try:
            self.fortschritt.vergessen("lokal:" + self.kennung)
        except Exception as e:
            self.log(f"Gemerkte Stelle nicht gelöscht: {e!r}")
        return True

    def titel_waehlen(self, kennung, stueck):
        """Titelliste der App: genau diesen Titel von Anfang an spielen, auch aus der Pause. False, wenn inzwischen eine
        andere Karte liegt oder es den Titel nicht mehr gibt. Die Liste wird dabei frisch gelesen (die App zeigt den
        neuesten Stand, auch wenn der Inhalt bei liegender Karte geändert wurde)."""
        inhalt = medien.laden(kennung)
        liste = medien.titelliste(inhalt) if inhalt else []
        nr = next((i for i, t in enumerate(liste) if t["kennung"] == stueck), None)
        with self._sperre:
            if nr is None or not self.karte_uri or kennung != self.kennung:
                return False
            self.liste, self.index, self.pos_ms = liste, nr, 0
            self._sprung = True
            self.waechter_versuche = 0
            self.problem = None
            self._spielen()
        return True

    def pausieren(self):
        with self._sperre:
            if self.wunsch == "spielen":
                self._anhalten()
                return True
            return False

    def extern_pausiert(self):
        """Automatik (Timer, Ruhezeit) oder ein Wechsel zu Spotify: anhalten, die Karte bleibt gemerkt."""
        with self._sperre:
            self._anhalten()
        self._warten_bis_still()

    def stopp(self):
        self.extern_pausiert()

    def taste_springen(self, richtung):
        with self._sperre:
            if self.wunsch != "spielen":
                return False
            self.waechter_versuche = 0
            if richtung > 0:
                self.index, self.pos_ms = self.index + 1, 0
            elif self.pos_ms > ZURUECK_GRENZE_MS:
                self.pos_ms = 0
            else:
                self.index, self.pos_ms = max(0, self.index - 1), 0
            self._sprung = True
            self._sperre.notify_all()
            return True

    def taste_spulen(self, ms):
        with self._sperre:
            if self.wunsch != "spielen" or self.index >= len(self.liste):
                return False
            pos = self.pos_ms + int(ms)
            dauer = self.liste[self.index]["dauer_ms"]
            if pos < 0:
                pos = 0
            if dauer and pos >= dauer:
                self.index, pos = self.index + 1, 0
            self.pos_ms = pos
            self._sprung = True
            self._sperre.notify_all()
            return True

    def reparatur(self, grund):
        """Tonausgabe neu (z. B. vom Kopfhörer-Wächter): an derselben Stelle weiter."""
        with self._sperre:
            if self.wunsch != "spielen":
                return
            self.log(f"Eigene Dateien: Ton neu ({grund}).")
            self._nr += 1                           # alte Sitzung endet, neue beginnt an der Stelle
            self._faden_starten()

    def spielt(self):
        with self._sperre:
            return self.wunsch == "spielen" and self._faden is not None and self._faden.is_alive()

    def wartezeit(self):
        with self._sperre:
            if self.wunsch != "spielen" or self.wunsch_zeit is None:
                return None
            if self.ton_zeit is not None and self.ton_zeit >= self.wunsch_zeit:
                return None
            return self.jetzt() - self.wunsch_zeit

    @property
    def status(self):
        with self._sperre:
            t = self.liste[self.index] if 0 <= self.index < len(self.liste) else None
            return {"wiedergabe": "spielt" if self.wunsch == "spielen" else "pause" if self.karte_uri else None,
                    "lokal": {"kennung": self.kennung, "titel": self.titel, "nr": self.index + 1,
                              "anzahl": len(self.liste), "stueck": t["name"] if t else None,
                              "stueck_kennung": t["kennung"] if t else None,
                              "dauer_s": round(t["dauer_ms"] / 1000) if t and t["dauer_ms"] else None,
                              "stelle_s": round(self.pos_ms / 1000), "problem": self.problem}}

    # ------------------------------------------------------------ jede Sekunde (Weiche.tick)

    def tick(self):
        jetzt = self.jetzt()
        with self._sperre:
            if self.wunsch != "spielen":
                return
            if self.musik_seit is not None and jetzt - self.musik_seit > WAECHTER_FRISCH_S:
                self.waechter_versuche = 0
            lebt = self._faden is not None and self._faden.is_alive() and self._faden_nr == self._nr
            seit = max(self.wunsch_zeit or jetzt, self.ton_zeit or 0)
            if lebt and jetzt - seit < STILL_S + (SPOTIFY_GEDULD_S + SPOTIFY_ZWANG_S if self.ton_zeit is None else 0):
                return
            if self.waechter_versuche >= WAECHTER_MAX:
                self.problem = "Die eigenen Dateien ließen sich nicht abspielen. Ein Tipp auf Play versucht es noch einmal."
                self.log("Eigene Dateien: kein Ton, gebe auf.")
                self._anhalten()
                return
            self.waechter_versuche += 1
            self.log(f"Eigene Dateien: {'kein Ton' if lebt else 'Wiedergabe beendet'} – neu an der Stelle "
                     f"(Versuch {self.waechter_versuche}).")
            self.wunsch_zeit = jetzt
            self._nr += 1
            self._faden_starten()

    # ------------------------------------------------------------ intern (unter der Sperre)

    def _spielen(self):
        if self.wunsch != "spielen":
            self.wunsch_zeit = self.jetzt()
        self.wunsch = "spielen"
        if self._faden is None or not self._faden.is_alive() or self._faden_nr != self._nr:
            self._nr += 1
            self._faden_starten()
        self._sperre.notify_all()

    def _anhalten(self):
        if self.wunsch == "spielen":
            self.pos_ms = max(0, self.pos_ms - PUFFER_MS)
        self.wunsch = None
        self._nr += 1
        self._merken(sofort=True)
        for p in (self._ff,):
            _beenden(p, signal.SIGKILL)
        _beenden(self._aus, signal.SIGINT)        # Tonausgabe räumt auf und gibt den Ausgang frei
        self._sperre.notify_all()

    def _faden_starten(self):
        nr = self._faden_nr = self._nr
        self._faden = threading.Thread(target=self._sitzung, args=(nr,), name="lokal-wiedergabe", daemon=True)
        self._faden.start()

    def _warten_bis_still(self):
        f = self._faden
        if f is not None and f is not threading.current_thread():
            f.join(STOPP_WARTEN_S)

    def _merken(self, sofort=False):
        if not self.kennung or not (0 <= self.index < len(self.liste)):
            return
        try:
            self.fortschritt.merken("lokal:" + self.kennung, "lokal:" + self.liste[self.index]["kennung"],
                                    self.pos_ms, sofort=sofort)
        except Exception as e:
            self.log(f"Stelle merken: {e!r}")

    def _gilt(self, nr):
        return nr == self._nr and self.wunsch == "spielen"

    # ------------------------------------------------------------ Wiedergabe-Faden

    def _spotify_abwarten(self, nr):
        """Die Pi-Klinke hat keinen Mischer: erst spielen, wenn die Spotify-Tonausgabe beendet ist."""
        if self.spotify_frei is None:
            return True
        ende = time.monotonic() + SPOTIFY_GEDULD_S
        gewuergt = False
        while True:
            with self._sperre:
                if not self._gilt(nr):
                    return False
            try:
                frei = self.spotify_frei()
            except Exception:
                frei = True
            if frei:
                return True
            if time.monotonic() >= ende:
                if gewuergt:
                    self.log("Eigene Dateien: Spotify gibt den Ausgang nicht frei, spiele trotzdem.")
                    return True
                gewuergt = True
                ende = time.monotonic() + SPOTIFY_ZWANG_S
                self.log("Eigene Dateien: Spotify spielt noch – wird beendet.")
                if self.spotify_abwuergen:
                    try:
                        self.spotify_abwuergen()
                    except Exception as e:
                        self.log(f"Spotify beenden: {e!r}")
            self.schlaf(0.1)

    def _ausgabe_starten(self):
        p = subprocess.Popen(self.ausgabe(), stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, env=self.umgebung(),
                             bufsize=0)
        with self._sperre:
            self._aus = p
        return p

    def _sitzung(self, nr):
        if not self._spotify_abwarten(nr):
            return
        try:
            aus = self._ausgabe_starten()
        except OSError as e:
            with self._sperre:
                self.problem = f"Tonausgabe startet nicht: {e}"
            self.log(f"Eigene Dateien: Tonausgabe startet nicht ({e!r}).")
            return
        kaputt = set()
        aus_neu = 0
        ff = None
        natuerlich = False                      # Ende des letzten Titels: Tonausgabe ausspielen lassen
        try:
            while True:
                with self._sperre:
                    if not self._gilt(nr):
                        return
                    self._sprung = False
                    idx, pos = self.index, self.pos_ms
                    alle_kaputt = len(kaputt) >= len(self.liste)
                    if alle_kaputt:
                        self.problem = "Keine der Dateien ließ sich abspielen."
                        self.wunsch = None
                        self.index, self.pos_ms = 0, 0
                    elif idx >= len(self.liste):
                        self._zu_ende()
                        natuerlich = True
                        return
                    else:
                        t = self.liste[idx]
                if alle_kaputt:
                    self.log("Eigene Dateien: keine Datei ließ sich abspielen.")
                    if self.sagen:
                        self.sagen("karte_leer")
                    return
                try:
                    pfad = medien.dateipfad(t["datei"])
                except ValueError:
                    pfad = ""
                rest = None if t["ende_ms"] is None else t["ende_ms"] - t["start_ms"] - pos
                try:
                    ff = subprocess.Popen(ffmpeg_befehl(pfad, t["start_ms"] + pos, rest, self.gain, self.ffmpeg),
                                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL)
                except OSError as e:
                    with self._sperre:
                        self.problem = f"ffmpeg fehlt: {e}"
                        self.wunsch = None
                    self.log(f"Eigene Dateien: ffmpeg startet nicht ({e!r}).")
                    return
                with self._sperre:
                    self._ff = ff
                menge, abgebrochen = 0, False
                while True:
                    stueck = ff.stdout.read(BLOCK)
                    if not stueck:
                        break
                    try:
                        aus.stdin.write(stueck)
                    except (BrokenPipeError, OSError, ValueError):
                        with self._sperre:
                            if not self._gilt(nr):
                                return
                        aus_neu += 1
                        if aus_neu > 3:
                            with self._sperre:
                                self.problem = "Die Tonausgabe endet immer wieder."
                                self.wunsch = None
                            self.log("Eigene Dateien: Tonausgabe endet immer wieder, gebe auf.")
                            return
                        self.log("Eigene Dateien: Tonausgabe endete, neu geöffnet.")
                        aus = self._ausgabe_starten()
                        abgebrochen = True
                        break
                    menge += len(stueck)
                    with self._sperre:
                        if not self._gilt(nr):
                            return
                        if self._sprung:
                            abgebrochen = True
                            break
                        self.pos_ms = pos + int(menge * 1000 / BYTES_JE_S)
                        jetzt = self.jetzt()
                        if self.ton_zeit is None or self.ton_zeit < (self.wunsch_zeit or 0):
                            self.musik_seit = jetzt
                        self.ton_zeit = jetzt
                        if jetzt - self._gemerkt >= 1.0:
                            self._gemerkt = jetzt
                            self._merken()
                _beenden(ff, signal.SIGKILL)
                fehler = b""
                try:
                    fehler = ff.stderr.read() or b""
                except (OSError, ValueError):
                    pass
                ff.wait()
                for strom in (ff.stdout, ff.stderr):
                    try:
                        strom.close()
                    except OSError:
                        pass
                if abgebrochen:
                    continue
                with self._sperre:
                    if not self._gilt(nr) or self._sprung:
                        continue
                    if menge == 0 and pos == 0:
                        kaputt.add(idx)
                        self.log(f"Eigene Dateien: „{t['name']}“ lässt sich nicht lesen "
                                 f"({fehler.decode('utf-8', 'replace').strip()[:120] or ff.returncode}), übersprungen.")
                    else:
                        kaputt.discard(idx)
                    self.index, self.pos_ms = idx + 1, 0
                    self._merken(sofort=True)
        finally:
            _beenden(ff, signal.SIGKILL)
            with self._sperre:
                if self._aus is aus:
                    self._aus = None
                self._ff = None
            if natuerlich:
                try:
                    aus.stdin.close()               # Ende der Daten: die Tonausgabe spielt den Rest und endet von selbst
                except (OSError, ValueError):
                    pass
                try:
                    aus.wait(5)
                except subprocess.TimeoutExpired:
                    pass
            _beenden(aus, signal.SIGINT)
            try:
                aus.wait(2)
            except subprocess.TimeoutExpired:
                _beenden(aus, signal.SIGKILL)

    def _zu_ende(self):
        """Letzter Titel lief aus (unter der Sperre): Stille, nächstes Mal von vorn."""
        self.wunsch = None
        self.index, self.pos_ms = 0, 0
        self.log("Eigene Dateien: zu Ende gehört.")
        try:
            self.fortschritt.vergessen("lokal:" + self.kennung)
        except Exception:
            pass


def _beenden(p, sig):
    if p is None or p.poll() is not None:
        return
    try:
        if sig == signal.SIGINT:
            try:
                p.stdin.close()
            except (OSError, AttributeError, ValueError):
                pass
        p.send_signal(sig)
    except OSError:
        pass
