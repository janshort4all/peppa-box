"""Eigene Dateien: Ablage, Hochladen in Stücken, Aufbereiten (echtes ffmpeg, kleine erzeugte Dateien).
Aufruf: cd software && python3 -m unittest -v test_medien
"""
import hashlib
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

import aufbereiter
import karten
import medien

FF = shutil.which("ffmpeg")


def erzeugen(pfad, *args):
    subprocess.run([FF, "-v", "error", "-y", *args, pfad], check=True)
    return pfad


def hochladen(datei, name=None, zeit=1, kennung=None, stueck=None, **kw):
    """Datei wie die App hochladen (Stück für Stück). Gibt das Ergebnis der Anmeldung zurück."""
    with open(datei, "rb") as f:
        daten = f.read()
    name = name or os.path.basename(datei)
    erg = medien.anmelden([{"name": name, "groesse": len(daten), "zeit": zeit}], kennung=kennung, **kw)
    assert erg["ok"], erg
    d = erg["dateien"][0]
    for nr in range(d["stuecke"]):
        if nr in d["vorhanden"] or (stueck is not None and nr not in stueck):
            continue
        teil = daten[nr * medien.STUECK:(nr + 1) * medien.STUECK]
        r = medien.stueck_schreiben(d["schluessel"], nr, hashlib.sha256(teil).hexdigest(), io.BytesIO(teil).read, len(teil))
        assert r["ok"], r
    return erg


@unittest.skipUnless(FF and shutil.which("ffprobe"), "ffmpeg fehlt")
class Grundlagen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fx = tempfile.mkdtemp()
        cls.mp3 = erzeugen(os.path.join(cls.fx, "02 Lied.mp3"), "-f", "lavfi", "-i", "sine=f=440:d=3",
                           "-c:a", "libmp3lame", "-b:a", "64k", "-metadata", "album=Mein Album", "-metadata", "track=2/5",
                           "-metadata", "title=Lied zwei")
        cls.mp3b = erzeugen(os.path.join(cls.fx, "01 Anfang.mp3"), "-f", "lavfi", "-i", "sine=f=330:d=2",
                            "-c:a", "libmp3lame", "-b:a", "64k", "-metadata", "album=Mein Album", "-metadata", "track=1/5")
        cls.wav = erzeugen(os.path.join(cls.fx, "laut.wav"), "-f", "lavfi", "-i", "sine=f=440:d=2", "-af", "volume=0.9")
        cls.jpg = erzeugen(os.path.join(cls.fx, "c.jpg"), "-f", "lavfi", "-i", "color=red:s=64x64", "-frames:v", "1")
        cls.mitcover = erzeugen(os.path.join(cls.fx, "mitcover.mp3"), "-f", "lavfi", "-i", "sine=f=500:d=2", "-i", cls.jpg,
                                "-map", "0:a", "-map", "1:v", "-c:a", "libmp3lame", "-c:v", "copy", "-id3v2_version", "3",
                                "-disposition:v", "attached_pic")
        ch = os.path.join(cls.fx, "ch.txt")
        with open(ch, "w") as f:
            f.write(";FFMETADATA1\n[CHAPTER]\nTIMEBASE=1/1000\nSTART=0\nEND=2000\ntitle=Kapitel 1\n"
                    "[CHAPTER]\nTIMEBASE=1/1000\nSTART=2000\nEND=4000\ntitle=Kapitel 2\n")
        cls.m4b = erzeugen(os.path.join(cls.fx, "buch.m4b"), "-f", "lavfi", "-i", "sine=f=300:d=4", "-i", ch,
                           "-map_metadata", "1", "-map_chapters", "1", "-c:a", "aac", "-b:a", "64k")
        cls.kaputt = os.path.join(cls.fx, "kaputt.mp3")
        with open(cls.kaputt, "wb") as f:
            f.write(b"\x00" * 5000)
        cls.text = os.path.join(cls.fx, "liesmich.mp3")
        with open(cls.text, "w") as f:
            f.write("Das ist keine Musik. " * 200)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.fx, ignore_errors=True)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        for p in (mock.patch.dict(os.environ, {"HOME": self.tmp.name}),):
            p.start()
            self.addCleanup(p.stop)
        os.environ.pop("PEPPA_MEDIEN", None)
        karten._cache["mtime"] = None
        self.auf = aufbereiter.Aufbereiter(log=lambda t: None)

    def alles(self):
        while self.auf.schritt():
            pass

    # ---------------------------------------------------------------- Adressen
    def test_adressen(self):
        u = medien.uri("0123456789ab")
        self.assertTrue(medien.ist_lokal(u))
        self.assertEqual(medien.uri_aus_link("http://peppabox.local/k/0123456789ab"), u)
        self.assertEqual(medien.uri_aus_link("http://192.168.2.40/k/0123456789AB/"), u)
        self.assertIsNone(medien.uri_aus_link("https://open.spotify.com/album/123"))
        self.assertEqual(karten.uri_zu_link(u), "http://peppabox.local/k/0123456789ab")
        with self.assertRaises(ValueError):
            karten.uri_pruefen("peppa:lokal:../../etc")

    def test_natuerliche_reihenfolge(self):
        namen = ["Folge 10.mp3", "Folge 2.mp3", "Folge 1.mp3"]
        self.assertEqual(sorted(namen, key=medien.natuerlich), ["Folge 1.mp3", "Folge 2.mp3", "Folge 10.mp3"])

    # ---------------------------------------------------------------- Hochladen
    def test_hochladen_pruefen_reihenfolge_titel(self):
        erg = hochladen(self.mp3)
        k = erg["inhalt"]
        hochladen(self.mp3b, kennung=k)
        self.assertEqual(medien.zustand(medien.laden(k)), "in_arbeit")
        self.alles()
        i = medien.laden(k)
        self.assertEqual(medien.zustand(i), "bereit")
        tl = medien.titelliste(i)
        self.assertEqual([t["name"] for t in tl], ["01 Anfang", "Lied zwei"])   # Titelnummer vor Dateiname
        self.assertEqual(i["titel"], "Mein Album")
        self.assertTrue(-30 < i["lufs"] < -5)
        self.assertAlmostEqual(i["gain_db"], max(-12, min(12, medien.ZIEL_LUFS - i["lufs"])), places=1)
        self.assertTrue(os.path.exists(medien.dateipfad(tl[0]["datei"])))
        self.assertEqual(os.listdir(medien.hochladen_ordner()), [])                # nichts Halbes bleibt liegen

    def test_abbruch_und_weitermachen(self):
        groesse = 9 * 1024 * 1024 + 123                                            # drei Stücke
        roh = os.path.join(self.tmp.name, "gross.mp3")
        with open(self.mp3, "rb") as f:
            kopf = f.read()
        with open(roh, "wb") as f:
            f.write(kopf + b"\x00" * (groesse - len(kopf)))
        erg = hochladen(roh, stueck={0})                                           # nur das erste Stück, dann Abbruch
        k, s = erg["inhalt"], erg["dateien"][0]["schluessel"]
        self.assertEqual(medien.stuecke_da(s), [0])
        weiter = medien.anmelden([{"name": "gross.mp3", "groesse": groesse, "zeit": 1}], kennung=k)
        self.assertEqual(weiter["dateien"][0]["vorhanden"], [0])                   # die Box weiß, was schon da ist
        hochladen(roh, kennung=k)
        self.assertEqual(medien.fertige_hochladungen(), [s])

    def test_beschaedigtes_stueck_wird_abgelehnt(self):
        with open(self.mp3, "rb") as f:
            daten = f.read()
        erg = medien.anmelden([{"name": "a.mp3", "groesse": len(daten), "zeit": 1}])
        s = erg["dateien"][0]["schluessel"]
        r = medien.stueck_schreiben(s, 0, hashlib.sha256(b"anders").hexdigest(), io.BytesIO(daten).read, len(daten))
        self.assertFalse(r["ok"])
        self.assertTrue(r["wiederholen"])
        self.assertEqual(medien.stuecke_da(s), [])
        r = medien.stueck_schreiben(s, 0, hashlib.sha256(daten).hexdigest(), io.BytesIO(daten[:10]).read, len(daten))
        self.assertFalse(r["ok"])                                                  # Übertragung abgebrochen
        r = medien.stueck_schreiben(s, 0, hashlib.sha256(daten).hexdigest(), io.BytesIO(daten).read, len(daten) - 1)
        self.assertFalse(r["ok"])                                                  # falsche Länge

    def test_unbekannte_datei(self):
        r = medien.stueck_schreiben("0" * 24, 0, "0" * 64, io.BytesIO(b"x").read, 1)
        self.assertFalse(r["ok"])
        self.assertTrue(r["neu_anmelden"])
        with self.assertRaises(ValueError):
            medien.stueck_schreiben("../../x", 0, "0" * 64, io.BytesIO(b"x").read, 1)

    def test_zu_wenig_platz(self):
        with mock.patch.object(medien, "frei_bytes", return_value=1000):
            erg = medien.anmelden([{"name": "a.mp3", "groesse": 5000, "zeit": 1}])
        self.assertFalse(erg["ok"])
        self.assertTrue(erg["platz"])
        self.assertIn("zu wenig Platz", erg["meldung"])
        self.assertEqual(medien.alle(), [])                                        # nichts angelegt

    def test_ungueltige_listen(self):
        self.assertFalse(medien.anmelden([])["ok"])
        self.assertFalse(medien.anmelden([{"name": "../x.mp3", "groesse": 1}])["ok"])
        self.assertFalse(medien.anmelden([{"name": "x.mp3", "groesse": 0}])["ok"])
        self.assertFalse(medien.anmelden([{"name": "x.mp3", "groesse": medien.MAX_DATEI + 1}])["ok"])
        self.assertFalse(medien.anmelden([{"name": "x.mp3", "groesse": 1}], kennung="0123456789ab")["ok"])

    def test_gleiche_datei_nur_einmal(self):
        k1 = hochladen(self.mp3)["inhalt"]
        self.alles()
        erg = medien.anmelden([{"name": os.path.basename(self.mp3), "groesse": os.path.getsize(self.mp3), "zeit": 1}])
        self.assertTrue(erg["dateien"][0]["fertig"])                               # schon fertig: nicht nochmal hochladen
        k2 = erg["inhalt"]
        self.assertEqual(medien.zustand(medien.laden(k2)), "bereit")
        hochladen(self.mp3, name="kopie.mp3")                                      # gleicher Inhalt, anderer Name
        self.alles()
        audio = [n for n in os.listdir(medien.dateien_ordner()) if n.endswith(".mp3")]
        self.assertEqual(len(audio), 1)
        self.assertNotEqual(k1, k2)

    def test_kaputte_und_falsche_dateien(self):
        k = hochladen(self.kaputt)["inhalt"]
        hochladen(self.text, kennung=k)
        hochladen(self.mp3, kennung=k)
        hochladen(self.kaputt, name="buch.aax", kennung=k)
        self.alles()
        i = medien.laden(k)
        meld = {d["name"]: d.get("meldung") for d in i["dateien"] if d["zustand"] == "fehler"}
        self.assertEqual(len(meld), 3, meld)
        self.assertIn("Kopiergeschützt", meld["buch.aax"])
        self.assertEqual(medien.zustand(i), "bereit")                              # die gute Datei spielt trotzdem
        self.assertEqual(len(medien.titelliste(i)), 1)

    def test_nur_kaputte_dateien(self):
        k = hochladen(self.kaputt)["inhalt"]
        self.alles()
        self.assertEqual(medien.zustand(medien.laden(k)), "fehler")

    def test_hoerbuch_aus_vielen_teilen_im_ordner(self):
        """Ordner „Music“ mit „Pettersson und Findus - Morgen, Findus, wird's was geben - Teil 1 … 12.mp3“, ohne
        Titelnummer und Album, alle mit demselben Titel in den Angaben (wie bei vielen Hörbuch-Downloads)."""
        k = None
        for n in (12, 2, 10, 1, 3, 11):                                        # Reihenfolge beim Auswählen egal
            name = f"Pettersson und Findus - Morgen, Findus, wird's was geben - Teil {n}.mp3"
            pfad = erzeugen(os.path.join(self.tmp.name, name), "-f", "lavfi", "-i", f"sine=f={200 + n * 20}:d=1.5",
                            "-c:a", "libmp3lame", "-b:a", "32k", "-metadata", "title=Morgen, Findus, wird's was geben")
            k = hochladen(pfad, name="Music/" + name, kennung=k)["inhalt"]
        self.alles()
        i = medien.laden(k)
        self.assertEqual(i["titel"], "Morgen, Findus, wird's was geben")       # nicht „Music“
        tl = medien.titelliste(i)
        self.assertEqual([t["name"] for t in tl], ["Teil 1", "Teil 2", "Teil 3", "Teil 10", "Teil 11", "Teil 12"])
        self.assertEqual([d["name"] for d in medien.ansicht(i)["liste"]][:2], ["Teil 1", "Teil 2"])

    def test_teile_ab_zehn_und_ohne_titelangabe(self):
        k = None
        for n in (10, 11, 12):
            name = f"Hörbuch - Folge {n}.mp3"
            pfad = erzeugen(os.path.join(self.tmp.name, name), "-f", "lavfi", "-i", "sine=f=300:d=1.2", "-c:a", "libmp3lame")
            k = hochladen(pfad, name="Download/" + name, kennung=k)["inhalt"]
        self.alles()
        i = medien.laden(k)
        self.assertEqual(i["titel"], "Hörbuch")
        self.assertEqual([t["name"] for t in medien.titelliste(i)], ["Folge 10", "Folge 11", "Folge 12"])

    def test_neustart_schleife_wird_verhindert(self):
        """Box startet bei derselben Datei immer wieder neu: beim zweiten Mal wird sie übersprungen."""
        k = hochladen(self.mp3)["inhalt"]
        hochladen(self.mp3b, kennung=k)
        a1 = aufbereiter.Aufbereiter(log=lambda t: None, kennung="lauf1")
        while medien.fertige_hochladungen():
            a1.schritt()
        datei = medien.zu_pruefen()[0][2]
        for n, lauf in enumerate(("lauf1", "lauf2", "lauf3")):      # jeder Lauf „stirbt“ mitten in der Datei
            a = aufbereiter.Aufbereiter(log=lambda t: None, kennung=lauf)
            with mock.patch.object(aufbereiter, "datei_aufbereiten", side_effect=SystemExit("Strom weg")):
                try:
                    a.schritt()
                except SystemExit:
                    pass
            if n < 2:
                self.assertEqual(aufbereiter.vermerk_lesen()["datei"], datei)
        a = aufbereiter.Aufbereiter(log=lambda t: None, kennung="lauf4")
        a.schritt()
        d = next(d for d in medien.audio(medien.laden(k)) if d.get("datei") == datei)
        self.assertEqual(d["zustand"], "fehler")
        self.assertIn("zweimal neu gestartet", d["meldung"])
        self.assertIsNone(aufbereiter.vermerk_lesen())
        while a.schritt():
            pass
        self.assertEqual(medien.zustand(medien.laden(k)), "bereit")             # die andere Datei spielt

    def test_ein_unterbrochener_lauf_versucht_es_noch_einmal(self):
        k = hochladen(self.mp3)["inhalt"]
        a1 = aufbereiter.Aufbereiter(log=lambda t: None, kennung="lauf1")
        a1.schritt()
        with mock.patch.object(aufbereiter, "datei_aufbereiten", side_effect=SystemExit("Strom weg")):
            try:
                a1.schritt()
            except SystemExit:
                pass
        a2 = aufbereiter.Aufbereiter(log=lambda t: None, kennung="lauf2")
        while a2.schritt():
            pass
        self.assertEqual(medien.zustand(medien.laden(k)), "bereit")

    def test_wartet_waehrend_hochgeladen_wird_und_pausiert_bei_musik(self):
        k = hochladen(self.mp3)["inhalt"]
        laedt, musik, pausen = [True], [False], []
        a = aufbereiter.Aufbereiter(log=lambda t: None, beschaeftigt=lambda: laedt[0], musik=lambda: musik[0],
                                    schlaf=pausen.append)
        self.assertEqual(a.schritt(), "warten")
        self.assertEqual(a.wartet, "hochladen")
        self.assertEqual(medien.fertige_hochladungen() != [], True)              # nichts übernommen
        laedt[0], musik[0] = False, True
        while a.schritt():
            pass
        self.assertEqual(medien.zustand(medien.laden(k)), "bereit")
        self.assertEqual(pausen, [aufbereiter.MUSIK_PAUSE_S])                    # nach der Datei Pause für die Musik

    def test_kapitel_werden_titel(self):
        k = hochladen(self.m4b)["inhalt"]
        self.alles()
        tl = medien.titelliste(medien.laden(k))
        self.assertEqual([t["name"] for t in tl], ["Kapitel 1", "Kapitel 2"])
        self.assertEqual((tl[1]["start_ms"], tl[1]["ende_ms"]), (2000, 4000))

    def test_umwandeln_wenn_noetig(self):
        k = hochladen(self.wav)["inhalt"]
        self.alles()
        i = medien.laden(k)
        d = medien.audio(i)[0]
        self.assertEqual(d["zustand"], "ok")
        self.assertTrue(d["datei"].endswith(".opus"))
        self.assertEqual(d["umgewandelt"], "pcm_s16le")
        self.assertEqual([n for n in os.listdir(medien.dateien_ordner()) if n.endswith(".wav")], [])
        hochladen(self.mp3, kennung=k)
        self.alles()
        self.assertTrue(any(d["datei"].endswith(".mp3") for d in medien.audio(medien.laden(k))))   # MP3 bleibt

    def test_cover_aus_datei_und_bild(self):
        k = hochladen(self.mitcover)["inhalt"]
        self.alles()
        u = medien.uri(k)
        m = karten.meta_lesen(u)
        self.assertTrue(m["hat_cover"])
        self.assertEqual(m["quelle"], "datei")
        k2 = hochladen(self.mp3)["inhalt"]
        hochladen(self.jpg, name="Album/cover.jpg", kennung=k2)
        self.alles()
        self.assertEqual(karten.meta_lesen(medien.uri(k2))["quelle"], "datei")
        i = medien.laden(k2)
        self.assertEqual(len(medien.titelliste(i)), 1)                              # Bild ist kein Titel

    def test_cover_von_spotify_hat_vorrang(self):
        sp = "spotify:album:4aawyAB9vmqN3uQ7FjRGTy"
        with open(self.jpg, "rb") as f:
            karten.meta_schreiben(sp, titel="Spotify-Titel", bild=f.read(), quelle="oembed")
        k = hochladen(self.mitcover, spotify=sp)["inhalt"]
        self.alles()
        self.assertEqual(karten.meta_lesen(medien.uri(k))["quelle"], "spotify")
        self.assertEqual(medien.zu_spotify(sp)["id"], k)
        self.assertEqual(medien.fuer_karte(sp)["id"], k)

    def test_eigene_reihenfolge_bleibt(self):
        k = hochladen(self.mp3)["inhalt"]
        hochladen(self.mp3b, kennung=k)
        self.alles()

        def drehen(i):
            i["dateien"].reverse()
            i["reihenfolge_eigen"] = True
        medien.aendern(k, drehen)
        tl = medien.titelliste(medien.laden(k))
        self.assertEqual(tl[0]["name"], "Lied zwei")
        hochladen(self.m4b, kennung=k)
        self.alles()
        tl = medien.titelliste(medien.laden(k))
        self.assertEqual([t["name"] for t in tl][:2], ["Lied zwei", "01 Anfang"])  # neue Dateien hinten dran

    def test_loeschen_raeumt_auf(self):
        k = hochladen(self.mp3)["inhalt"]
        self.alles()
        self.assertTrue(os.listdir(medien.dateien_ordner()))
        medien.loeschen(k)
        self.assertEqual(os.listdir(medien.dateien_ordner()), [])
        self.assertIsNone(medien.laden(k))

    def test_strom_weg_vor_dem_aufbereiten(self):
        k = hochladen(self.mp3)["inhalt"]
        neu = aufbereiter.Aufbereiter(log=lambda t: None)                          # „nach dem Neustart“
        while neu.schritt():
            pass
        self.assertEqual(medien.zustand(medien.laden(k)), "bereit")

    def test_alte_hochladung_wird_weggeraeumt(self):
        erg = medien.anmelden([{"name": "a.mp3", "groesse": 10, "zeit": 1}])
        s = erg["dateien"][0]["schluessel"]
        self.assertTrue(os.path.isdir(os.path.join(medien.hochladen_ordner(), s)))
        import time
        medien.aufraeumen(jetzt=time.time() + medien.HOCHLADEN_ALTER_S + 10)
        self.assertFalse(os.path.isdir(os.path.join(medien.hochladen_ordner(), s)))

    def test_ohne_ffmpeg_verstaendliche_meldung(self):
        k = hochladen(self.mp3)["inhalt"]
        with mock.patch.object(aufbereiter, "verfuegbar", return_value=False):
            self.alles()
        d = medien.audio(medien.laden(k))[0]
        self.assertEqual(d["zustand"], "fehler")
        self.assertIn("ffmpeg", d["meldung"])

    def test_ansicht(self):
        k = hochladen(self.mp3)["inhalt"]
        a = medien.ansicht(medien.laden(k))
        self.assertEqual(a["zustand"], "in_arbeit")
        self.assertEqual(a["liste"][0]["fortschritt"], 1.0)
        self.alles()
        a = medien.ansicht(medien.laden(k))
        self.assertEqual(a["titel_anzahl"], 1)
        self.assertGreater(a["bytes"], 1000)
        json.dumps(a)


if __name__ == "__main__":
    unittest.main()
