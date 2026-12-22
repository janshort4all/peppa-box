"""Eigene Dateien abspielen (lokal.py) und die Weiche zwischen Spotify und Dateien (weiche.py).
Echtes ffmpeg; statt der Tonausgabe eine Senke, die den Ton zählt (schneller als Echtzeit).
Aufruf: cd software && python3 -m unittest -v test_lokal
"""
import os
import shutil
import sys
import tempfile
import time
import unittest
from unittest import mock

import aufbereiter
import karten
import lokal
import medien
import weiche
from test_medien import erzeugen, hochladen

FF = shutil.which("ffmpeg")
SENKE = """import os, signal, sys, time
signal.signal(signal.SIGINT, lambda *a: sys.exit(0))
rate = float(os.environ.get("TEMPO") or 0)
with open(os.environ["SENKE"], "ab") as f:
    while True:
        b = os.read(0, 8192)
        if not b:
            break
        f.write(b); f.flush()
        if rate:
            time.sleep(len(b) / rate)
"""


class FakeFortschritt:
    def __init__(self):
        self.d = {}

    def merken(self, karte, titel, pos, sofort=False):
        self.d[karte] = (titel, pos)

    def stelle(self, karte):
        s = self.d.get(karte)
        return {"titel": s[0], "position_ms": max(0, s[1] - 3000)} if s else None

    def vergessen(self, karte):
        self.d.pop(karte, None)


def warten(bed, zeit=10.0):
    ende = time.monotonic() + zeit
    while time.monotonic() < ende:
        if bed():
            return True
        time.sleep(0.02)
    return False


@unittest.skipUnless(FF, "ffmpeg fehlt")
class Spieler(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fx = tempfile.mkdtemp()
        cls.a = erzeugen(os.path.join(cls.fx, "01 a.mp3"), "-f", "lavfi", "-i", "sine=f=440:d=6", "-c:a", "libmp3lame",
                         "-metadata", "track=1")
        cls.b = erzeugen(os.path.join(cls.fx, "02 b.mp3"), "-f", "lavfi", "-i", "sine=f=330:d=4", "-c:a", "libmp3lame",
                         "-metadata", "track=2")
        cls.senke = os.path.join(cls.fx, "senke.py")
        with open(cls.senke, "w") as f:
            f.write(SENKE)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.fx, ignore_errors=True)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        p = mock.patch.dict(os.environ, {"HOME": self.tmp.name})
        p.start()
        self.addCleanup(p.stop)
        karten._cache["mtime"] = None
        k = hochladen(self.a)["inhalt"]
        hochladen(self.b, kennung=k)
        auf = aufbereiter.Aufbereiter(log=lambda t: None)
        while auf.schritt():
            pass
        self.k = k
        self.uri = medien.uri(k)
        self.ton = os.path.join(self.tmp.name, "ton.raw")
        self.tempo = "0"
        self.logs = []
        self.gesagt = []
        self.fs = FakeFortschritt()
        self.frei = True
        self.gewuergt = []
        self.sp = lokal.LokalSpieler(log=self.logs.append, sagen=self.gesagt.append, fortschritt=self.fs,
                                     ausgabe=lambda: [sys.executable, self.senke],
                                     umgebung=lambda: dict(os.environ, SENKE=self.ton, TEMPO=self.tempo),
                                     spotify_frei=lambda: self.frei, spotify_abwuergen=lambda: self.gewuergt.append(1))
        self.addCleanup(self.sp.stopp)

    def bytes(self):
        try:
            return os.path.getsize(self.ton)
        except OSError:
            return 0

    def test_spielt_alles_bis_zum_ende(self):
        i = medien.laden(self.k)
        self.assertTrue(self.sp.karte_auf(self.uri, self.k))
        self.assertTrue(warten(lambda: self.sp.wunsch is None))
        gesamt = sum(t["dauer_ms"] for t in medien.titelliste(i)) / 1000 * lokal.BYTES_JE_S
        self.assertAlmostEqual(self.bytes() / gesamt, 1.0, delta=0.05)
        self.assertIn("Eigene Dateien: zu Ende gehört.", self.logs)
        self.assertNotIn("lokal:" + self.k, self.fs.d)                         # nächstes Mal von vorn
        self.assertEqual(self.sp.taste_play(), "weiter")                       # Play: wieder von vorn

    def test_pause_und_weiter_an_der_stelle(self):
        self.tempo = str(lokal.BYTES_JE_S * 4)                                 # vierfache Geschwindigkeit
        self.sp.karte_auf(self.uri, self.k)
        self.assertTrue(warten(lambda: self.sp.pos_ms > 3000))
        self.assertEqual(self.sp.taste_play(), "pause")
        warten(lambda: not self.sp._faden.is_alive(), 3)
        stelle = self.sp.pos_ms
        self.assertAlmostEqual(self.bytes() / lokal.BYTES_JE_S * 1000, stelle, delta=400)
        self.assertEqual(self.fs.d["lokal:" + self.k][1], stelle)              # Stelle sofort gemerkt
        vorher = self.bytes()
        self.assertEqual(self.sp.taste_play(), "weiter")
        self.assertTrue(warten(lambda: self.sp.pos_ms > stelle + 500))
        self.assertEqual(self.sp.index, 0)
        self.sp.pausieren()
        # weiter ohne Lücke an derselben Stelle: kaum mehr Bytes als die Zeit seit der Stelle
        self.assertLess(abs((self.bytes() - vorher) / lokal.BYTES_JE_S * 1000 - (self.sp.pos_ms - stelle)), 400)

    def test_karte_weg_und_wieder_drei_sekunden_zurueck(self):
        self.tempo = str(lokal.BYTES_JE_S * 4)
        self.sp.karte_auf(self.uri, self.k)
        self.assertTrue(warten(lambda: self.sp.pos_ms > 4000))
        self.sp.karte_weg()
        stelle = self.fs.d["lokal:" + self.k][1]
        self.sp.karte_auf(self.uri, self.k)                                    # gleiche Karte: weiter
        self.assertTrue(warten(lambda: self.sp.ton_zeit is not None and self.sp.ton_zeit >= self.sp.wunsch_zeit))
        self.assertLessEqual(self.sp.pos_ms, stelle)
        self.assertGreater(self.sp.pos_ms, stelle - 3500)

    def test_vor_zurueck_wie_spotify(self):
        self.tempo = str(lokal.BYTES_JE_S * 2)
        self.sp.karte_auf(self.uri, self.k)
        self.assertTrue(warten(lambda: self.sp.pos_ms > 500))
        self.assertTrue(self.sp.taste_springen(+1))
        self.assertTrue(warten(lambda: self.sp.index == 1 and self.sp.pos_ms > 200))
        self.assertTrue(self.sp.taste_springen(-1))                            # erste 3 s: voriger Titel
        self.assertTrue(warten(lambda: self.sp.index == 0))
        self.assertTrue(warten(lambda: self.sp.pos_ms > 3500))
        self.sp.taste_springen(-1)                                             # später: Titel von vorn
        self.assertTrue(warten(lambda: self.sp.pos_ms < 1000))
        self.assertEqual(self.sp.index, 0)
        self.sp.taste_springen(+1)
        self.sp.taste_springen(+1)                                             # hinter dem letzten: zu Ende
        self.assertTrue(warten(lambda: self.sp.wunsch is None))

    def test_spulen(self):
        self.tempo = str(lokal.BYTES_JE_S * 2)
        self.sp.karte_auf(self.uri, self.k)
        self.assertTrue(warten(lambda: self.sp.pos_ms > 200))
        self.sp.taste_spulen(-15000)
        self.assertTrue(warten(lambda: self.sp.pos_ms < 1000))
        self.sp.taste_spulen(15000)                                            # über das Titelende: nächster Titel
        self.assertTrue(warten(lambda: self.sp.index == 1))

    def test_von_vorn(self):
        self.fs.d["lokal:" + self.k] = ("lokal:" + medien.titelliste(medien.laden(self.k))[1]["kennung"], 3500)
        self.tempo = str(lokal.BYTES_JE_S * 2)
        self.sp.karte_auf(self.uri, self.k)
        self.assertEqual(self.sp.index, 1)                                     # an der gemerkten Stelle
        self.assertTrue(self.sp.von_vorn())
        self.assertTrue(warten(lambda: self.sp.index == 0 and self.sp.pos_ms > 100))

    def test_titel_waehlen(self):
        self.tempo = str(lokal.BYTES_JE_S * 2)
        a, b = [t["kennung"] for t in medien.titelliste(medien.laden(self.k))]
        self.assertFalse(self.sp.titel_waehlen(self.k, b))                     # keine Karte
        self.sp.karte_auf(self.uri, self.k)
        self.assertTrue(warten(lambda: self.sp.pos_ms > 500))
        self.assertTrue(self.sp.titel_waehlen(self.k, b))
        self.assertTrue(warten(lambda: self.sp.index == 1 and self.sp.pos_ms > 200))
        l = self.sp.status["lokal"]
        self.assertEqual((l["nr"], l["anzahl"], l["stueck_kennung"], l["dauer_s"]), (2, 2, b, 4))
        self.sp.taste_play()                                                   # Pause: Auswahl startet die Musik
        self.assertTrue(self.sp.titel_waehlen(self.k, a))
        self.assertTrue(warten(lambda: self.sp.spielt() and self.sp.index == 0 and self.sp.pos_ms > 200))
        self.assertFalse(self.sp.titel_waehlen(self.k, "0" * 64 + ".mp3#0"))
        self.assertFalse(self.sp.titel_waehlen("0" * 12, a))
        self.assertTrue(self.sp.spielt())                                      # falsche Wahl stört die Musik nicht
        i = medien.laden(self.k)                                               # Reihenfolge bei liegender Karte geändert
        i["dateien"].reverse()
        medien.speichern(i)
        erster = medien.titelliste(medien.laden(self.k))[0]["kennung"]
        self.assertTrue(self.sp.titel_waehlen(self.k, erster))
        self.assertEqual((self.sp.index, self.sp.status["lokal"]["stueck_kennung"]), (0, erster))

    def test_kaputte_datei_wird_uebersprungen(self):
        tl = medien.titelliste(medien.laden(self.k))
        with open(medien.dateipfad(tl[0]["datei"]), "wb") as f:
            f.write(b"\x00" * 1000)
        self.sp.karte_auf(self.uri, self.k)
        self.assertTrue(warten(lambda: self.sp.wunsch is None))
        self.assertTrue(any("übersprungen" in z for z in self.logs), self.logs)
        self.assertAlmostEqual(self.bytes() / lokal.BYTES_JE_S, 4.0, delta=0.3)

    def test_alles_kaputt_ansage(self):
        for t in medien.titelliste(medien.laden(self.k)):
            with open(medien.dateipfad(t["datei"]), "wb") as f:
                f.write(b"\x00" * 1000)
        self.sp.karte_auf(self.uri, self.k)
        self.assertTrue(warten(lambda: self.gesagt == ["karte_leer"]))
        self.assertIsNone(self.sp.wunsch)

    def test_wartet_auf_spotify_dann_abwuergen(self):
        self.frei = False
        with mock.patch.object(lokal, "SPOTIFY_GEDULD_S", 0.3), mock.patch.object(lokal, "SPOTIFY_ZWANG_S", 5):
            self.sp.karte_auf(self.uri, self.k)
            self.assertTrue(warten(lambda: self.gewuergt == [1], 3))
            self.assertEqual(self.bytes(), 0)                                  # noch kein Ton: Klinke wäre doppelt belegt
            self.frei = True
            self.assertTrue(warten(lambda: self.bytes() > 0, 5))

    def test_waechter_startet_neu_und_gibt_auf(self):
        uhr = [1000.0]
        self.sp.jetzt = lambda: uhr[0]
        self.sp.ausgabe = lambda: [sys.executable, "-c", "import time; time.sleep(30)"]   # nimmt nichts an
        self.sp.karte_auf(self.uri, self.k)
        for _ in range(3):
            uhr[0] += lokal.STILL_S + lokal.SPOTIFY_GEDULD_S + lokal.SPOTIFY_ZWANG_S + 1
            self.sp.tick()
        self.assertIsNone(self.sp.wunsch)
        self.assertIn("nicht abspielen", self.sp.status["lokal"]["problem"])

    def test_ffmpeg_befehl(self):
        b = lokal.ffmpeg_befehl("/x.mp3", 2500, 1000, 3.0, "ffmpeg")
        self.assertIn("-ss", b)
        self.assertIn("2.500", b)
        self.assertIn("volume=3.0dB,alimiter=limit=0.891:level=0", b)      # anheben nur mit Begrenzer
        self.assertIn("volume=-4.0dB", lokal.ffmpeg_befehl("/x.mp3", 0, None, -4.0, "ffmpeg"))
        self.assertNotIn("-af", lokal.ffmpeg_befehl("/x.mp3", 0, None, 0, "ffmpeg"))


class FakeSt:
    def __init__(self):
        self.aufrufe = []
        self.karte_uri, self.wunsch_zeit, self.problem_art, self.dev = None, None, "netz", "D"

    def __getattr__(self, n):
        if n.startswith("_"):
            raise AttributeError(n)
        return lambda *a: self.aufrufe.append((n,) + a) or "st"

    @property
    def status(self):
        return {"spotify_bereit": True, "problem": None, "problem_art": None, "wiedergabe": "spielt"}


class FakeLokal:
    def __init__(self, geht=True):
        self.aufrufe, self.geht, self.karte_uri, self.wunsch_zeit, self._spielt = [], geht, None, None, True

    def karte_auf(self, uri, k):
        self.aufrufe.append(("karte_auf", uri, k))
        return self.geht

    def spielt(self):
        return self._spielt

    def __getattr__(self, n):
        if n.startswith("_"):
            raise AttributeError(n)
        return lambda *a: self.aufrufe.append((n,) + a) or "lokal"

    @property
    def status(self):
        return {"wiedergabe": "spielt", "lokal": {"titel": "x", "problem": None}}


class FakeRueck:
    def __init__(self):
        self.f, self.spielt, self.aktiv = False, None, False

    def fliesst(self):
        return self.f

    def spotify_ausgabe_aktiv(self):
        return self.aktiv


class WeicheTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        p = mock.patch.dict(os.environ, {"HOME": self.tmp.name})
        p.start()
        self.addCleanup(p.stop)
        self.st, self.lo, self.r, self.gesagt, self.t = FakeSt(), FakeLokal(), FakeRueck(), [], [0.0]
        self.w = weiche.Weiche(self.st, self.lo, rueck=self.r, log=lambda t: None, sagen=self.gesagt.append,
                               jetzt=lambda: self.t[0])

    def inhalt(self, spotify=None, zustand="ok"):
        i = medien.neu(spotify=spotify)
        i["dateien"] = [{"schluessel": "a" * 24, "name": "x.mp3", "art": "audio", "zustand": zustand,
                         "datei": "b" * 64 + ".mp3", "dauer_ms": 1000}]
        medien.speichern(i)
        return i["id"]

    def test_spotify_ohne_dateien(self):
        self.w.karte_auf("spotify:album:12345678")
        self.assertEqual(self.w.aktiv, "spotify")
        self.assertIn(("karte_auf", "spotify:album:12345678"), self.st.aufrufe)
        self.assertEqual(self.lo.aufrufe, [])
        self.assertEqual(self.w.taste_play(), "st")
        self.assertEqual(self.w.problem_art, "netz")

    def test_spotify_mit_dateien_spielt_dateien(self):
        k = self.inhalt(spotify="spotify:album:12345678")
        self.w.karte_auf("spotify:album:12345678")
        self.assertEqual(self.w.aktiv, "lokal")
        self.assertIn(("karte_weg",), self.st.aufrufe)                        # Spotify wird pausiert
        self.assertIn(("karte_auf", "spotify:album:12345678", k), self.lo.aufrufe)
        self.assertNotIn(("karte_auf", "spotify:album:12345678"), self.st.aufrufe)
        self.assertEqual(self.w.taste_play(), "lokal")
        self.assertIsNone(self.w.problem_art)                                 # keine „kein Internet“-Ansage
        self.assertEqual(self.w.status["quelle"], "lokal")

    def test_dateien_in_arbeit_spotify_spielt(self):
        self.inhalt(spotify="spotify:album:12345678", zustand="pruefen")
        self.w.karte_auf("spotify:album:12345678")
        self.assertEqual(self.w.aktiv, "spotify")

    def test_box_karte_noch_nicht_fertig(self):
        k = self.inhalt(zustand="laedt")
        self.w.karte_auf(medien.uri(k))
        self.assertEqual(self.gesagt, ["nicht_fertig"])
        self.assertIsNone(self.w.aktiv)

    def test_box_karte_ohne_inhalt(self):
        self.w.karte_auf(medien.uri("0123456789ab"))
        self.assertEqual(self.gesagt, ["karte_leer"])

    def test_wechsel_lokal_zu_spotify(self):
        k = self.inhalt()
        self.w.karte_auf(medien.uri(k))
        self.w.karte_auf("spotify:album:12345678")
        self.assertEqual(self.w.aktiv, "spotify")
        self.assertIn(("karte_weg",), self.lo.aufrufe)                        # Dateien zuerst beenden

    def test_spotify_app_gestartet_pausiert_dateien(self):
        k = self.inhalt()
        self.w.karte_auf(medien.uri(k))
        self.r.f, self.r.spielt = True, True
        self.w.tick()
        self.t[0] += weiche.FREMD_S + 0.1
        self.w.tick()
        self.assertIn(("extern_pausiert",), self.lo.aufrufe)

    def test_spotify_frei_und_abwuergen(self):
        self.r.aktiv = True
        self.assertFalse(self.w.spotify_frei())
        self.w.spotify_abwuergen()
        self.assertEqual([a[0] for a in self.st.aufrufe], ["extern_pausiert", "reparatur_anfordern"])

    def test_unbekannte_attribute_von_der_steuerung(self):
        self.assertEqual(self.w.dev, "D")


if __name__ == "__main__":
    unittest.main()


import test_player


class MitPlayer(unittest.TestCase):
    """Der ganze Player mit einer Box-Karte (Link http://peppabox.local/k/…) und einer Spotify-Karte mit Dateien.
    Aufbau wie im Probelauf von test_player (nachgebauter Leser, Spotify, Ansager, Hardware)."""
    runde = test_player.Probelauf.runde

    def setUp(self):
        test_player.Probelauf.setUp(self)
        self.lo = FakeLokal()
        self.pl.lokal = self.pl.weiche.lokal = self.lo
        self.k = None

    def inhalt(self, spotify=None):
        i = medien.neu(spotify=spotify)
        i["dateien"] = [{"schluessel": "a" * 24, "name": "x.mp3", "art": "audio", "zustand": "ok",
                         "datei": "b" * 64 + ".mp3", "dauer_ms": 1000}]
        medien.speichern(i)
        return i["id"]

    def test_box_karte_spielt_dateien(self):
        k = self.inhalt()
        self.leser.karte = ("04:A1:B2:C3", "http://peppabox.local/k/" + k)
        self.runde()
        self.assertIn(("karte_auf", medien.uri(k), k), self.lo.aufrufe)
        self.pl.st.karte_auf.assert_not_called()
        self.assertEqual(self.pl.weiche.aktiv, "lokal")
        self.assertEqual(self.pl.zustand["quelle"], "lokal")
        self.pl.bed.fern("play")                                             # App-Taste wirkt auf die Dateien
        self.assertIn(("taste_play",), self.lo.aufrufe)
        s = "b" * 64 + ".mp3#0"
        self.pl.bed.fern(f"titel:{k}:{s}")                                   # Titelliste der App
        self.assertIn(("titel_waehlen", k, s), self.lo.aufrufe)
        self.leser.karte = None
        self.runde(5)
        self.assertIn(("karte_weg",), self.lo.aufrufe)

    def test_spotify_karte_mit_dateien(self):
        pl = "spotify:playlist:37i9dQZF1DXcBWIGoYBM5M"
        k = self.inhalt(spotify=pl)
        self.leser.karte = ("04:A1:B2:C4", "https://open.spotify.com/playlist/37i9dQZF1DXcBWIGoYBM5M")
        self.runde()
        self.assertIn(("karte_auf", pl, k), self.lo.aufrufe)
        self.pl.st.karte_auf.assert_not_called()

    def test_automatik_pausiert_dateien(self):
        k = self.inhalt()
        self.leser.karte = ("04:A1:B2:C3", "http://peppabox.local/k/" + k)
        self.runde()
        hulle = self.pl.auto.spotify
        self.assertTrue(hulle.spielt(None))
        self.assertEqual(hulle.pause(None), (204, None))
        self.assertIn(("extern_pausiert",), self.lo.aufrufe)

    def test_box_karte_bespielen(self):
        k = self.inhalt()
        self.leser.karte = ("04:A1:B2:C9", None)
        karten.auftrag_stellen(medien.uri(k))
        self.runde()
        self.assertEqual(self.leser.schreiben, ["http://peppabox.local/k/" + k])
        self.assertEqual(karten.laden()["04:A1:B2:C9"]["uri"], medien.uri(k))

