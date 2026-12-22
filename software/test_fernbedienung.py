"""Tests der Fernbedienung aus der Eltern-App (fernbedienung.py, Bedienung.fern, /api/fernbedienung).
Wunsch Jan 05.12.2026: alles, was an der Box geht, auch in der App.
Aufruf: cd software && python3 -m unittest -v test_fernbedienung
"""
import json
import os
import threading
import time
import unittest

import einstellungen
import fernbedienung
import peppa_web
import test_bedienung as tb
import test_web as tw
from bedienung import SPUL_MS


class Kanal(tb.Basis):
    def test_befehle_kommen_genau_einmal_und_in_reihenfolge(self):
        for b in ("vor", "vor", "play", "zurueck"):
            fernbedienung.senden(b)
        self.assertEqual(fernbedienung.abholen(), [("vor", True), ("vor", True), ("play", True), ("zurueck", True)])
        self.assertEqual(fernbedienung.abholen(), [])

    def test_alte_befehle_verfallen(self):
        fernbedienung.senden("play", jetzt=time.time() - fernbedienung.GUELTIG_S - 1)
        self.assertEqual(fernbedienung.abholen(), [("play", False)])

    def test_titel_befehl(self):
        gut = "titel:" + "a" * 12 + ":" + "b" * 64 + ".mp3#1500"
        fernbedienung.senden(gut)
        self.assertEqual(fernbedienung.abholen(), [(gut, True)])
        self.assertEqual(fernbedienung.titel_lesen(gut), ("a" * 12, "b" * 64 + ".mp3#1500"))
        for schlecht in ("titel:", "titel:../x:y", gut + "\n", gut + "x", None, ["play"]):
            with self.assertRaises(ValueError):
                fernbedienung.senden(schlecht)

    def test_unbekannt_und_kaputt(self):
        with self.assertRaises(ValueError):
            fernbedienung.senden("rm -rf")
        with open(einstellungen.lauf_pfad("befehl-000"), "w") as f:
            f.write("{kaputt")
        with open(einstellungen.lauf_pfad("befehl-001"), "w") as f:
            json.dump({"befehl": "unsinn", "zeit": time.time()}, f)
        self.assertEqual(fernbedienung.abholen(), [])
        self.assertEqual(os.listdir(self.tmp.name), [])                 # nichts bleibt liegen

    def test_halb_geschriebene_dateien_werden_nicht_gelesen(self):
        with open(einstellungen.lauf_pfad("befehl-002") + ".tmp", "w") as f:
            f.write('{"befehl": "pl')
        self.assertEqual(fernbedienung.abholen(), [])
        fernbedienung.aufraeumen()
        self.assertEqual(os.listdir(self.tmp.name), [])

    def test_zwei_abholer_gleichzeitig_fuehren_nichts_doppelt_aus(self):
        for _ in range(40):
            fernbedienung.senden("vor")
        erg, faeden = [], []
        for _ in range(4):
            t = threading.Thread(target=lambda: erg.extend(fernbedienung.abholen()))
            faeden.append(t)
            t.start()
        for t in faeden:
            t.join()
        self.assertEqual(len(erg), 40)

    def test_empfaenger_fuehrt_aus_und_ueberlebt_fehler(self):
        ausgefuehrt, log = [], []

        def tun(b):
            if b == "akku":
                raise RuntimeError("kaputt")
            ausgefuehrt.append(b)
        e = fernbedienung.Empfaenger(tun, log=log.append)
        fernbedienung.senden("akku")
        fernbedienung.senden("play")
        e.schritt()
        self.assertEqual(ausgefuehrt, ["play"])
        self.assertTrue(any("fehlgeschlagen" in z for z in log))


class WieAnDerBox(tb.Basis):
    """Jeder Befehl macht dasselbe wie die Geste an der Box."""

    def test_tasten(self):
        for b in ("play", "vor", "zurueck", "vorspulen", "zurueckspulen", "von_vorn"):
            self.b.fern(b)
        self.assertEqual(self.st.aufrufe, [("play",), ("springen", 1), ("springen", -1), ("spulen", SPUL_MS),
                                           ("spulen", -SPUL_MS), ("von_vorn",)])

    def test_play_in_der_ruhezeit_sagt_nur_die_ruhezeit(self):
        self.auto.gesperrt = True
        self.b.fern("play")
        self.assertEqual(self.st.aufrufe, [])
        self.assertEqual(self.gesagt, ["ruhezeit"])

    def test_titel_in_der_ruhezeit_sagt_nur_die_ruhezeit(self):
        self.auto.gesperrt = True
        self.b.fern("titel:" + "a" * 12 + ":" + "b" * 64 + ".mp3#0")
        self.assertEqual(self.st.aufrufe, [])
        self.assertEqual(self.gesagt, ["ruhezeit"])

    def test_akku_ansagen(self):
        self.b.fern("akku")
        self.assertEqual(len(self.gesagt), 1)

    def test_sparzustand_mit_und_ohne_sparzustand(self):
        self.b.fern("sparzustand")                                     # Basis: ohne Sparzustand -> aus
        self.assertEqual(self.aus, [("Eltern-App", "tschuess")])
        from bedienung import Bedienung
        spar = []
        b = Bedienung(self.st, self.auto, self.regler, einstellungen, self.gesagt.append,
                      akku_info=lambda: self.akku, herunterfahren=lambda g, a: self.aus.append((g, a)),
                      karte=lambda: self.karte_liegt, jetzt=self.uhr, uhr=self.wand, log=lambda t: None,
                      timer=tb.FakeTimer(einstellungen), laut=self.laut, sparzustand=lambda g, a: spar.append((g, a)))
        b.fern("sparzustand")
        self.assertEqual(spar, [("Eltern-App", "tschuess")])

    def test_unbekannt(self):
        with self.assertRaises(ValueError):
            self.b.fern("unsinn")


class Endpunkt(unittest.TestCase):
    # Server-Gerüst aus test_web leihen (nicht erben: sonst liefen alle Tests von dort hier noch einmal)
    setUp, holen, senden, player_status = tw.Seite.setUp, tw.Seite.holen, tw.Seite.senden, tw.Seite.player_status
    def test_befehl_wird_abgelegt(self):
        self.player_status(karte="04:11", wiedergabe="spielt")
        s, erg = self.senden("/api/fernbedienung", {"befehl": "play"})
        self.assertEqual(s, 200)
        self.assertTrue(erg["ok"], erg)
        self.assertEqual(erg["meldung"], "Pause.")
        self.assertEqual(fernbedienung.abholen(), [("play", True)])
        self.assertEqual(self.holen("/api/karte")["wiedergabe"], "spielt")

    def test_ohne_karte_ohne_player_unbekannt_ohne_kopf(self):
        s, erg = self.senden("/api/fernbedienung", {"befehl": "vor"})
        self.assertFalse(erg["ok"])                                    # Player läuft nicht
        self.assertIn("läuft gerade nicht", erg["meldung"])
        self.player_status()
        s, erg = self.senden("/api/fernbedienung", {"befehl": "vor"})
        self.assertIn("keine Karte", erg["meldung"])
        s, erg = self.senden("/api/fernbedienung", {"befehl": "akku"})  # geht auch ohne Karte
        self.assertTrue(erg["ok"])
        s, erg = self.senden("/api/fernbedienung", {"befehl": "reboot"})
        self.assertFalse(erg["ok"])
        s, erg = self.senden("/api/fernbedienung", {"befehl": "play"}, kopf=False)
        self.assertEqual(s, 403)
        self.player_status(faehrt_runter=True)
        s, erg = self.senden("/api/fernbedienung", {"befehl": "sparzustand"})
        self.assertFalse(erg["ok"])
        self.assertEqual(fernbedienung.abholen(), [("akku", True)])

    def senden_mit_kennung(self, kennung, daten):
        import urllib.request
        req = urllib.request.Request(self.url + "/api/fernbedienung", data=json.dumps(daten).encode(), method="POST",
                                     headers={"X-Peppa-Box": "1", "Content-Type": "application/json", "X-Peppa-Anfrage": kennung})
        with urllib.request.urlopen(req, timeout=5) as r:
            return json.load(r)

    def test_wiederholte_anfrage_wird_nur_einmal_ausgefuehrt(self):
        """05.12.2026: Antwort im WLAN verloren, die Seite schickt dieselbe Anfrage noch einmal."""
        self.player_status(karte="04:11", wiedergabe="spielt")
        a = self.senden_mit_kennung("abc123", {"befehl": "play"})
        b = self.senden_mit_kennung("abc123", {"befehl": "play"})
        self.assertEqual(a, b)
        self.senden_mit_kennung("andere", {"befehl": "play"})
        self.assertEqual(fernbedienung.abholen(), [("play", True), ("play", True)])   # zweimal, nicht dreimal

    def test_kennung_wird_nach_ablauf_vergessen(self):
        e, erst = peppa_web.anfrage_merken("x1", jetzt=1000)
        self.assertTrue(erst)
        self.assertFalse(peppa_web.anfrage_merken("x1", jetzt=1100)[1])
        self.assertTrue(peppa_web.anfrage_merken("x1", jetzt=1000 + peppa_web.ANFRAGE_MERKEN_S + 200)[1])
        self.assertEqual(peppa_web.anfrage_merken(None), (None, True))
        self.assertEqual(peppa_web.anfrage_merken("z" * 65), (None, True))


if __name__ == "__main__":
    unittest.main()
