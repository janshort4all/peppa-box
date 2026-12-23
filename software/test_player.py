"""Probelauf des ganzen Players mit nachgebautem Kartenleser, Spotify, Ansager und Hardware.
Aufruf: cd software && python3 -m unittest -v test_player
"""
import json
import os
import tempfile
import time
import unittest
from unittest import mock

import ausgang
import einstellungen
import karten
import peppa_player


class Uhr:
    def __init__(self):
        self.t = 500.0

    def __call__(self):
        return self.t


class FakeLeser:
    def __init__(self):
        self.karte = None              # (uid, link)
        self.fehler = 0
        self.schlaeft = False
        self.geschlossen = False
        self.schreiben = []            # Links, die auf die Karte geschrieben wurden
        self.schreib_antwort = {"ok": True, "grund": "ok", "typ": "ntag", "meldung": "Der Link steht jetzt auf der Karte."}
        self.schreib_fehler = None

    def beschreiben(self, link):
        if self.schreib_fehler:
            raise self.schreib_fehler
        self.schreiben.append(link)
        erg = dict(self.schreib_antwort)
        if erg["ok"] and self.karte:
            self.karte = (self.karte[0], link)
        return erg

    def read_uid(self):
        if self.fehler:
            self.fehler -= 1
            raise OSError("SPI")
        return self.karte[0] if self.karte else None

    def read_card(self, mit_link=True):
        return self.karte

    def antenne(self, an):
        pass

    def schlafen(self):
        self.schlaeft = True

    def close(self):
        self.geschlossen = True


class FakeAnsager:
    def __init__(self):
        self.gesagt, self.gewartet, self.abgebrochen = [], [], []
        self.zuletzt = None

    def sagen(self, name):
        self.gesagt.append(name)

    def abbrechen(self, name):
        self.abgebrochen.append(name)

    def sagen_und_warten(self, name, zeit=8):
        self.gesagt.append(name)
        self.gewartet.append(name)
        return True

    def warten(self, zeit=5):
        self.gewartet.append(None)
        return True

    def starten(self):
        pass

    def lebt(self):
        return True

    def vorbereiten(self):
        pass


class FakeHardware:
    def __init__(self):
        self.lebenszeichen = time.monotonic()
        self.gpio = None
        self.schlaeft = False

    def starten(self):
        pass

    def lebt(self):
        return True

    def schlafen(self):
        self.schlaeft = True


class FakeSp:
    """Spotify-Modul (nur was der Player selbst braucht; die Steuerung läuft hier nicht als Faden)."""
    link_zu_uri = staticmethod(__import__("spotify").link_zu_uri)

    def __init__(self):
        self.pausen = []

    def pause(self, dev):
        self.pausen.append(dev)
        return 204, None


class Probelauf(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        for ziel, name, wert in ((einstellungen, "LAUF", self.tmp.name),
                                 (peppa_player, "STATUS_DATEI", os.path.join(self.tmp.name, "status.json")),
                                 (ausgang.Helfer, "zeigen", lambda self: "lautsprecher")):
            p = mock.patch.object(ziel, name, wert)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.dict(os.environ, {"HOME": self.tmp.name})
        p.start()
        self.addCleanup(p.stop)
        einstellungen._cache["mtime"] = None
        self.uhr = Uhr()
        self.leser = FakeLeser()
        self.fabrik_fehler = 0
        self.ansager = FakeAnsager()
        self.hw = FakeHardware()
        self.sp = FakeSp()
        self.aus = []
        self.aus_ok = True
        self.spar = []
        self.spar_ok = True

        def fabrik():
            if self.fabrik_fehler:
                self.fabrik_fehler -= 1
                raise OSError("Kartenleser antwortet nicht (Version 0x00)")
            return self.leser
        self.pl = peppa_player.Player(sp=self.sp, leser_fabrik=fabrik, ansager=self.ansager, hardware=self.hw,
                                      ausschalten=lambda: (self.aus.append(1) or (self.aus_ok, "x")),
                                      sparen=lambda: (self.spar.append(1) or (self.spar_ok, "x")),
                                      jetzt=self.uhr, schlaf=lambda s: None, log=lambda t: None)
        self.pl.st.karte_auf = mock.Mock(wraps=self.pl.st.karte_auf)
        self.pl.st.karte_weg = mock.Mock(wraps=self.pl.st.karte_weg)
        self.pl._faeden_pruefen = lambda: None          # Fäden laufen in diesem Test nicht

    def runde(self, n=1):
        for _ in range(n):
            self.pl.durchlauf()
            self.uhr.t += 1.0

    def test_karte_mit_link_startet_und_weg_pausiert(self):
        self.leser.karte = ("AA:BB", "https://open.spotify.com/playlist/37i9dQZF1DX?si=1")
        self.runde(2)
        self.pl.st.karte_auf.assert_called_once_with("spotify:playlist:37i9dQZF1DX")
        self.leser.karte = None
        self.runde(5)                                   # „weg“ gilt seit dem Audit erst nach 3 s
        self.pl.st.karte_weg.assert_called()
        with open(peppa_player.STATUS_DATEI) as f:
            z = json.load(f)
        self.assertIsNone(z["karte"])
        for k in ("akku", "ausgang", "spotify_bereit", "problem_art", "faehrt_runter"):
            self.assertIn(k, z)

    def test_leere_karte_und_fremder_link_sagen_es(self):
        self.leser.karte = ("AA:BB", None)
        self.runde()
        self.assertEqual(self.ansager.gesagt, [])       # seit dem Audit: erst weiter versuchen (LINK_GEDULD_S)
        self.runde(4)
        self.leser.karte = ("CC:DD", "https://example.com/")
        self.runde()
        self.assertEqual(self.ansager.gesagt, ["karte_leer", "karte_leer"])
        self.assertEqual(self.pl.karte_info(), (True, "https://example.com/"))

    def test_ruhezeit_karte_sagt_ruhezeit(self):
        self.pl.auto.sperrt = lambda: True
        self.leser.karte = ("AA:BB", "spotify:album:x")
        self.runde()
        self.assertEqual(self.ansager.gesagt, ["ruhezeit"])
        self.pl.st.karte_auf.assert_not_called()

    def test_leser_fehlt_beim_start_rest_laeuft_weiter(self):
        self.fabrik_fehler = 2
        self.runde()
        self.assertIn("Kartenleser nicht bereit", self.pl.zustand["leser"])
        self.assertTrue(os.path.exists(peppa_player.STATUS_DATEI))       # Status trotzdem
        self.runde(9)
        self.assertIsNone(self.pl.leser)                                  # zweiter Versuch nach 10 s scheitert auch
        self.runde(11)
        self.assertIs(self.pl.leser, self.leser)
        self.assertIsNone(self.pl.zustand["leser"])

    def test_lesefehler_richtet_neu_ein(self):
        self.runde()
        self.leser.fehler = 5
        self.runde(5)
        self.assertTrue(self.leser.geschlossen)
        self.assertIs(self.pl.leser, self.leser)

    def test_ausschalten_einmal_mit_aufraeumen(self):
        self.runde()
        self.pl.st.dev = "D"
        self.pl.herunterfahren("Ein-Taste", None)
        self.pl.herunterfahren("Ein-Taste", None)
        self.assertEqual(self.aus, [1])
        self.assertEqual(self.ansager.gewartet, [None])                  # „Tschüss“ zu Ende abwarten
        self.assertTrue(self.hw.schlaeft and self.leser.schlaeft)
        self.assertEqual(self.sp.pausen, ["D"])

    def test_ausschalten_mit_ansage_und_fehlschlag(self):
        self.aus_ok = False
        self.pl.herunterfahren("Akku leer", "akku_leer")
        self.assertEqual(self.ansager.gewartet, ["akku_leer"])
        self.assertFalse(self.pl.faehrt_runter)                           # neuer Versuch möglich
        self.pl.herunterfahren("Akku leer", "akku_leer")
        self.assertEqual(len(self.aus), 2)

    def test_auto_aus_geht_in_den_sparzustand_ohne_ansage(self):
        einstellungen.speichern({"auto_aus": {"an": True, "minuten": 5}})
        self.pl.auto.letzte_aktivitaet = time.monotonic() - 400
        self.pl.auto.spotify.spielt = lambda dev: False
        self.runde()
        self.assertEqual((self.spar, self.aus), ([1], []))
        self.assertNotIn("tschuess", self.ansager.gesagt)

    def test_sparzustand_einmal_mit_aufraeumen_und_zuruecksetzen(self):
        self.runde()
        self.pl.st.dev = "D"
        einstellungen.lauf_schreiben("gestartet", {"zeit": 1})
        open(einstellungen.lauf_pfad("ansage-bereit"), "w").close()
        self.pl.sparzustand("Ein-Taste", None)
        self.pl.sparzustand("Ein-Taste", None)
        self.assertEqual((self.spar, self.aus), ([1], []))               # nicht ausgeschaltet, nur einmal
        self.assertEqual(self.ansager.gewartet, [None])                  # „Tschüss“ zu Ende abwarten
        self.assertTrue(self.hw.schlaeft and self.leser.schlaeft)
        self.assertEqual(self.sp.pausen, ["D"])
        # wie ein Einschalten: Startlautstärke und „bereit“ gelten nach dem Aufwachen wieder
        self.assertIsNone(einstellungen.lauf_lesen("gestartet"))
        self.assertFalse(os.path.exists(einstellungen.lauf_pfad("ansage-bereit")))

    def test_sparzustand_fehlschlag_neuer_versuch_moeglich(self):
        self.spar_ok = False
        self.pl.sparzustand("Ein-Taste", None)
        self.assertFalse(self.pl.faehrt_runter)
        self.pl.sparzustand("Ein-Taste", None)
        self.assertEqual(len(self.spar), 2)

    # Befund 03.12.2026: Drücke auf die Ein-Taste beim Einschlafen (während „Tschüss“) gingen verloren
    def test_druck_beim_einschlafen_box_bleibt_wach_und_spielt_weiter(self):
        self.runde()
        self.pl.st.karte_uri = "spotify:playlist:A"
        self.pl.bed.lief_vor_aus = True                                  # Musik lief, als die 2 s erreicht waren
        beginn = time.monotonic()
        self.hw.taste_jetzt = lambda: time.monotonic() - beginn > 0.5   # nach dem Loslassen neu gedrückt
        self.pl.sparzustand("Ein-Taste", "tschuess")
        self.assertEqual(self.spar, [])                                  # nicht eingeschlafen
        self.assertFalse(self.pl.faehrt_runter)
        self.assertEqual(self.ansager.gesagt[-2:], ["tschuess", "start"])
        self.assertTrue(self.pl.bed.taste_gesperrt)                     # derselbe Druck löst nichts weiter aus
        self.assertEqual(self.pl.st.wunsch, ("spielen", "spotify:playlist:A"))
        self.assertFalse(self.hw.schlaeft)                              # Touch/Leser nicht schlafen gelegt
        self.pl.sparzustand("Ein-Taste", None)                          # später geht es normal
        self.hw.taste_jetzt = lambda: False
        self.pl.faehrt_runter = False
        self.pl.sparzustand("Ein-Taste", None)
        self.assertEqual(len(self.spar), 1)

    def test_prellen_beim_loslassen_weckt_nicht(self):
        beginn = time.monotonic()
        self.hw.taste_jetzt = lambda: time.monotonic() - beginn < peppa_player.SPAREN_RUHE_S * 0.8
        self.pl.sparzustand("Ein-Taste", "tschuess")
        self.assertEqual(self.spar, [1])

    def test_ohne_druck_schlaeft_sie_ein(self):
        self.hw.taste_jetzt = lambda: False
        self.pl.sparzustand("Ein-Taste", "tschuess")
        self.assertEqual(self.spar, [1])
        self.assertNotIn("start", self.ansager.gesagt)

    def test_kurzer_stoerimpuls_beim_einschlafen_weckt_nicht(self):
        beginn = time.monotonic()
        self.hw.taste_jetzt = lambda: 0.5 < time.monotonic() - beginn < 0.56   # ca. eine Probe tief
        self.pl.sparzustand("Ein-Taste", None)
        self.assertEqual(self.spar, [1])

    def test_akku_leer_schaltet_ganz_aus_nicht_sparzustand(self):
        self.pl.herunterfahren("Akku leer", "akku_leer")
        self.assertEqual((self.aus, self.spar), ([1], []))

    # Befund 15.11.2026: Box ging nach „ganz aus“ wieder an; nächster Start soll das im Protokoll zeigen
    def test_ganz_aus_wird_gemerkt_und_beim_start_gemeldet(self):
        self.pl.herunterfahren("Ein-Taste", None)
        self.assertEqual(einstellungen.aus_abholen()["grund"], "Ein-Taste")
        einstellungen.aus_merken("Ein-Taste", zeit=time.time() - 300)
        log = []
        self.pl.log = log.append
        sync = os.path.join(self.tmp.name, "synchronized")
        with mock.patch.object(peppa_player, "ZEIT_ABGEGLICHEN", sync), \
                mock.patch.object(peppa_player, "laufzeit", lambda: 60.0):
            self.pl._aus_melden_start()
            self.assertTrue(any(t.startswith("Start nach „ganz aus“ (Ein-Taste") for t in log), log)
            self.assertIsNone(einstellungen.aus_abholen())         # nur einmal
            self.pl._aus_dauer_melden()
            self.assertFalse(any("min ganz aus" in t for t in log))  # Uhr noch nicht abgeglichen
            open(sync, "w").close()
            self.pl._aus_dauer_melden()
            self.pl._aus_dauer_melden()
        dauer = [t for t in log if "min ganz aus" in t]
        self.assertEqual(len(dauer), 1)
        self.assertIn("4 min ganz aus", dauer[0])                  # 300 s vor jetzt aus, seit 60 s an
        self.assertNotIn("Sehr kurz", dauer[0])

    def test_sparzustand_und_gescheitertes_aus_merken_nichts(self):
        self.pl.sparzustand("Ein-Taste", None)
        self.assertIsNone(einstellungen.aus_abholen())
        self.pl.faehrt_runter = False
        self.aus_ok = False
        self.pl.herunterfahren("Ein-Taste", None)
        self.assertIsNone(einstellungen.aus_abholen())

    def test_ausschalten_setzt_nichts_zurueck(self):
        einstellungen.lauf_schreiben("gestartet", {"zeit": 1})
        self.pl.herunterfahren("Eltern", None)
        self.assertIsNotNone(einstellungen.lauf_lesen("gestartet"))

    def test_moment_und_kein_internet(self):
        st = self.pl.st
        st.wartezeit = lambda: self.warte
        st.wunsch_zeit = 1.0
        st.problem_art = "netz"
        for self.warte in (2, 9, 12, 26, 40):
            self.runde()
        self.assertEqual(self.ansager.gesagt, ["moment", "kein_internet"])
        st.wunsch_zeit = 2.0                                              # neue Karte
        for self.warte in (1, 9):
            self.runde()
        self.assertEqual(self.ansager.gesagt, ["moment", "kein_internet", "moment"])
        st.problem_art, st.wunsch_zeit = "anmeldung", 3.0
        for self.warte in (9, 30):
            self.runde()
        self.assertEqual(self.ansager.gesagt[-1], "anmeldung")
        st.problem_art, st.wunsch_zeit = "geraet", 4.0                    # Box startet noch: nur „Moment“
        for self.warte in (9, 30, 60):
            self.runde()
        self.assertEqual(self.ansager.gesagt[-1], "moment")

    def test_moment_wird_beim_langen_warten_wiederholt(self):
        # Befund 03.12.2026: Raspotify brauchte gut 2 min; nach dem einen „Einen Moment …“ war es sonst still
        st = self.pl.st
        st.wartezeit = lambda: self.warte
        st.wunsch_zeit, st.problem_art = 7.0, "geraet"
        for self.warte in range(0, 400, 1):
            self.runde()
        self.assertEqual(self.ansager.gesagt.count("moment"), peppa_player.MOMENT_MAX)
        st.wunsch_zeit = 8.0                                              # neuer Wunsch (z. B. Play): zählt neu
        for self.warte in (1, 9):
            self.runde()
        self.assertEqual(self.ansager.gesagt.count("moment"), peppa_player.MOMENT_MAX + 1)

    def test_kein_moment_wenn_musik_schon_fliesst(self):
        # Befund 09.11.: „Einen Moment …“ kam, obwohl die Musik schon 2–3 s lief (Prüfung bestätigt später)
        st = self.pl.st
        st.wartezeit = lambda: self.warte
        st.wunsch_zeit, st.problem_art = 5.0, None
        self.pl.rueck.verarbeiten({"q": "ausgabe", "art": "fluss", "ziel": "lautsprecher", "bytes": 176400})
        for self.warte in (2, 9, 12):
            self.runde()
        self.assertNotIn("moment", self.ansager.gesagt)

    # Jan 24.12.2026: Schlummer-Timer schaltet ganz aus, stumm (eine Ansage könnte das Kind wecken)
    def _timer_ablaufen(self):
        self.dauer = 1000.0
        self.pl.auto.dauer = lambda: self.dauer
        self.leser.karte = ("AA:BB", "https://open.spotify.com/playlist/37i9dQZF1DX")
        self.runde(2)                                   # Karte liegt, der Wunsch „spielen“ steht
        self.assertTrue(self.pl.auto.spotify.gewollt())
        self.pl.ansager.gesagt.clear()
        einstellungen.lauf_schreiben("timer", {"ende": 0, "ende_dauer": time.monotonic() - 1, "minuten": 15,
                                               "vorher": None})
        self.runde(2)
        self.assertIsNone(einstellungen.lauf_lesen("timer"))
        self.assertFalse(self.pl.auto.spotify.gewollt())

    def test_schlummer_timer_schaltet_ohne_ansage_ganz_aus(self):
        self._timer_ablaufen()
        self.assertEqual(self.aus, [])
        self.dauer += 121
        self.runde(2)
        self.assertEqual(self.aus, [1])                 # ganz aus, nicht Sparzustand
        self.assertEqual(self.spar, [])
        self.assertEqual(self.ansager.gesagt, [])       # kein Wort

    def test_play_nach_dem_schlummer_timer_haelt_die_box_wach(self):
        self._timer_ablaufen()
        self.dauer += 60
        self.pl.weiche.taste_play()
        self.runde(1)
        self.dauer += 600
        self.runde(2)
        self.assertEqual(self.aus, [])

    def test_sparzustand_loescht_den_schlummer_timer(self):
        import automatik
        automatik.timer_starten(30, mock.Mock(), einstellungen)
        self.pl.sparzustand("Test")
        self.assertEqual(self.spar, [1])
        self.assertIsNone(einstellungen.lauf_lesen("timer"))

    def test_bereit_ansage_einmal_und_nicht_in_ruhezeit(self):
        for _ in range(2):
            self.pl._bereit()
            self.runde(3)
        self.assertEqual(self.ansager.gesagt, ["bereit"])
        os.remove(einstellungen.lauf_pfad("ansage-bereit"))
        self.pl.auto.sperrt = lambda: True
        self.pl._bereit()
        self.runde(3)
        self.assertEqual(self.ansager.gesagt, ["bereit"])

    # Befund Jan 24.12.2026: „bereit“ lag beim Hochfahren über der Musik oder kam Sekunden danach
    KARTE = ("AA:BB", "https://open.spotify.com/playlist/37i9dQZF1DX")

    def test_bereit_entfaellt_wenn_karte_schon_liegt(self):
        self.leser.karte = self.KARTE
        self.runde(5)
        self.pl._bereit()
        self.runde(5)
        self.assertNotIn("bereit", self.ansager.gesagt)
        self.leser.karte = None                         # auch nach dem Herausnehmen nicht nachholen
        self.runde(6)
        self.pl._bereit()                               # Player neu gestartet (Update): auch dann nicht
        self.runde(3)
        self.assertNotIn("bereit", self.ansager.gesagt)

    def test_bereit_vor_dem_ersten_kartenlesen(self):
        self.pl._bereit()                               # Spotify war schneller als der Kartenleser
        self.runde(1)
        self.leser.karte = self.KARTE
        self.uhr.t -= 0.5
        self.runde(4)
        self.assertNotIn("bereit", self.ansager.gesagt)

    def test_bereit_entfaellt_wenn_schon_ton_fliesst(self):
        self.pl.rueck.fliesst_irgendwo = lambda: True   # z. B. über die Spotify-App gestartet
        self.pl._bereit()
        self.runde(3)
        self.assertNotIn("bereit", self.ansager.gesagt)

    def test_bereit_auch_ohne_kartenleser(self):
        self.fabrik_fehler = 99
        self.pl._bereit()
        self.runde(3)
        self.assertEqual(self.ansager.gesagt, ["bereit"])

    def test_karte_waehrend_bereit_beendet_die_ansage(self):
        self.pl._bereit()
        self.runde(2)
        self.assertEqual(self.ansager.gesagt, ["bereit"])
        self.leser.karte = self.KARTE
        self.runde(1)
        self.assertEqual(self.ansager.abgebrochen, ["bereit"])
        self.pl.st.karte_auf.assert_called_once()

    # ---- Karte per Kartennummer (karten.json) und Bespielen-Auftrag der Eltern-Seite

    PL = "spotify:playlist:37i9dQZF1DXcBWIGoYBM5M"
    AL = "spotify:album:4aawyAB9vmqN3uQ7FjRGTy"

    # 03.12.2026: Musik stoppte spät nach dem Herausnehmen und startete spät nach dem Einstecken
    def _schnell_lauf(self, sekunden, ereignisse=()):
        """Hauptschleife wie lauf(), mit simulierter Uhr. ereignisse: [(Zeitpunkt ab jetzt, Karte oder None)]."""
        self.pl.schlaf = lambda s: setattr(self.uhr, "t", self.uhr.t + s)
        start, offen = self.uhr.t, sorted(ereignisse, key=lambda e: e[0])
        lesen = self.leser.read_uid

        def read_uid():
            while offen and self.uhr.t - start >= offen[0][0]:
                self.leser.karte = offen.pop(0)[1]
            return lesen()
        self.leser.read_uid = read_uid
        while self.uhr.t - start < sekunden:
            beginn = self.pl.durchlauf()
            self.pl.bis_zum_naechsten_durchlauf(beginn)

    def _weg_zeit(self):
        aufrufe = [c for c in self.pl.st.karte_weg.mock_calls]
        return len(aufrufe)

    def test_lautsprecher_karte_weg_nach_gut_einer_sekunde(self):
        karte = ("AA:BB", "https://open.spotify.com/playlist/37i9dQZF1DX?si=1")
        self.leser.karte = karte
        self._schnell_lauf(2)
        self.pl.st.karte_weg.reset_mock()
        self._schnell_lauf(1.6, [(0.1, None)])                             # nach 0,1 s herausgenommen
        self.assertEqual(self._weg_zeit(), 1)                             # spätestens 1,5 s danach „weg“

    def test_lautsprecher_kurzer_aussetzer_ist_nicht_weg(self):
        karte = ("AA:BB", "https://open.spotify.com/playlist/37i9dQZF1DX?si=1")
        self.leser.karte = karte
        self._schnell_lauf(2)
        self.pl.st.karte_weg.reset_mock()
        self._schnell_lauf(4, [(0.1, None), (0.7, karte)])               # 0,6 s nicht lesbar (Befund 6)
        self.assertEqual(self._weg_zeit(), 0)

    def test_lautsprecher_einstecken_wird_sofort_erkannt(self):
        erkannt = []
        self.pl.st.karte_auf.side_effect = lambda uri: erkannt.append(self.uhr.t)
        start = self.uhr.t
        self._schnell_lauf(1.5, [(0.1, ("AA:BB", "https://open.spotify.com/playlist/37i9dQZF1DX?si=1"))])
        self.pl.st.karte_auf.assert_called_once_with("spotify:playlist:37i9dQZF1DX")
        self.assertLess(erkannt[0] - start, 0.1 + peppa_player.KARTE_TAKT_S + 0.05)

    def test_kopfhoerer_bleibt_es_bei_einmal_je_sekunde_und_drei_sekunden(self):
        self.pl.ausgang.eingesteckt = True
        gelesen = []
        karte = ("AA:BB", "https://open.spotify.com/playlist/37i9dQZF1DX?si=1")
        self.leser.karte = karte
        self._schnell_lauf(2)
        orig = self.leser.read_uid
        self.leser.read_uid = lambda: (gelesen.append(self.uhr.t), orig())[1]
        self.pl.st.karte_weg.reset_mock()
        self._schnell_lauf(2.5, [(0.1, None)])
        self.assertEqual(self._weg_zeit(), 0)                             # nach 2,5 s noch nicht „weg“
        self._schnell_lauf(2)
        self.assertEqual(self._weg_zeit(), 1)
        sekunden = {int(t) for t in gelesen}
        self.assertLessEqual(len(gelesen), len(sekunden) * peppa_player.LESE_VERSUCHE)   # nur im Durchlauf

    def test_karte_ohne_link_spielt_laut_zuordnung_in_der_box(self):
        karten.eintragen("AA:BB:CC:DD", self.PL, auf_karte=False)
        self.leser.karte = ("AA:BB:CC:DD", None)
        self.runde(2)
        self.pl.st.karte_auf.assert_called_once_with(self.PL)
        self.assertEqual(self.ansager.gesagt, [])

    def test_link_auf_der_karte_geht_vor_der_zuordnung(self):
        karten.eintragen("AA:BB:CC:DD", self.AL)
        self.leser.karte = ("AA:BB:CC:DD", "https://open.spotify.com/playlist/37i9dQZF1DXcBWIGoYBM5M")
        self.runde()
        self.pl.st.karte_auf.assert_called_once_with(self.PL)

    def test_unbekannte_karte_ohne_link_sagt_leer(self):
        self.leser.karte = ("11:22:33:44", None)
        self.runde(5)
        self.assertEqual(self.ansager.gesagt, ["karte_leer"])

    def auftrag(self, uri=None, ueberschreiben=False):
        return karten.auftrag_stellen(uri or self.PL, ueberschreiben=ueberschreiben)

    def test_auftrag_beschreibt_leere_karte_ohne_musik(self):
        a = self.auftrag()
        self.leser.karte = ("04:AA:BB:CC", None)
        self.runde(2)
        self.assertEqual(self.leser.schreiben, ["https://open.spotify.com/playlist/37i9dQZF1DXcBWIGoYBM5M"])
        st = karten.auftrag_status()
        self.assertEqual((st["status"], st["uid"], st["auf_karte"]), ("fertig", "04:AA:BB:CC", True))
        self.assertEqual(karten.liste()[0]["uid"], "04:AA:BB:CC")
        self.pl.st.karte_auf.assert_not_called()                          # beim Bespielen spielt nichts
        self.assertEqual(self.ansager.gesagt, [], "keine Ansage 'Karte leer' beim Bespielen")
        self.assertEqual(len(self.leser.schreiben), 1, "nicht ein zweites Mal schreiben")
        self.assertEqual(self.pl.zustand["link"], "https://open.spotify.com/playlist/37i9dQZF1DXcBWIGoYBM5M")
        # Karte abheben und wieder auflegen: jetzt spielt sie
        self.leser.karte = None
        self.runde(5)                                   # „weg“ gilt seit dem Audit erst nach 3 s
        self.leser.karte = ("04:AA:BB:CC", "https://open.spotify.com/playlist/37i9dQZF1DXcBWIGoYBM5M")
        self.runde(2)
        self.pl.st.karte_auf.assert_called_once_with(self.PL)

    def test_auftrag_wartet_bis_eine_karte_liegt(self):
        self.auftrag()
        self.runde(3)
        self.assertEqual(karten.auftrag_status()["status"], "wartet")
        self.assertEqual(self.leser.schreiben, [])
        self.leser.karte = ("04:AA:BB:CC", None)
        self.runde()
        self.assertEqual(karten.auftrag_status()["status"], "fertig")

    def test_belegte_karte_nur_nach_bestaetigung_ueberschreiben(self):
        self.leser.karte = ("04:AA:BB:CC", "https://open.spotify.com/album/4aawyAB9vmqN3uQ7FjRGTy")
        self.auftrag()
        self.runde(2)
        st = karten.auftrag_status()
        self.assertEqual(st["status"], "belegt")
        self.assertEqual(st["vorher_uri"], self.AL)
        self.assertEqual(self.leser.schreiben, [], "ohne Bestätigung nichts überschreiben")
        self.pl.st.karte_auf.assert_not_called()
        self.auftrag(ueberschreiben=True)                                  # Eltern bestätigen
        self.runde()
        self.assertEqual(karten.auftrag_status()["status"], "fertig")
        self.assertEqual(len(self.leser.schreiben), 1)

    def test_schon_richtig_bespielte_karte_wird_nicht_neu_geschrieben(self):
        self.leser.karte = ("04:AA:BB:CC", "https://open.spotify.com/playlist/37i9dQZF1DXcBWIGoYBM5M")
        self.auftrag()
        self.runde()
        st = karten.auftrag_status()
        self.assertEqual((st["status"], st["grund"]), ("fertig", "schon"))
        self.assertEqual(self.leser.schreiben, [])
        self.assertEqual(len(karten.liste()), 1)

    def test_karte_die_sich_nicht_beschreiben_laesst_wird_in_der_box_gemerkt(self):
        self.leser.schreib_antwort = {"ok": False, "grund": "typ", "typ": "classic", "meldung": "Dieser Kartentyp lässt sich hier nicht beschreiben."}
        self.leser.karte = ("19:81:15:20", None)
        self.auftrag()
        self.runde()
        st = karten.auftrag_status()
        self.assertEqual((st["status"], st["auf_karte"], st["typ"]), ("fertig", False, "classic"))
        self.assertIn("nur an dieser Box", st["meldung"])
        self.assertTrue(karten.link_fuer_uid("19:81:15:20"))
        self.leser.karte = None
        self.runde(5)                                   # „weg“ gilt seit dem Audit erst nach 3 s
        self.leser.karte = ("19:81:15:20", None)                           # später: spielt über die Zuordnung
        self.runde(2)
        self.pl.st.karte_auf.assert_called_once_with(self.PL)

    def test_schreibfehler_wird_gemeldet_und_nichts_gemerkt(self):
        self.leser.schreib_antwort = {"ok": False, "grund": "schreibfehler", "typ": "ntag", "meldung": "Karte hat nicht geantwortet."}
        self.leser.karte = ("04:AA:BB:CC", None)
        self.auftrag()
        self.runde()
        st = karten.auftrag_status()
        self.assertEqual((st["status"], st["grund"]), ("fehler", "schreibfehler"))
        self.assertEqual(karten.liste(), [])

    def test_karte_kurz_weg_beim_schreiben_versucht_es_weiter(self):
        self.leser.schreib_antwort = {"ok": False, "grund": "keine_karte", "typ": None, "meldung": "Keine Karte erkannt."}
        self.leser.karte = ("04:AA:BB:CC", None)
        self.auftrag()
        self.runde()
        self.assertEqual(karten.auftrag_status()["status"], "wartet")

    def test_fehler_im_leser_stoppt_den_player_nicht(self):
        self.leser.schreib_fehler = OSError("SPI")
        self.leser.karte = ("04:AA:BB:CC", None)
        self.auftrag()
        self.runde()
        self.assertEqual(karten.auftrag_status()["status"], "fehler")
        self.runde(2)                                                      # Schleife läuft weiter

    def test_laufende_musik_der_karte_wird_beim_bespielen_pausiert(self):
        self.leser.karte = ("04:AA:BB:CC", "https://open.spotify.com/album/4aawyAB9vmqN3uQ7FjRGTy")
        self.runde(2)
        self.pl.st.karte_auf.assert_called_once_with(self.AL)
        self.pl.st.karte_weg.reset_mock()
        self.auftrag(ueberschreiben=True)
        self.runde()
        self.pl.st.karte_weg.assert_called()


class Faeden(unittest.TestCase):
    def test_haengender_faden_beendet_den_player(self):
        pl = peppa_player.Player.__new__(peppa_player.Player)
        pl.jetzt, pl.log = time.monotonic, lambda t: None
        ok = mock.Mock(lebt=lambda: True)
        pl.st = pl.regler = pl.ansager = pl.klicker = pl.rueck = ok
        pl.sp = peppa_player.spotify
        pl.hw = mock.Mock(lebt=lambda: True, lebenszeichen=time.monotonic() - 40)
        pl.drehgeber = mock.Mock(lebenszeichen=time.monotonic())
        pl._dreh_faden = mock.Mock(is_alive=lambda: True)
        with mock.patch.object(peppa_player.os, "_exit") as ende:
            pl._faeden_pruefen()
        ende.assert_called_once_with(1)

    def test_toter_faden_wird_neu_gestartet(self):
        pl = peppa_player.Player.__new__(peppa_player.Player)
        pl.jetzt, pl.log = time.monotonic, lambda t: None
        pl.st = mock.Mock(lebt=lambda: False)
        pl.regler = pl.ansager = pl.klicker = mock.Mock(lebt=lambda: True)
        pl.rueck = mock.Mock(lebt=lambda: False)
        pl.sp = peppa_player.spotify
        pl.hw = mock.Mock(lebt=lambda: True, lebenszeichen=time.monotonic())
        pl.drehgeber = mock.Mock(lebenszeichen=time.monotonic())
        pl._dreh_faden = None
        pl._dreh_starten = mock.Mock()
        pl._faeden_pruefen()
        pl.st.starten.assert_called_once()
        pl._dreh_starten.assert_called_once()
        pl.rueck.starten.assert_called_once()                  # Empfang der Rückmeldung auch

    def test_fernbedienung_wird_neu_gestartet_und_beim_ausschalten_ignoriert(self):
        pl = peppa_player.Player.__new__(peppa_player.Player)
        pl.jetzt, pl.log = time.monotonic, lambda t: None
        pl.st = pl.regler = pl.ansager = pl.klicker = pl.rueck = mock.Mock(lebt=lambda: True)
        pl.sp = peppa_player.spotify
        pl.hw = mock.Mock(lebt=lambda: True, lebenszeichen=time.monotonic())
        pl.drehgeber = mock.Mock(lebenszeichen=time.monotonic())
        pl._dreh_faden = mock.Mock(is_alive=lambda: True)
        pl.fern = mock.Mock(lebt=lambda: False)
        pl._faeden_pruefen()
        pl.fern.starten.assert_called_once()
        pl.bed, pl.faehrt_runter = mock.Mock(), True            # Box geht gerade aus: kein Befehl mehr
        pl._fern("play")
        pl.bed.fern.assert_not_called()
        pl.faehrt_runter = False
        pl._fern("play")
        pl.bed.fern.assert_called_once_with("play")

    def test_lokaler_beleg_erst_tonfluss_dann_rechenzeit(self):
        rueck = mock.Mock()
        cpu = mock.Mock(return_value=True)
        messen = peppa_player.lokaler_beleg(rueck, cpu)
        rueck.lokal.return_value = False                       # Ausgabe aktiv, kein Ton: zählt
        self.assertIs(messen(), False)
        cpu.assert_not_called()
        rueck.lokal.return_value = None                        # alte Einrichtung: Rechenzeit
        self.assertIs(messen(), True)


if __name__ == "__main__":
    unittest.main()
