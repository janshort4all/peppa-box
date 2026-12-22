"""Browser-Test der Eltern-Seite: echte Seite (peppa_web) mit simuliertem Kartenleser, bedient von Chrome.
Prüft den Ablauf "Karte bespielen" von der Link-Eingabe bis zum Etikett-Download, die Rückfrage bei belegten
Karten, die Kartenliste und die Seiten beider Bereiche (keine Fehler in der Konsole).
Braucht Playwright für Python und Chrome/Chromium; fehlt eins davon, wird der Test übersprungen.
Aufruf: cd software && python3 -m unittest -v test_browser
"""
import http.server
import io
import json
import os
import re
import shutil
import tempfile
import threading
import time
import unittest
from unittest import mock

try:
    from playwright.sync_api import expect, sync_playwright
except ImportError:                                        # ohne Playwright kein Browser-Test
    sync_playwright = None

import cover
import einstellungen
import fernbedienung
import karten
import peppa_web

CHROME = next((p for p in (os.environ.get("PEPPA_CHROME"), shutil.which("google-chrome"), shutil.which("chromium"),
                           "/usr/bin/google-chrome") if p and os.path.exists(p)), None)
PL = "https://open.spotify.com/playlist/37i9dQZF1DXcBWIGoYBM5M"
AL = "https://open.spotify.com/album/4aawyAB9vmqN3uQ7FjRGTy"


def bild(farbe):
    from PIL import Image, ImageDraw
    b = Image.new("RGB", (640, 640), farbe)
    ImageDraw.Draw(b).ellipse((120, 120, 520, 520), fill=(255, 255, 255))
    p = io.BytesIO()
    b.save(p, "JPEG")
    return p.getvalue()


@unittest.skipUnless(sync_playwright and CHROME, "Playwright oder Chrome fehlt")
class Browser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.patches = [mock.patch.object(einstellungen, "LAUF", cls.tmp.name),
                       mock.patch.object(peppa_web, "STATUS_DATEI", os.path.join(cls.tmp.name, "status.json")),
                       mock.patch.object(peppa_web, "BEDIENUNG_DATEI", os.path.join(cls.tmp.name, "bedienung.json")),
                       mock.patch.object(peppa_web, "TROCKEN", True),
                       mock.patch.dict(os.environ, {"HOME": cls.tmp.name}),
                       mock.patch.object(cover, "suchen", side_effect=cls.suchen)]
        for p in cls.patches:
            p.start()
        einstellungen._cache["mtime"] = None
        cls.karte = {"uid": None, "link": None}
        cls.wiedergabe, cls.befehle = "spielt", []
        cls.laeuft = True
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), peppa_web.Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        threading.Thread(target=cls.spieler, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.pw = sync_playwright().start()
        cls.chrome = cls.pw.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])

    @classmethod
    def tearDownClass(cls):
        cls.laeuft = False
        cls.chrome.close()
        cls.pw.stop()
        cls.server.shutdown()
        cls.server.server_close()
        for p in cls.patches:
            p.stop()
        cls.tmp.cleanup()

    @staticmethod
    def suchen(uri, holen=None, api=None, original=None):
        nr = uri.split(":")[2]
        h = sum(map(ord, nr))
        return {"titel": f"Peppa Lieder {nr[:4]}", "bild": cover._bild_normal(bild(((h * 37) % 200 + 30, (h * 91) % 180 + 40, 90))),
                "quelle": "oembed", "meldung": None}

    @classmethod
    def spieler(cls):
        """Ersatz für peppa_player: schreibt den Status und führt Bespielen-Aufträge wie der echte Player aus."""
        while cls.laeuft:
            try:
                for befehl, gueltig in fernbedienung.abholen():          # Fernbedienung wie der echte Player
                    cls.befehle.append(befehl)
                    if befehl == "play":
                        cls.wiedergabe = "pause" if cls.wiedergabe == "spielt" else "spielt"
                with open(peppa_web.STATUS_DATEI, "w") as f:
                    json.dump({"zeit": time.time(), "karte": cls.karte["uid"], "link": cls.karte["link"], "spotify_bereit": True,
                               "wiedergabe": cls.wiedergabe if cls.karte["uid"] else None,
                               **getattr(cls, "zusatz", {}),
                               "akku": {"prozent": 64, "spannung": 3.9, "richtung": "akku", "prozent_ohne_netzteil": 64}}, f)
                a, uid = karten.auftrag_offen(), cls.karte["uid"]
                if a and uid:
                    vorher = cls.karte["link"] or karten.link_fuer_uid(uid)
                    if vorher and vorher.rstrip("/") != a["link"] and not a.get("ueberschreiben"):
                        m = cover.LINK_RE.search(vorher)
                        karten.auftrag_ergebnis(a, status="belegt", uid=uid, vorher_link=vorher, vorher_uri=f"spotify:{m.group(1)}:{m.group(2)}", meldung="belegt")
                    else:
                        cls.karte["link"] = a["link"]
                        karten.eintragen(uid, a["uri"], titel=(karten.meta_lesen(a["uri"]) or {}).get("titel"), auf_karte=True, typ="ntag")
                        karten.auftrag_ergebnis(a, status="fertig", uid=uid, auf_karte=True, typ="ntag", grund="ok", meldung="Der Link steht jetzt auf der Karte.")
            except Exception:
                pass
            time.sleep(0.2)

    def setUp(self):
        self.karte.update(uid=None, link=None)
        type(self).wiedergabe = "spielt"
        self.befehle.clear()
        for uid in list(karten.laden()):
            karten.entfernen(uid)
        karten.auftrag_abbrechen()
        peppa_web._COVER_VERSUCH.clear()
        self.fehler = []
        self.ctx = self.chrome.new_context(viewport={"width": 390, "height": 844}, accept_downloads=True)
        self.addCleanup(self.ctx.close)
        self.pg = self.ctx.new_page()
        self.pg.on("console", lambda m: self.fehler.append(m.text) if m.type == "error" else None)
        self.pg.on("pageerror", lambda e: self.fehler.append(str(e)))
        self.pg.set_default_timeout(8000)

    SEITEN = ("start", "karten", "karten/neu", "einstellungen", "einstellungen/zeiten", "einstellungen/ton", "einstellungen/tasten",
              "einstellungen/etiketten", "einstellungen/speicher", "einstellungen/software", "einstellungen/wlan", "einstellungen/zustand", "hilfe")

    def test_alle_seiten_laden_ohne_fehler(self):
        for seite in self.SEITEN:
            self.pg.goto(f"{self.url}/#/{seite}")
            expect(self.pg.locator("#inhalt h1")).to_have_count(1)
            time.sleep(0.4)
        self.assertEqual(self.fehler, [])

    def test_navigation_ohne_bereiche(self):
        """Umbau 05.12.2026: kein Umschalter Alltag/Entwickler mehr, vier Hauptpunkte."""
        pg = self.pg
        pg.goto(self.url + "/#/start")
        self.assertEqual(pg.locator(".leiste a").all_inner_texts(), ["Start", "Karten", "Einstellungen", "Hilfe"])
        expect(pg.locator(".bereich")).to_have_count(0)
        expect(pg.locator(".dev-hinweis")).to_have_count(0)
        pg.click(".leiste a >> text=Einstellungen")
        expect(pg.locator("#inhalt h1")).to_have_text("Einstellungen")
        pg.click(".menue a >> text=Zeiten")
        expect(pg.locator("#inhalt h1")).to_have_text("Zeiten")
        expect(pg.locator(".leiste a[aria-current=page]")).to_have_text("Einstellungen")
        pg.click(".zurueck")
        expect(pg.locator("#inhalt h1")).to_have_text("Einstellungen")

    def test_fruehere_adressen_leiten_weiter(self):
        for alt, h1 in (("dev/system", "Software-Update"), ("dev/ton", "Lautstärke & Klang"), ("dev/bedienung", "Tasten & Touch"),
                        ("dev/etiketten", "Etiketten"), ("zeiten", "Zeiten")):
            self.pg.goto(f"{self.url}/#/{alt}")
            expect(self.pg.locator("#inhalt h1")).to_have_text(h1)

    def test_jede_funktion_mit_hoechstens_zwei_klicks(self):
        """Wunsch Jan 05.12.2026: jede Funktion von der Startseite aus mit höchstens zwei Klicks."""
        pg = self.pg
        self.karte.update(uid="04:11:22:33", link=PL)
        erreichbar = {}                                                         # Text -> Klicks
        def sammeln(klicks):
            for t in pg.locator("#inhalt button:visible, #inhalt a:visible, #inhalt summary:visible, #inhalt h2:visible, #inhalt label:visible, #inhalt b:visible").all_inner_texts():
                for zeile in t.split("\n"):
                    zeile = zeile.strip()
                    if zeile and zeile not in erreichbar:
                        erreichbar[zeile] = klicks
        pg.goto(self.url + "/#/start")
        expect(pg.locator("#hero .titel")).to_contain_text("Peppa Lieder")
        sammeln(0)
        ziele = ["#/" + s for s in self.SEITEN if s != "start"]
        for ziel in ziele:
            klicks = 1 if ziel.count("/") == 1 or ziel == "#/karten/neu" else 2   # Hauptpunkt bzw. Hauptpunkt → Menüzeile
            pg.goto(self.url + "/" + ziel)
            expect(pg.locator("#inhalt h1")).to_have_count(1)
            time.sleep(0.3)
            sammeln(klicks)
        # Unterseiten sind von ihrem Hauptpunkt aus verlinkt
        pg.goto(self.url + "/#/einstellungen")
        for s in self.SEITEN:
            if s.startswith("einstellungen/"):
                expect(pg.locator(f'.menue a[href="#/{s}"]')).to_have_count(1)
        pg.goto(self.url + "/#/start")
        expect(pg.locator('a[href="#/karten/neu"]').first).to_be_visible()
        for funktion in ("Neue Karte bespielen", "Musik neu starten", "Box neu starten", "Ausschalten", "Sparzustand", "Karte von vorn",
                         "Schlummer-Timer", "Lautstärke-Grenzen", "Klang (Equalizer)", "Ansagen anhören", "Ruhezeit einstellen",
                         "Automatisch in den Sparzustand", "Prüfen und einstellen", "Was die Tasten können", "Nach Updates suchen",
                         "Letzte Meldungen der Box", "Diagnose (für die Fehlersuche)", "Testbogen laden", "An der Box ansagen"):
            self.assertIn(funktion, erreichbar, funktion)
            self.assertLessEqual(erreichbar[funktion], 2, funktion)
        for funktion in ("Musik neu starten", "Ausschalten", "Sparzustand", "Neue Karte bespielen", "Schlummer-Timer", "Karte von vorn"):
            self.assertEqual(erreichbar[funktion], 0, funktion)                 # Kernfunktionen direkt auf Start
        self.assertEqual(self.fehler, [])

    def test_wlan_eintragen_wechseln_loeschen(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        nm = os.path.join(d, "nm"); os.makedirs(nm)
        with open(os.path.join(nm, "peppa-wlan.nmconnection"), "w") as f:
            f.write("[connection]\nid=peppa-wlan\nuuid=11111111-1111-1111-1111-111111111111\nautoconnect-priority=10\n"
                    "[wifi]\nssid=Zuhause\n[wifi-security]\nkey-mgmt=wpa-psk\npsk=geheimzuhause\n")
        nmcli = os.path.join(d, "nmcli")
        with open(nmcli, "w") as f:
            f.write("#!/bin/sh\ncase \"$*\" in *active*) echo '11111111-1111-1111-1111-111111111111:802-11-wireless:peppa-wlan' ;;"
                    " *'wifi list'*) printf 'Hotel Seeblick:66:WPA2:2412 MHz\\nZuhause:80:WPA2:2412 MHz\\n' ;; esac\nexit 0\n")
        os.chmod(nmcli, 0o755)
        umg = {"PEPPA_WLAN_HELFER": os.path.join(os.path.dirname(peppa_web.__file__), "wlan_verwalten.py"),
               "PEPPA_NM_CONNECTIONS": nm, "PEPPA_NMCLI": nmcli, "PEPPA_TROCKEN": "1",
               "PEPPA_WLAN_STATUS": os.path.join(d, "status.json")}
        pg = self.pg
        with mock.patch.dict(os.environ, umg):
            pg.goto(self.url + "/#/einstellungen/wlan")
            expect(pg.locator("#wliste")).to_contain_text("Zuhause")
            expect(pg.locator("#wliste")).to_contain_text("Heim-WLAN")
            expect(pg.locator("#wliste [data-loeschen]")).to_have_count(0)          # Heim-WLAN und aktives nie löschbar
            pg.click("#wsuchen")
            expect(pg.locator("#wnetze .netz")).to_have_count(2)
            expect(pg.locator("#wnetze")).to_contain_text("gespeichert")
            pg.click("#wnetze .netz >> text=Hotel Seeblick")
            expect(pg.locator("#wssid")).to_have_value("Hotel Seeblick")
            pg.fill("#wpw", "hotelpasswort")
            self.assertEqual(pg.locator("#wpw").get_attribute("type"), "password")
            pg.click("#wspeichern")
            expect(pg.locator("dialog.frage")).to_contain_text("wechselt zu „Hotel Seeblick“")
            pg.click("dialog.frage button[value=ja]")
            expect(pg.locator("#wliste")).to_contain_text("Hotel Seeblick")
            expect(pg.locator("#wpw")).to_have_value("")
            with open(os.path.join(nm, "peppa-wlan-Hotel_Seeblick.nmconnection")) as f:
                self.assertIn("psk=hotelpasswort", f.read())
            pg.click("#wliste [data-loeschen]")
            pg.click("dialog.frage button[value=ja]")
            expect(pg.locator("#wliste")).not_to_contain_text("Hotel Seeblick")
        self.assertEqual(self.fehler, [])

    def test_fernbedienung_wie_an_der_box(self):
        pg = self.pg
        pg.goto(self.url + "/#/start")
        expect(pg.locator("[data-fern=play]")).to_be_disabled()                 # keine Karte: nichts zu steuern
        self.karte.update(uid="04:11:22:33", link=PL)
        expect(pg.locator("[data-fern=play]")).to_be_enabled()
        expect(pg.locator("[data-fern=play]")).to_have_attribute("aria-label", "Pause")
        pg.click("[data-fern=play]")
        expect(pg.locator("[data-fern=play]")).to_have_attribute("aria-label", "Play")
        for b in ("vor", "zurueck", "vorspulen", "zurueckspulen", "von_vorn"):
            pg.click(f"[data-fern={b}]")
        expect(pg.locator(".toast")).to_be_visible()
        deadline = time.time() + 5
        while len(self.befehle) < 6 and time.time() < deadline:
            time.sleep(0.1)
        self.assertEqual(self.befehle, ["play", "vor", "zurueck", "vorspulen", "zurueckspulen", "von_vorn"])
        time.sleep(1.5)
        expect(pg.locator("[data-fern=play]")).to_have_attribute("aria-label", "Play")   # Box meldet jetzt Pause
        pg.click("[data-was=sparen]")                                          # Sparzustand nur nach Rückfrage
        expect(pg.locator("dialog.frage")).to_contain_text("Sparzustand")
        pg.click("dialog.frage button[value=nein]")
        pg.goto(self.url + "/#/einstellungen/zustand")
        pg.click("#aansagen")
        deadline = time.time() + 5
        while "akku" not in self.befehle and time.time() < deadline:
            time.sleep(0.1)
        self.assertEqual(self.befehle[-1], "akku")
        self.assertNotIn("sparzustand", self.befehle)
        self.assertEqual(self.fehler, [])

    def test_karte_bespielen_vom_link_bis_zum_etikett(self):
        pg = self.pg
        pg.goto(self.url + "/#/karten/neu")
        pg.fill("#link", PL + "?si=abc")                                        # Cover und Titel werden von allein gesucht
        expect(pg.locator("#pruefung .titel")).to_contain_text("Peppa Lieder 37i9")
        expect(pg.locator("#pruefung img.cover")).to_be_visible()
        expect(pg.locator("#pruefung img.etikettvorschau")).to_be_visible()
        self.assertEqual(pg.evaluate("() => new Promise(r => { const i = document.querySelector('#pruefung img.etikettvorschau'); "
                                     "const f = () => r(i.naturalWidth); i.complete ? f() : i.addEventListener('load', f); })"), 709)
        pg.click("#weiter")
        expect(pg.locator("#wtitel")).to_have_text("Lege jetzt die Karte auf das Kartenfach")
        self.karte.update(uid="04:11:22:33", link=None)                         # leere Karte kommt ins Fach
        expect(pg.locator(".erfolg h2").first).to_have_text("Fertig! Die Karte ist bespielt.")
        self.assertEqual(self.karte["link"], PL)
        with pg.expect_download() as d:
            pg.click("text=Etikett laden")
        self.assertTrue(d.value.suggested_filename.startswith("etikett-peppa-lieder"))
        expect(pg.locator(".kopf .chip-karte")).to_be_visible()                 # Cover der aufliegenden Karte in der Kopfzeile
        self.assertEqual(self.fehler, [])

    def test_belegte_karte_wird_erst_nach_rueckfrage_ueberschrieben(self):
        pg = self.pg
        self.karte.update(uid="04:AA:BB:CC", link=PL)
        pg.goto(self.url + "/#/karten/neu")
        pg.fill("#link", AL)
        expect(pg.locator("#weiter")).to_be_enabled()
        pg.click("#weiter")
        expect(pg.locator("h2", has_text="Auf dieser Karte ist schon etwas")).to_be_visible()
        self.assertEqual(self.karte["link"], PL, "ohne Bestätigung bleibt die Karte unverändert")
        pg.click("#ueber")
        expect(pg.locator(".erfolg h2").first).to_have_text("Fertig! Die Karte ist bespielt.")
        self.assertEqual(self.karte["link"], AL)

    def test_ungueltiger_link_zeigt_verstaendliche_meldung(self):
        pg = self.pg
        pg.goto(self.url + "/#/karten/neu")
        pg.fill("#link", "https://example.com/hallo")
        expect(pg.locator("#pruefung .hinweis.fehler")).to_be_visible()
        expect(pg.locator("#weiter")).to_be_disabled()

    def test_privates_cover_per_screenshot_und_titel_von_hand(self):
        """Spotify gibt bei privaten Playlists kein Cover heraus: Screenshot wählen, Ausschnitt schieben, Titel eintragen."""
        from PIL import Image
        pg = self.pg
        with mock.patch.object(cover, "suchen", return_value={"titel": None, "bild": None, "quelle": None,
                                                              "meldung": "Spotify gibt zu dieser Playlist kein Cover heraus. Das ist bei privaten Playlists normal."}):
            pg.goto(self.url + "/#/karten/neu")
            pg.fill("#link", "https://open.spotify.com/playlist/2LjheZq4975rCxs232En9j?si=3c807e&pt=d79afa")
            expect(pg.locator("#pruefung .hinweis.warn")).to_contain_text("Strg + V")
            expect(pg.locator("#pruefung .hinweis.warn")).to_contain_text("privaten Playlists")
            pg.fill("#titelfeld", "Folge 103: SOS im Bike-Park")
            pg.keyboard.press("Enter")
            expect(pg.locator("#pruefung .titel")).to_have_text("Folge 103: SOS im Bike-Park")
            breit = Image.new("RGB", (1200, 540), (30, 40, 40))                  # wie ein Screenshot der Playlist-Kopfzeile
            breit.paste(Image.new("RGB", (270, 270), (200, 80, 40)), (40, 75))
            p = io.BytesIO()
            breit.save(p, "PNG")
            pg.set_input_files("#eigenes", files=[{"name": "shot.png", "mimeType": "image/png", "buffer": p.getvalue()}])
            expect(pg.locator("dialog.blatt .zuschnitt canvas")).to_be_visible()
            r = pg.locator(".zuschnitt .rahmen")
            self.assertAlmostEqual(r.bounding_box()["width"], r.bounding_box()["height"], delta=1.5)   # Quadrat
            pg.fill("#zs-g", "50")
            pg.click("dialog.blatt button[value=ja]")
            expect(pg.locator("#pruefung img.cover")).to_be_visible()
            expect(pg.locator("#weiter")).to_be_enabled()
            uri = "spotify:playlist:2LjheZq4975rCxs232En9j"
            self.assertTrue(karten.meta_lesen(uri)["eigen"])
            self.assertEqual(Image.open(karten.cover_pfad(uri)).size[0], Image.open(karten.cover_pfad(uri)).size[1])
        self.assertEqual(self.fehler, [])

    def test_mehrere_etikettenboegen_wischen(self):
        pg = self.pg
        plaetze = (lambda sp, ze: sp * ze)(*__import__("etikett").plaetze(__import__("einstellungen").laden()["etikett"]))
        for i in range(plaetze + 2):
            karten.eintragen("04:00:00:%02X" % i, "spotify:playlist:37i9dQZF1DXcBWIGoYBM5%d" % i, jetzt=i + 1)
        pg.goto(self.url + "/#/karten")
        expect(pg.locator(".bogenseite")).to_have_count(2)
        expect(pg.locator(".punkt")).to_have_count(2)
        pg.click(".punkt[data-nr='1']")
        expect(pg.locator(".punkt.an")).to_have_attribute("data-nr", "1")
        self.assertEqual(self.fehler, [])

    def test_vorrat_filter_und_einloesen(self):
        pg = self.pg
        karten.eintragen("04:11:22:33", "spotify:album:4aawyAB9vmqN3uQ7FjRGTy", jetzt=1)
        karten.vorrat_anlegen("spotify:playlist:37i9dQZF1DXcBWIGoYBM5M", jetzt=2)
        pg.goto(self.url + "/#/karten")
        expect(pg.locator(".kachel")).to_have_count(2)
        expect(pg.locator(".kachel.vorrat")).to_have_count(1)
        pg.click(".filter[data-filter='vorrat']")
        expect(pg.locator(".kachel")).to_have_count(1)
        pg.click(".filter[data-filter='karten']")
        expect(pg.locator(".kachel.vorrat")).to_have_count(0)
        pg.click(".filter[data-filter='alle']")
        pg.locator(".kachel.vorrat").click()
        expect(pg.locator("#d-titel")).to_have_text("Etikett im Vorrat")
        pg.click("[data-a=zu]")
        karten.eintragen("04:AA:BB:CC", "spotify:playlist:37i9dQZF1DXcBWIGoYBM5M")   # Karte löst den Vorrat ein
        expect(pg.locator(".kachel.vorrat")).to_have_count(0, timeout=8000)
        self.assertEqual(self.fehler, [])

    def test_kartenliste_detail_und_etikettenbogen(self):
        pg = self.pg
        karten.eintragen("04:11:22:33", "spotify:playlist:37i9dQZF1DXcBWIGoYBM5M", jetzt=1)
        karten.eintragen("04:AA:BB:CC", "spotify:album:4aawyAB9vmqN3uQ7FjRGTy", jetzt=2)
        pg.goto(self.url + "/#/karten")
        expect(pg.locator(".kachel")).to_have_count(2)
        with pg.expect_download() as d:
            pg.click("text=Bogen laden")
        self.assertRegex(d.value.suggested_filename, r"^peppa-box-bogen-\d{4}-\d{2}-\d{2}-2-etiketten-[0-9a-f]{6}\.pdf$")
        pg.locator(".kachel").first.click()
        pg.fill("#d-name", "Gute-Nacht-Lieder")
        pg.keyboard.press("Enter")
        pg.click("[data-a=zu]")
        expect(pg.locator(".kachel .t", has_text="Gute-Nacht-Lieder")).to_be_visible()
        pg.click(".gedruckt")
        expect(pg.locator("text=Alle Etiketten sind gedruckt")).to_be_visible()
        self.assertEqual(self.fehler, [])

    def test_start_zeigt_karte_im_fach_mit_titel_und_cover(self):
        pg = self.pg
        self.karte.update(uid="04:11:22:33", link=PL)
        pg.goto(self.url + "/#/start")
        expect(pg.locator("#hero .titel")).to_contain_text("Peppa Lieder 37i9")
        expect(pg.locator("#hero img.cover")).to_be_visible()
        self.karte.update(uid="19:81:15:20", link=None)                         # Karte ohne Playlist
        expect(pg.locator("#hero .titel")).to_have_text("Diese Karte ist noch leer")
        self.karte.update(uid=None, link=None)
        expect(pg.locator("#hero .titel")).to_have_text("Keine Karte im Fach")

    def test_meldungen_und_diagnose_kopieren(self):
        """Wunsch Jan 12.11.2026: Protokoll per Knopf kopieren (im Heimnetz http: alter Weg über Textfeld)."""
        for sicher in (True, False):
            with self.subTest(sicher=sicher), \
                    mock.patch.object(peppa_web, "meldungen", return_value={"ok": True, "text": "Zeile 1\nAuto-Aus: 502"}), \
                    mock.patch.object(peppa_web, "diagnose", return_value={"ok": True, "text": "== Version ==\nabc"}):
                ctx = self.chrome.new_context(viewport={"width": 390, "height": 844})
                self.addCleanup(ctx.close)
                ctx.grant_permissions(["clipboard-read", "clipboard-write"])
                if not sicher:
                    ctx.add_init_script("Object.defineProperty(window, 'isSecureContext', {get: () => false})")
                pg = ctx.new_page()
                pg.set_default_timeout(8000)
                pg.goto(self.url + "/#/hilfe")
                pg.click("#mdetails summary")
                expect(pg.locator("#mtext")).to_contain_text("Auto-Aus: 502")
                pg.click("#mkopieren")
                expect(pg.locator(".toast")).to_contain_text("Kopiert")
                self.assertEqual(pg.evaluate("navigator.clipboard.readText()"), "Zeile 1\nAuto-Aus: 502")
                pg.click("#ddetails summary")
                expect(pg.locator("#dtext")).to_contain_text("abc")
                pg.click("#dkopieren")
                self.assertEqual(pg.evaluate("navigator.clipboard.readText()"), "== Version ==\nabc")

    def start_verbunden(self):
        self.pg.goto(self.url + "/#/start")
        expect(self.pg.locator("#ampel .ampel").first).to_be_visible()          # erste Antworten sind da

    def test_keine_verbindung_zeigt_hinweis_erst_nach_zehn_sekunden(self):
        pg = self.pg
        self.start_verbunden()
        self.ctx.set_offline(True)
        pg.wait_for_timeout(7000)
        expect(pg.locator("#banner")).to_be_hidden()
        expect(pg.locator("#banner")).to_be_visible(timeout=8000)
        expect(pg.locator("#banner")).to_contain_text("Keine Verbindung zur Box")
        self.ctx.set_offline(False)
        expect(pg.locator("#banner")).to_be_hidden(timeout=6000)

    def test_einzelne_aussetzer_zeigen_nichts(self):
        pg = self.pg
        self.start_verbunden()
        anzahl = []

        def jede_dritte_scheitert(route):
            anzahl.append(1)
            route.abort() if len(anzahl) % 3 == 0 else route.continue_()
        pg.route("**/api/**", jede_dritte_scheitert)
        for _ in range(26):                                                   # 13 s lang hinsehen
            pg.wait_for_timeout(500)
            self.assertTrue(pg.locator("#banner").is_hidden())
        self.assertGreater(len(anzahl), 6)

    def test_haengende_abfragen_werden_abgebrochen_und_gemeldet(self):
        pg = self.pg
        self.start_verbunden()
        haengt = []
        pg.route("**/api/**", lambda route: haengt.append(route.request.url))     # nie beantwortet
        expect(pg.locator("#banner")).to_be_visible(timeout=20000)
        self.assertGreaterEqual(sum("/api/karte" in u for u in haengt), 2, "nach dem Zeitlimit wird neu gefragt")
        pg.unroute("**/api/**")
        expect(pg.locator("#banner")).to_be_hidden(timeout=20000)

    def test_interner_fehler_hat_eigene_meldung(self):
        pg = self.pg
        self.start_verbunden()
        with mock.patch.object(peppa_web, "zustand", side_effect=KeyError("probe")):
            expect(pg.locator("#banner")).to_be_visible(timeout=20000)
            expect(pg.locator("#banner")).to_contain_text("meldet aber einen Fehler")
            pg.wait_for_timeout(2500)                                          # Karten-Abfrage klappt: Meldung bleibt stehen
            expect(pg.locator("#banner")).to_contain_text("meldet aber einen Fehler")
        expect(pg.locator("#banner")).to_be_hidden(timeout=8000)

    def test_verlorene_antwort_wird_wiederholt_ohne_doppelt(self):
        """05.12.2026: WLAN-Aussetzer beim Tippen. 1) Anfrage kommt nicht an, 2) Box führt aus, Antwort geht verloren.
        In beiden Fällen keine Fehlermeldung und Play/Pause genau einmal."""
        pg = self.pg
        self.karte.update(uid="04:11:22:33", link=PL)
        pg.goto(self.url + "/#/start")
        expect(pg.locator("[data-fern=play]")).to_be_enabled()
        for art in ("unterwegs", "antwort"):
            with self.subTest(art=art):
                self.befehle.clear()
                zaehler = {"n": 0}

                def weg(route, art=art):
                    zaehler["n"] += 1
                    if zaehler["n"] > 1:
                        return route.continue_()
                    if art == "antwort":
                        route.fetch()                                   # Box bekommt die Anfrage und führt sie aus …
                    route.abort("connectionreset")                      # … aber die Antwort kommt nicht an
                pg.route("**/api/fernbedienung", weg)
                pg.evaluate("document.getElementById('toasts').innerHTML = ''")   # Meldung der vorigen Runde weg
                pg.click("[data-fern=vor]")
                expect(pg.locator(".toast")).to_contain_text("Nächster Titel", timeout=8000)
                pg.unroute("**/api/fernbedienung")
                deadline = time.time() + 3
                while not self.befehle and time.time() < deadline:
                    time.sleep(0.1)
                time.sleep(1)                                           # käme noch ein zweiter, wäre er jetzt da
                self.assertEqual(self.befehle, ["vor"])
                self.assertEqual(zaehler["n"], 2)
        self.assertEqual([f for f in self.fehler if "Failed to load resource" not in f], [])

    def test_lautstaerke_steht_sofort_nach_seitenwechsel(self):
        pg = self.pg
        info = {"aktiv": "lautsprecher", "name": "Lautsprecher", "prozent": 35, "max": 100, "max_ausgang": 100,
                "ausgaben": {"lautsprecher": {"name": "Lautsprecher", "eingerichtet": True}}}
        with mock.patch.object(peppa_web, "lautstaerke_info", return_value=info):
            self.start_verbunden()
            pg.click(".leiste a >> text=Karten")
            expect(pg.locator("#inhalt h1")).to_have_text("Karten")
            pg.click(".leiste a >> text=Start")
            expect(pg.locator("#lzahl")).to_contain_text("35", timeout=500)
            self.assertEqual(pg.locator("#lregler").input_value(), "35")


if __name__ == "__main__":
    unittest.main()
