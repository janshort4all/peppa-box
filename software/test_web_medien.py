"""Eltern-Seite: eigene Dateien über echte HTTP-Anfragen hochladen, ändern, löschen; Kennzeichnung der Karten.
Aufruf: cd software && python3 -m unittest -v test_web_medien
"""
import hashlib
import json
import os
import shutil
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from unittest import mock

import karten
import medien
import peppa_web
import test_web
from test_medien import erzeugen

FF = shutil.which("ffmpeg")


@unittest.skipUnless(FF, "ffmpeg fehlt")
class Hochladen(unittest.TestCase):
    holen, senden, player_status = test_web.Seite.holen, test_web.Seite.senden, test_web.Seite.player_status

    @classmethod
    def setUpClass(cls):
        cls.fx = tempfile.mkdtemp()
        cls.mp3 = erzeugen(os.path.join(cls.fx, "01 Lied.mp3"), "-f", "lavfi", "-i", "sine=f=440:d=3",
                           "-c:a", "libmp3lame", "-metadata", "album=Hörspiel")
        cls.mp3b = erzeugen(os.path.join(cls.fx, "02 Lied.mp3"), "-f", "lavfi", "-i", "sine=f=330:d=2", "-c:a", "libmp3lame")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.fx, ignore_errors=True)

    def setUp(self):
        test_web.Seite.setUp(self)
        self.auf = peppa_web.AUFBEREITER
        for p in (mock.patch.object(self.auf, "anstossen", lambda: None),      # im Test von Hand: schritt()
                  mock.patch.object(peppa_web.aufbereiter, "HOCHLADEN_RUHE_S", 0),
                  mock.patch.object(peppa_web, "HOCHLADEN_RATE", 10 ** 9)):
            p.start()
            self.addCleanup(p.stop)

    def alles(self):
        while self.auf.schritt():
            pass

    def stueck(self, schluessel, nr, daten, pruef=None, kopf=True):
        req = urllib.request.Request(self.url + "/api/medien/stueck", data=daten, method="POST", headers=dict(
            {"X-Peppa-Box": "1"} if kopf else {}, **{"X-Peppa-Datei": schluessel, "X-Peppa-Stueck": str(nr),
                                                    "X-Peppa-Pruefsumme": pruef or hashlib.sha256(daten).hexdigest(),
                                                    "Content-Type": "application/octet-stream"}))
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as e:
            return e.code, json.load(e)

    def laden(self, pfad, inhalt=None, spotify=None, titel=None):
        with open(pfad, "rb") as f:
            daten = f.read()
        st, erg = self.senden("/api/medien/neu", {"dateien": [{"name": os.path.basename(pfad), "groesse": len(daten),
                                                                "zeit": 1}], "inhalt": inhalt, "spotify": spotify,
                                                   "titel": titel})
        self.assertTrue(erg["ok"], erg)
        d = erg["dateien"][0]
        for nr in range(d["stuecke"]):
            st, r = self.stueck(d["schluessel"], nr, daten[nr * medien.STUECK:(nr + 1) * medien.STUECK])
            self.assertTrue(r["ok"], r)
        return erg["inhalt"]

    def test_hochladen_bis_bereit_und_ansicht(self):
        k = self.laden(self.mp3)
        self.laden(self.mp3b, inhalt=k)
        a = self.holen(f"/api/medien/inhalt?k={k}")
        self.assertEqual(a["zustand"], "in_arbeit")
        self.alles()
        a = self.holen(f"/api/medien/inhalt?k={k}")
        self.assertEqual(a["zustand"], "bereit")
        self.assertEqual(a["titel"], "Hörspiel")
        self.assertEqual(a["titel_anzahl"], 2)
        self.assertEqual(a["link"], "http://peppabox.local/k/" + k)
        liste = self.holen("/api/medien")
        self.assertEqual([i["id"] for i in liste["inhalte"]], [k])
        self.assertGreater(liste["speicher"]["frei"], 0)

    def test_hochladen_ist_gebremst(self):
        daten = os.urandom(600_000)
        with mock.patch.object(peppa_web, "HOCHLADEN_RATE", 1_000_000):
            st, erg = self.senden("/api/medien/neu", {"dateien": [{"name": "x.mp3", "groesse": len(daten), "zeit": 1}]})
            beginn = time.monotonic()
            st, r = self.stueck(erg["dateien"][0]["schluessel"], 0, daten)
            self.assertTrue(r["ok"])
            self.assertGreaterEqual(time.monotonic() - beginn, 0.55)             # 600 kB bei 1 MB/s
        with mock.patch.object(peppa_web.aufbereiter, "HOCHLADEN_RUHE_S", 15):
            self.assertTrue(self.auf.beschaeftigt())                              # Aufbereiter wartet

    def test_stueck_ohne_kopf_und_zu_gross(self):
        st, r = self.stueck("0" * 24, 0, b"abc", kopf=False)
        self.assertEqual(st, 403)
        st, r = self.stueck("0" * 24, 0, b"abc")
        self.assertFalse(r["ok"])
        self.assertTrue(r["neu_anmelden"])
        st, r = self.stueck("../x", 0, b"abc")
        self.assertFalse(r["ok"])

    def test_falsche_pruefsumme(self):
        with open(self.mp3, "rb") as f:
            daten = f.read()
        st, erg = self.senden("/api/medien/neu", {"dateien": [{"name": "a.mp3", "groesse": len(daten), "zeit": 1}]})
        st, r = self.stueck(erg["dateien"][0]["schluessel"], 0, daten, pruef="0" * 64)
        self.assertFalse(r["ok"])
        self.assertTrue(r["wiederholen"])

    def test_box_karte_bespielen_und_kennzeichnung(self):
        k = self.laden(self.mp3)
        self.alles()
        u = medien.uri(k)
        self.player_status()
        st, erg = self.senden("/api/karten/bespielen", {"uri": u})
        self.assertTrue(erg["ok"], erg)
        self.assertEqual(karten.auftrag_offen()["link"], "http://peppabox.local/k/" + k)
        karten.eintragen("04:AA:BB:CC", u, auf_karte=True)
        karten.eintragen("04:AA:BB:DD", "spotify:album:12345678", auf_karte=True)
        liste = {c["uid"]: c for c in self.holen("/api/karten")["karten"]}
        self.assertEqual((liste["04:AA:BB:CC"]["quelle"], liste["04:AA:BB:CC"]["offline"]), ("box", True))
        self.assertEqual(liste["04:AA:BB:CC"]["typ"], "lokal")
        self.assertEqual((liste["04:AA:BB:DD"]["quelle"], liste["04:AA:BB:DD"]["offline"]), ("spotify", False))
        # Karte im Fach mit Box-Link
        self.player_status(karte="04:AA:BB:CC", link="http://peppabox.local/k/" + k)
        kd = self.holen("/api/karte")["kartendaten"]
        self.assertEqual(kd["uri"], u)
        self.assertTrue(kd["offline"])

    def test_welcher_titel_laeuft_und_auswahl(self):
        import fernbedienung
        k = self.laden(self.mp3)
        self.laden(self.mp3b, inhalt=k)
        self.alles()
        tl = self.holen("/api/medien/titel?k=" + k)["liste"]
        self.assertEqual([t["kennung"] for t in tl], [t["kennung"] for t in medien.titelliste(medien.laden(k))])
        self.assertFalse(self.holen("/api/medien/titel?k=../x")["ok"])
        lok = {"kennung": k, "nr": 2, "anzahl": 2, "stueck": "02 Lied"}
        wahl = {"befehl": f"titel:{k}:{tl[0]['kennung']}"}
        link = "http://peppabox.local/k/" + k
        fernbedienung.aufraeumen()
        self.player_status(karte="04:AA:BB:CC", link=link, quelle="lokal", lokal=lok)
        self.assertEqual(self.holen("/api/karte")["lokal"], lok)
        self.assertTrue(self.senden("/api/fernbedienung", wahl)[1]["ok"])
        self.assertEqual(fernbedienung.abholen(), [(wahl["befehl"], True)])
        self.assertFalse(self.senden("/api/fernbedienung", {"befehl": "titel:quatsch"})[1]["ok"])
        self.assertFalse(self.senden("/api/fernbedienung", {"befehl": ["play"]})[1]["ok"])
        for z in ({"karte": "04:AA:BB:DD", "quelle": "spotify"}, {"karte": None, "quelle": "lokal"},      # alter Stand bleibt im Zustand
                  {"karte": "04:AA:BB:DD", "quelle": "lokal", "kennung": "0" * 12}):
            self.player_status(karte=z["karte"], quelle=z["quelle"], lokal=dict(lok, kennung=z.get("kennung", k)))
            if "kennung" not in z:
                self.assertIsNone(self.holen("/api/karte")["lokal"])
            self.assertFalse(self.senden("/api/fernbedienung", wahl)[1]["ok"])
        self.assertEqual(fernbedienung.abholen(), [])

    def test_spotify_karte_bekommt_dateien(self):
        karten.eintragen("04:AA:BB:DD", "spotify:album:12345678", auf_karte=True)
        k = self.laden(self.mp3, spotify="https://open.spotify.com/album/12345678?si=x")
        self.alles()
        time.sleep(0.3)                                         # Spotify-Titel im Hintergrund (hier ohne Netz)
        liste = {c["uid"]: c for c in self.holen("/api/karten")["karten"]}
        self.assertEqual(liste["04:AA:BB:DD"]["quelle"], "beides")
        self.assertTrue(liste["04:AA:BB:DD"]["offline"])
        self.assertEqual(liste["04:AA:BB:DD"]["box"]["id"], k)

    def test_aendern_titel_reihenfolge_entfernen(self):
        k = self.laden(self.mp3)
        self.laden(self.mp3b, inhalt=k)
        self.alles()
        a = self.holen(f"/api/medien/inhalt?k={k}")
        schl = [d["schluessel"] for d in a["liste"]]
        st, erg = self.senden("/api/medien/aendern", {"inhalt": k, "titel": "Gute Nacht", "reihenfolge": schl[::-1]})
        self.assertTrue(erg["ok"], erg)
        self.assertEqual(erg["titel"], "Gute Nacht")
        self.assertEqual([d["schluessel"] for d in erg["liste"]], schl[::-1])
        self.assertEqual(karten.meta_lesen(medien.uri(k))["titel"], "Gute Nacht")      # steht auch auf dem Etikett
        st, erg = self.senden("/api/medien/aendern", {"inhalt": k, "titel": ""})       # zurück auf automatisch
        self.assertEqual(erg["titel"], "Hörspiel")
        st, erg = self.senden("/api/medien/aendern", {"inhalt": k, "entfernen": schl[0]})
        self.assertEqual(erg["titel_anzahl"], 1)
        st, erg = self.senden("/api/medien/aendern", {"inhalt": k, "cover_wahl": "quatsch"})
        self.assertFalse(erg["ok"])

    def test_loeschen_mit_karte(self):
        k = self.laden(self.mp3)
        self.alles()
        karten.eintragen("04:AA:BB:CC", medien.uri(k), auf_karte=True)
        st, erg = self.senden("/api/medien/loeschen", {"inhalt": k})
        self.assertIn("spielen jetzt nichts mehr", erg["meldung"])
        self.assertEqual(os.listdir(medien.dateien_ordner()), [])

    def test_karte_entfernen_mit_dateien(self):
        k = self.laden(self.mp3)
        self.alles()
        karten.eintragen("04:AA:BB:CC", medien.uri(k), auf_karte=True)
        st, erg = self.senden("/api/karten/entfernen", {"uid": "04:AA:BB:CC", "dateien": True})
        self.assertIn("gelöscht", erg["meldung"])
        self.assertIsNone(medien.laden(k))

    def test_zu_wenig_platz(self):
        with mock.patch.object(medien, "frei_bytes", return_value=10):
            st, erg = self.senden("/api/medien/neu", {"dateien": [{"name": "a.mp3", "groesse": 5000, "zeit": 1}]})
        self.assertFalse(erg["ok"])
        self.assertIn("zu wenig Platz", erg["meldung"])

    def test_box_link_leitet_in_die_app(self):
        req = urllib.request.Request(self.url + "/k/0123456789ab")
        opener = urllib.request.build_opener(type("K", (urllib.request.HTTPRedirectHandler,),
                                                  {"redirect_request": lambda *a, **k: None}))
        try:
            opener.open(req, timeout=5)
            self.fail("keine Weiterleitung")
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, 302)
            self.assertEqual(e.headers["Location"], "/#/karten")

    def test_eigenes_cover_fuer_box_inhalt(self):
        k = self.laden(self.mp3)
        self.alles()
        jpg = erzeugen(os.path.join(self.tmp.name, "b.jpg"), "-f", "lavfi", "-i", "color=blue:s=64x64", "-frames:v", "1")
        with open(jpg, "rb") as f:
            req = urllib.request.Request(self.url + f"/api/cover/hochladen?s=lokal_{k}", data=f.read(), method="POST",
                                         headers={"X-Peppa-Box": "1", "Content-Type": "image/jpeg"})
        with urllib.request.urlopen(req, timeout=5) as r:
            self.assertTrue(json.load(r)["ok"])
        self.assertEqual(karten.meta_lesen(medien.uri(k))["quelle"], "eigen")
        a = self.holen(f"/api/medien/inhalt?k={k}")
        self.assertEqual(a["cover_quelle"], "eigen")
        with urllib.request.urlopen(self.url + a["cover"], timeout=5) as r:
            self.assertEqual(r.headers["Content-Type"], "image/jpeg")


if __name__ == "__main__":
    unittest.main()
