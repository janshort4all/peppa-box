#!/usr/bin/env python3
"""Tests fuer wlan_verwalten.py (WLAN-Verwaltung der Eltern-Seite) mit einem nachgebauten nmcli."""
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

ORDNER = os.path.dirname(os.path.abspath(__file__))
HELFER = os.path.join(ORDNER, "wlan_verwalten.py")

NMCLI = r"""#!/bin/sh
echo "$*" >> "$NMCLI_LOG"
case "$*" in
  *"connection show --active"*) cat "$NMCLI_AKTIV" 2> /dev/null ;;
  *"device wifi list"*) cat "$NMCLI_NETZE" ;;
  *"connection up uuid"*) case "$*" in *"$NMCLI_GEHT_NICHT"*) exit 4 ;; esac ;;
esac
exit 0
"""

HEIM = """[connection]
id=peppa-wlan
uuid=11111111-1111-1111-1111-111111111111
type=wifi
autoconnect-priority=10

[wifi]
ssid=Zuhause

[wifi-security]
key-mgmt=wpa-psk
psk=geheimzuhause
"""


class Helfer(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.nm = os.path.join(self.d, "nm")
        os.makedirs(self.nm)
        with open(os.path.join(self.nm, "peppa-wlan.nmconnection"), "w") as f:
            f.write(HEIM)
        self.nmcli = os.path.join(self.d, "nmcli")
        with open(self.nmcli, "w") as f:
            f.write(NMCLI)
        os.chmod(self.nmcli, os.stat(self.nmcli).st_mode | stat.S_IEXEC)
        self.aktiv = os.path.join(self.d, "aktiv")
        self.netze = os.path.join(self.d, "netze")
        self.log = os.path.join(self.d, "log")
        self.setze_aktiv("11111111-1111-1111-1111-111111111111", "peppa-wlan")
        with open(self.netze, "w") as f:
            f.write("Hotel Seeblick:72:WPA2:2437 MHz\nHotel Seeblick:40:WPA2:5180 MHz\n"
                    "Gast\\:Netz:55::2412 MHz\n:30:WPA2:2412 MHz\nNeu3:20:WPA3:2412 MHz\n")
        self.env = dict(os.environ, PEPPA_NM_CONNECTIONS=self.nm, PEPPA_NMCLI=self.nmcli,
                        PEPPA_WLAN_STATUS=os.path.join(self.d, "status.json"), NMCLI_AKTIV=self.aktiv,
                        NMCLI_NETZE=self.netze, NMCLI_LOG=self.log, NMCLI_GEHT_NICHT="keine",
                        PEPPA_WLAN_SELBST=HELFER)
        self.env["PATH"] = self.d + os.pathsep + self.env.get("PATH", "")
        # systemd-run nachbauen: führt den Befehl gleich aus (ohne Optionen)
        sr = os.path.join(self.d, "systemd-run")
        with open(sr, "w") as f:
            f.write('#!/bin/sh\nwhile [ "${1#--}" != "$1" ]; do [ "$1" = "--unit" ] && shift; shift; done\n'
                    f'"{sys.executable}" "$@" > /dev/null; exit 0\n')
        os.chmod(sr, 0o755)

    def tearDown(self):
        shutil.rmtree(self.d)

    def uuid_von(self, kennung):
        with open(os.path.join(self.nm, kennung + ".nmconnection")) as f:
            return [z for z in f if z.startswith("uuid=")][0].strip()[5:]

    def setze_aktiv(self, uuid, name):
        with open(self.aktiv, "w") as f:
            f.write(f"{uuid}:802-11-wireless:{name}\n" if uuid else "")

    def lauf(self, *args, eingabe=""):
        r = subprocess.run([sys.executable, HELFER, *args], input=eingabe, capture_output=True, text=True, env=self.env)
        return json.loads(r.stdout.strip().splitlines()[-1]), r

    def neu(self, ssid, pw="hotelpasswort", verbinden=False):
        return self.lauf("hinzufuegen", eingabe=json.dumps({"ssid": ssid, "passwort": pw, "verbinden": verbinden}))

    def test_liste_ohne_passwort(self):
        erg, r = self.lauf("liste")
        self.assertTrue(erg["ok"])
        self.assertEqual(erg["wlans"][0]["ssid"], "Zuhause")
        self.assertTrue(erg["wlans"][0]["heim"])
        self.assertTrue(erg["wlans"][0]["verbunden"])
        self.assertNotIn("geheim", r.stdout)
        self.assertNotIn("uuid", r.stdout)

    def test_hinzufuegen_schreibt_datei_wie_wlan_hinzufuegen(self):
        erg, r = self.neu("Hotel Seeblick")
        self.assertTrue(erg["ok"], erg)
        self.assertNotIn("hotelpasswort", r.stdout + r.stderr)
        pfad = os.path.join(self.nm, "peppa-wlan-Hotel_Seeblick.nmconnection")
        self.assertEqual(stat.S_IMODE(os.stat(pfad).st_mode), 0o600)
        inhalt = open(pfad).read()
        for zeile in ("id=peppa-wlan-Hotel_Seeblick", "ssid=Hotel Seeblick", "psk=hotelpasswort",
                      "autoconnect-priority=6", "autoconnect-retries=0", "powersave=2", "key-mgmt=wpa-psk"):
            self.assertIn(zeile, inhalt)
        self.assertIn("connection reload", open(self.log).read())
        liste = self.lauf("liste")[0]["wlans"]
        self.assertEqual([e["ssid"] for e in liste], ["Zuhause", "Hotel Seeblick"])
        # Heim-WLAN bekam "nie aufgeben" nachgetragen
        self.assertIn("autoconnect-retries=0", open(os.path.join(self.nm, "peppa-wlan.nmconnection")).read())

    def test_ersetzen_behaelt_kennung_und_prioritaet(self):
        self.neu("Hotel Seeblick")
        pfad = os.path.join(self.nm, "peppa-wlan-Hotel_Seeblick.nmconnection")
        uuid = "uuid=" + self.uuid_von("peppa-wlan-Hotel_Seeblick")
        erg, _ = self.neu("Hotel Seeblick", "anderespasswort")
        self.assertIn("aktualisiert", erg["meldung"])
        inhalt = open(pfad).read()
        self.assertIn(uuid, inhalt)
        self.assertIn("psk=anderespasswort", inhalt)

    def test_offenes_wlan_und_sonderzeichen(self):
        erg, _ = self.neu(" Café\\Gast", "")
        self.assertTrue(erg["ok"], erg)
        dateien = [f for f in os.listdir(self.nm) if f.startswith("peppa-wlan-")]
        self.assertEqual(len(dateien), 1)
        inhalt = open(os.path.join(self.nm, dateien[0])).read()
        self.assertIn("ssid=\\sCaf", inhalt)
        self.assertNotIn("wifi-security", inhalt)
        liste = self.lauf("liste")[0]["wlans"]
        self.assertIn(" Café\\Gast", [e["ssid"] for e in liste])
        self.assertTrue([e for e in liste if e["ssid"] == " Café\\Gast"][0]["offen"])

    def test_falsche_eingaben_aendern_nichts(self):
        for daten in ({"ssid": "", "passwort": "12345678"}, {"ssid": "x" * 33, "passwort": "12345678"},
                      {"ssid": "Kurz", "passwort": "1234567"}, {"ssid": "Kurz", "passwort": "x" * 64},
                      {"ssid": "Zeile\nneu", "passwort": "12345678"}, {"ssid": "Kurz", "passwort": "abc\ndefgh"},
                      {"ssid": "Zuhause", "passwort": "12345678"}, {"ssid": 5}):
            erg, _ = self.lauf("hinzufuegen", eingabe=json.dumps(daten))
            self.assertFalse(erg["ok"], daten)
        self.assertFalse(self.lauf("hinzufuegen", eingabe="kein json")[0]["ok"])
        self.assertEqual(os.listdir(self.nm), ["peppa-wlan.nmconnection"])

    def test_heim_wlan_geschuetzt(self):
        erg, _ = self.lauf("entfernen", "peppa-wlan")
        self.assertFalse(erg["ok"])
        self.assertTrue(os.path.exists(os.path.join(self.nm, "peppa-wlan.nmconnection")))

    def test_entfernen_nicht_das_aktive(self):
        self.neu("Hotel Seeblick")
        uuid = self.uuid_von("peppa-wlan-Hotel_Seeblick")
        self.setze_aktiv(uuid, "peppa-wlan-Hotel_Seeblick")
        erg, _ = self.lauf("entfernen", "peppa-wlan-Hotel_Seeblick")
        self.assertFalse(erg["ok"])
        self.assertIn("gerade verbunden", erg["meldung"])
        self.setze_aktiv("11111111-1111-1111-1111-111111111111", "peppa-wlan")
        erg, _ = self.lauf("entfernen", "peppa-wlan-Hotel_Seeblick")
        self.assertTrue(erg["ok"], erg)
        self.assertFalse(os.path.exists(os.path.join(self.nm, "peppa-wlan-Hotel_Seeblick.nmconnection")))

    def test_kennung_wird_geprueft(self):
        for k in ("../etc/passwd", "peppa-wlan-a/b", "anderes", "peppa-wlan-" + "x" * 41, ""):
            self.assertFalse(self.lauf("entfernen", k)[0]["ok"], k)
            self.assertFalse(self.lauf("verbinden", k)[0]["ok"], k)

    def test_suchen(self):
        erg, _ = self.lauf("suchen")
        self.assertTrue(erg["ok"])
        namen = [n["ssid"] for n in erg["netze"]]
        self.assertEqual(namen, ["Hotel Seeblick", "Gast:Netz", "Neu3"])     # ohne leeren Namen, ohne Doppel
        self.assertEqual(erg["netze"][0]["signal"], 72)
        self.assertTrue(erg["netze"][1]["offen"])
        self.assertTrue(erg["netze"][2]["wpa3"])

    def test_verbinden_und_wechsel_ok(self):
        erg, _ = self.neu("Hotel Seeblick", verbinden=True)
        self.assertTrue(erg["ok"], erg)
        self.assertTrue(erg["wechsel"])
        self.assertTrue(erg["zurueck"])
        log = open(self.log).read()
        self.assertIn("connection up uuid", log)
        self.assertEqual(self.lauf("status")[0]["wechsel"]["zustand"], "ok")

    def test_wechsel_scheitert_zurueck_ins_alte(self):
        self.neu("Hotel Seeblick")
        uuid = self.uuid_von("peppa-wlan-Hotel_Seeblick")
        self.env["NMCLI_GEHT_NICHT"] = uuid
        erg, _ = self.lauf("verbinden", "peppa-wlan-Hotel_Seeblick")
        self.assertTrue(erg["ok"])
        log = open(self.log).read().splitlines()
        hoch = [z for z in log if "connection up uuid" in z]
        self.assertEqual(len(hoch), 2)
        self.assertIn("11111111-1111-1111-1111-111111111111", hoch[1])     # zurück ins Heim-WLAN
        self.assertEqual(self.lauf("liste")[0]["wechsel"]["zustand"], "zurueck")

    def test_schon_verbunden(self):
        erg, _ = self.lauf("verbinden", "peppa-wlan")
        self.assertTrue(erg["ok"])
        self.assertFalse(erg["wechsel"])
        self.assertNotIn("connection up", open(self.log).read() if os.path.exists(self.log) else "")

    def test_kurz_wie_shell(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("wv", HELFER)
        wv = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(wv)
        for ssid in ("Hotel Seeblick", "Café-Gast_2", "a" * 50, "Ä"):
            erwartet = subprocess.run(["sh", "-c", "printf '%s' \"$1\" | LC_ALL=C tr -c 'A-Za-z0-9_-' '_' | cut -c 1-40", "-", ssid],
                                      capture_output=True, text=True).stdout.rstrip("\n")
            self.assertEqual(wv.kurz(ssid), erwartet, ssid)


if __name__ == "__main__":
    unittest.main()
