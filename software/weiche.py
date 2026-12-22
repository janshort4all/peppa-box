"""Weiche: verteilt Karte und Tasten auf Spotify (steuerung.py) oder eigene Dateien (lokal.py).

Kartenleser, Bedienung, Fernbedienung, Kopfhörer-Wächter und Automatik sprechen nur mit der Weiche; sie hat dieselbe
Schnittstelle wie die Spotify-Steuerung. Die bewährte Spotify-Steuerung bleibt dadurch unverändert.

Je Karte (Entscheidung Jan E1, 20.12.2026):
  Box-Adresse (peppa:lokal:…)        -> eigene Dateien; nicht fertig -> Ansage „noch nicht fertig“
  Spotify-Adresse mit Dateien        -> **immer** die Dateien (schneller, ohne Internet, kein Wechsel mitten im Hören);
                                        Dateien noch in Arbeit oder unbrauchbar -> Spotify wie bisher
  Spotify-Adresse ohne Dateien       -> Spotify wie bisher
Wechsel: Spotify -> Dateien: Spotify pausieren, die Dateien warten, bis die Spotify-Tonausgabe den Ausgang frei gibt
(Pi-Klinke ohne Mischer). Dateien -> Spotify: Dateien sofort beenden, dann Spotify.
Startet jemand über die Spotify-App auf der Box, während Dateien laufen, gewinnt die letzte Aktion (Dateien pausieren).
"""
import time

import medien

FREMD_S = 2.0                         # so lange fließt Spotify-Ton neben den Dateien -> jemand nutzt die Spotify-App


class Weiche:
    def __init__(self, st, lokal, rueck=None, log=print, sagen=None, jetzt=time.monotonic):
        self.st, self.lokal, self.rueck, self.log, self.sagen, self.jetzt = st, lokal, rueck, log, sagen, jetzt
        self.aktiv = None             # None | "spotify" | "lokal": wer die liegende Karte spielt
        self._fremd_seit = None

    # ------------------------------------------------------------ alles andere fragt die Spotify-Steuerung
    def __getattr__(self, name):
        if name in ("st", "lokal"):
            raise AttributeError(name)
        return getattr(self.st, name)

    @property
    def karte_uri(self):
        return self.lokal.karte_uri if self.aktiv == "lokal" else self.st.karte_uri

    @property
    def wunsch_zeit(self):
        return self.lokal.wunsch_zeit if self.aktiv == "lokal" else self.st.wunsch_zeit

    @property
    def problem_art(self):
        return None if self.aktiv == "lokal" else self.st.problem_art

    # ------------------------------------------------------------ Kartenleser

    def karte_auf(self, uri):
        try:
            inhalt = medien.fuer_karte(uri)
        except Exception as e:                    # die Medien-Ablage darf das Abspielen nie verhindern
            self.log(f"Eigene Dateien nicht lesbar: {e!r}")
            inhalt = None
        zustand = medien.zustand(inhalt) if inhalt else None
        if inhalt and zustand == "bereit":
            if self.aktiv != "lokal":
                self.st.karte_weg()               # Spotify pausieren (falls es spielte)
            self.aktiv = "lokal"
            if self.lokal.karte_auf(uri, inhalt["id"]):
                self.log(f"Karte spielt eigene Dateien: {inhalt.get('titel')}.")
                return
            self.aktiv = None
        if uri.startswith("spotify:"):
            if inhalt and zustand == "in_arbeit":
                self.log("Die Dateien zu dieser Karte sind noch nicht fertig – spiele Spotify.")
            if self.aktiv == "lokal":
                self.lokal.karte_weg()            # beendet die Dateien, gibt den Ausgang frei
            self.aktiv = "spotify"
            self.st.karte_auf(uri)
            return
        # Box-Adresse, deren Dateien nicht (mehr) spielbar sind
        self.lokal.karte_weg()
        self.st.karte_weg()
        self.aktiv = None
        if zustand == "in_arbeit":
            self.log("Karte: die Dateien werden noch vorbereitet.")
            self._sagen("nicht_fertig")
        else:
            self.log("Karte: zu dieser Box-Karte gibt es keine Dateien (mehr).")
            self._sagen("karte_leer")

    def karte_weg(self):
        if self.aktiv == "lokal":
            self.lokal.karte_weg()
        self.st.karte_weg()

    def _sagen(self, name):
        if self.sagen:
            try:
                self.sagen(name)
            except Exception:
                pass

    # ------------------------------------------------------------ Tasten (gleiche Rückgaben wie Steuerung)

    def _ziel(self):
        return self.lokal if self.aktiv == "lokal" else self.st

    def taste_play(self):
        return self._ziel().taste_play()

    def von_vorn(self):
        return self._ziel().von_vorn()

    def titel_waehlen(self, kennung, stueck):
        """Titelliste der App, nur für eigene Dateien."""
        return self.aktiv == "lokal" and self.lokal.titel_waehlen(kennung, stueck)

    def pausieren(self):
        return self._ziel().pausieren()

    def taste_springen(self, richtung):
        return self._ziel().taste_springen(richtung)

    def taste_spulen(self, ms):
        return self._ziel().taste_spulen(ms)

    def wartezeit(self):
        return self._ziel().wartezeit()

    def reparatur_anfordern(self, grund):
        if self.aktiv == "lokal" and self.lokal.spielt():
            self.lokal.reparatur(grund)
        else:
            self.st.reparatur_anfordern(grund)

    def extern_pausiert(self):
        self.lokal.extern_pausiert()
        self.st.extern_pausiert()

    # ------------------------------------------------------------ Automatik (Timer, Ruhezeit)

    def lokal_spielt(self):
        return self.aktiv == "lokal" and self.lokal.spielt()

    # ------------------------------------------------------------ Zustand und Wache (jede Sekunde)

    @property
    def status(self):
        s = dict(self.st.status)
        if self.aktiv == "lokal":
            ls = self.lokal.status
            s["wiedergabe"] = ls["wiedergabe"]
            s["lokal"] = ls["lokal"]
            s["problem"], s["problem_art"] = ls["lokal"].get("problem"), None
        s["quelle"] = self.aktiv
        return s

    def tick(self):
        if self.aktiv != "lokal":
            self._fremd_seit = None
            return
        self.lokal.tick()
        r = self.rueck
        fremd = bool(r is not None and self.lokal.spielt() and r.fliesst() and r.spielt is True)
        if not fremd:
            self._fremd_seit = None
            return
        jetzt = self.jetzt()
        if self._fremd_seit is None:
            self._fremd_seit = jetzt
        elif jetzt - self._fremd_seit >= FREMD_S:
            self.log("Spotify wurde über die App gestartet – eigene Dateien pausiert.")
            self.lokal.extern_pausiert()
            self._fremd_seit = None

    def spotify_frei(self):
        """Hat die Spotify-Tonausgabe den Ausgang freigegeben? (für lokal.py)"""
        if self.rueck is None or not hasattr(self.rueck, "spotify_ausgabe_aktiv"):
            return True
        return not self.rueck.spotify_ausgabe_aktiv()

    def spotify_abwuergen(self):
        """Spotify spielt trotz Pause weiter (z. B. ohne Internet, Pause kommt nicht an): Wunsch ablegen und Raspotify
        neu starten, das beendet den Ton sicher (wie das letzte Mittel des Schlummer-Timers)."""
        self.st.extern_pausiert()
        self.st.reparatur_anfordern("Eigene Dateien sollen spielen, Spotify-Ton läuft noch")
