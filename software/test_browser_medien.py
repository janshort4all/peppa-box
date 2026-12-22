"""Eltern-App im echten Chrome: eigene Dateien hochladen, Karte damit bespielen, Abbrüche beim Hochladen,
Spotify-Karte „für unterwegs“ ergänzen, Inhalt bearbeiten, Speicher. Box-Software wie in test_browser nachgebildet,
der Aufbereiter läuft echt (ffmpeg).
Aufruf: cd software && python3 -m unittest -v test_browser_medien
"""
import os
import shutil
import tempfile
import time
import unittest

import karten
import medien
import peppa_web
import test_browser
from test_medien import erzeugen

expect = test_browser.expect


@unittest.skipUnless(test_browser.sync_playwright and test_browser.CHROME and shutil.which("ffmpeg"),
                     "Playwright, Chrome oder ffmpeg fehlt")
class BrowserMedien(unittest.TestCase):
    suchen = staticmethod(test_browser.Browser.suchen)
    spieler = classmethod(test_browser.Browser.spieler.__func__)
    tearDownClass = classmethod(test_browser.Browser.tearDownClass.__func__)
    setUp = test_browser.Browser.setUp

    @classmethod
    def setUpClass(cls):
        test_browser.Browser.setUpClass.__func__(cls)
        cls._ruhe, peppa_web.aufbereiter.HOCHLADEN_RUHE_S = peppa_web.aufbereiter.HOCHLADEN_RUHE_S, 0.5
        cls.addClassCleanup(setattr, peppa_web.aufbereiter, "HOCHLADEN_RUHE_S", cls._ruhe)
        cls.fx = tempfile.mkdtemp()
        cls.mp3a = erzeugen(os.path.join(cls.fx, "01 Der Anfang.mp3"), "-f", "lavfi", "-i", "sine=f=440:d=4",
                            "-c:a", "libmp3lame", "-metadata", "album=Das Waldhörspiel", "-metadata", "track=1")
        cls.mp3b = erzeugen(os.path.join(cls.fx, "02 Das Ende.mp3"), "-f", "lavfi", "-i", "sine=f=330:d=3",
                            "-c:a", "libmp3lame", "-metadata", "album=Das Waldhörspiel", "-metadata", "track=2")
        cls.txt = os.path.join(cls.fx, "liesmich.txt")
        with open(cls.txt, "w") as f:
            f.write("kein Ton")

    def tearDown(self):
        for i in medien.alle():
            medien.loeschen(i["id"])

    def warten_bereit(self, zeit=20):
        ende = time.time() + zeit
        while time.time() < ende:
            alle = medien.alle()
            if alle and all(medien.zustand(i) == "bereit" for i in alle):
                return alle
            time.sleep(0.2)
        self.fail(f"nicht bereit: {[medien.zustand(i) for i in medien.alle()]}")

    def test_eigene_dateien_bis_zur_karte(self):
        pg = self.pg
        pg.goto(self.url + "/#/karten/neu")
        pg.click("[data-quelle=dateien]")
        expect(pg.locator("#weiter")).to_be_disabled()
        pg.set_input_files("#a-dateien", [self.mp3b, self.mp3a, self.txt])
        expect(pg.locator(".toast")).to_contain_text("übersprungen")                   # Textdatei wird nicht angenommen
        expect(pg.locator("#weiter")).to_be_enabled()
        alle = self.warten_bereit()
        expect(pg.locator("#boxvorschau .titel")).to_have_text("Das Waldhörspiel")      # Name aus den Dateien
        tl = medien.titelliste(alle[0])
        self.assertEqual([t["name"] for t in tl], ["01 Der Anfang", "02 Das Ende"])     # Reihenfolge nach Titelnummer
        pg.fill("#a-name", "Waldgeschichte")
        pg.click("#a-namesp")
        expect(pg.locator("#boxvorschau .titel")).to_have_text("Waldgeschichte")
        pg.click("#weiter")
        expect(pg.locator("#wtitel")).to_have_text("Lege jetzt die Karte auf das Kartenfach")
        self.karte.update(uid="04:55:66:77", link=None)
        expect(pg.locator(".erfolg h2").first).to_have_text("Fertig! Die Karte ist bespielt.")
        k = alle[0]["id"]
        self.assertEqual(self.karte["link"], "http://peppabox.local/k/" + k)
        expect(pg.locator("#fertigstand")).to_contain_text("auch ohne Internet")
        pg.goto(self.url + "/#/karten")
        expect(pg.locator(".kachel .marke.gut", has_text="Auf der Box")).to_be_visible()
        expect(pg.locator("#offlinezahl")).to_contain_text("1 Karte spielt auch ohne Internet")
        self.assertEqual(self.fehler, [])

    def test_startseite_zeigt_titel_und_waehlt_aus(self):
        pg, cls = self.pg, type(self)
        i = medien.neu(titel="Findus")
        i["dateien"] = [{"schluessel": f"{n:024x}", "name": f"Pettersson und Findus - Morgen, Findus, wird's was geben - Teil {n}.mp3",
                         "art": "audio", "zustand": "ok", "datei": f"{n:064x}.mp3", "dauer_ms": 185000} for n in range(1, 37)]
        medien.speichern(i)
        tl = medien.titelliste(i)
        self.assertEqual(len(tl), 36)

        def spiele(n, wiedergabe="spielt"):
            cls.wiedergabe = wiedergabe
            cls.zusatz = {"quelle": "lokal", "lokal": {"kennung": i["id"], "titel": "Findus", "nr": n, "anzahl": 36, "stelle_s": 72,
                          "stueck": tl[n - 1]["name"], "stueck_kennung": tl[n - 1]["kennung"], "dauer_s": 185, "problem": None}}
        self.addCleanup(setattr, cls, "zusatz", {})
        pg.goto(self.url + "/#/start")
        expect(pg.locator("#lzahl")).to_be_visible()
        expect(pg.locator("#laeuft")).to_be_hidden()                                    # keine Karte
        spiele(20)
        self.karte.update(uid="04:55:66:88", link="http://peppabox.local/k/" + i["id"])
        expect(pg.locator("#lnr")).to_have_text("Läuft gerade · Titel 20 von 36")
        expect(pg.locator("#lname")).to_have_text(tl[19]["name"])
        expect(pg.locator("#lstelle")).to_have_text("1:12 von 3:05")
        pg.click("#laeuftknopf")
        expect(pg.locator("#tliste button")).to_have_count(36)
        expect(pg.locator("#tliste li.an")).to_be_in_viewport()                         # zum laufenden Titel gerollt
        if os.environ.get("BILDER"):
            pg.screenshot(path=os.environ["BILDER"] + "/liste.png", full_page=True)
        pg.locator("#tliste button").nth(24).click()
        expect(pg.locator("#lnr")).to_be_visible()
        ende = time.time() + 5
        while not self.befehle and time.time() < ende:
            time.sleep(0.1)
        self.assertEqual(self.befehle, [f"titel:{i['id']}:{tl[24]['kennung']}"])
        rollen = pg.evaluate("document.querySelector('#tliste').scrollTop")
        spiele(25, "pause")
        expect(pg.locator("#lnr")).to_have_text("Pause · Titel 25 von 36")
        expect(pg.locator("#tliste li.an b")).to_have_text(tl[24]["name"])
        self.assertEqual(pg.evaluate("document.querySelector('#tliste').scrollTop"), rollen)
        pg.click("#laeuftknopf")
        expect(pg.locator("#tliste")).to_be_hidden()
        if os.environ.get("BILDER"):
            pg.emulate_media(color_scheme="dark")
            pg.screenshot(path=os.environ["BILDER"] + "/zu.png", full_page=True)
        cls.zusatz = {"quelle": "spotify", "lokal": cls.zusatz["lokal"]}                # danach eine Spotify-Karte
        expect(pg.locator("#laeuft")).to_be_hidden()
        self.assertEqual(self.fehler, [])

    def test_hochladen_uebersteht_verbindungsabbrueche(self):
        pg = self.pg
        zaehler = {"n": 0}
        echt = peppa_web.STROM["/api/medien/stueck"]

        def stoeren(lesen, laenge, kopf):
            zaehler["n"] += 1
            if zaehler["n"] in (1, 2):                                               # die ersten zwei Stücke: Verbindung bricht ab
                lesen(laenge)
                raise ConnectionResetError("WLAN weg")
            return echt(lesen, laenge, kopf)
        peppa_web.STROM["/api/medien/stueck"] = stoeren
        self.addCleanup(peppa_web.STROM.__setitem__, "/api/medien/stueck", echt)
        pg.goto(self.url + "/#/karten/neu")
        pg.click("[data-quelle=dateien]")
        pg.set_input_files("#a-dateien", [self.mp3a, self.mp3b])
        alle = self.warten_bereit(30)
        self.assertEqual(len(medien.titelliste(alle[0])), 2)
        self.assertGreaterEqual(zaehler["n"], 4)
        expect(pg.locator("#hochband")).to_be_hidden()
        self.fehler = [f for f in self.fehler if "ERR_" not in f and "Failed to fetch" not in f]
        self.assertEqual(self.fehler, [])

    def test_spotify_karte_fuer_unterwegs(self):
        pg = self.pg
        uri = "spotify:playlist:37i9dQZF1DXcBWIGoYBM5M"
        karten.eintragen("04:AA:BB:01", uri, auf_karte=True)
        pg.goto(self.url + "/#/karten")
        pg.click(".kachel")
        pg.set_input_files("#d-dateien", [self.mp3a])
        expect(pg.locator("#inhalt h1")).to_have_text("Auf der Box")
        alle = self.warten_bereit()
        self.assertEqual(alle[0]["spotify"], uri)
        expect(pg.locator(".marke.gut", has_text="Spielt ohne Internet")).to_be_visible()
        pg.goto(self.url + "/#/karten")
        expect(pg.locator(".kachel .marke.gut", has_text="Spotify + Box")).to_be_visible()
        self.assertEqual(self.fehler, [])

    def test_inhalt_bearbeiten_und_speicher(self):
        pg = self.pg
        pg.goto(self.url + "/#/karten/neu?lokal=")
        pg.click("[data-quelle=dateien]")
        pg.set_input_files("#a-dateien", [self.mp3a, self.mp3b])
        alle = self.warten_bereit()
        k = alle[0]["id"]
        pg.goto(self.url + f"/#/karten/inhalt?k={k}")
        expect(pg.locator(".titelliste li")).to_have_count(2)
        pg.locator(".titelliste li").nth(0).locator("[data-a=runter]").click()        # Reihenfolge tauschen
        expect(pg.locator(".titelliste li").nth(0)).to_contain_text("Das Ende")
        self.assertEqual(medien.titelliste(medien.laden(k))[0]["name"], "02 Das Ende")
        pg.goto(self.url + "/#/einstellungen/speicher")
        expect(pg.locator("#sp-b .zeilenlink")).to_have_count(1)
        expect(pg.locator("#sp-b")).to_contain_text("nicht verwendet")
        pg.click("#sp-b .zeilenlink")
        pg.click("[data-a=loeschen]")
        pg.click("dialog .btn.gefahr")
        expect(pg.locator("#inhalt h1")).to_have_text("Karten")
        self.assertEqual(medien.alle(), [])
        self.assertEqual(self.fehler, [])


if __name__ == "__main__":
    unittest.main()
