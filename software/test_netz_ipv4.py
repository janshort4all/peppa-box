"""Tests IPv4 vor IPv6 (Befund 03.12.2026). Ohne Netz.
Aufruf: cd software && python3 -m unittest -v test_netz_ipv4
"""
import os
import socket
import subprocess
import tempfile
import unittest
from unittest import mock

import netz_ipv4

V6 = (socket.AF_INET6, socket.SOCK_STREAM, 6, "", ("2600:1901:1:7c5::", 443, 0, 0))
V6B = (socket.AF_INET6, socket.SOCK_STREAM, 6, "", ("2600:1901:1:7c6::", 443, 0, 0))
V4 = (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("35.186.224.24", 443))
V4B = (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("35.186.224.25", 443))
ORDNER = os.path.dirname(os.path.abspath(__file__))


class Reihenfolge(unittest.TestCase):
    def test_ipv4_zuerst_ipv6_bleibt_als_rueckfall(self):
        with mock.patch.object(netz_ipv4, "ORIGINAL", lambda *a, **k: [V6, V4, V6B, V4B]):
            self.assertEqual(netz_ipv4.ipv4_zuerst("api.spotify.com", 443), [V4, V4B, V6, V6B])

    def test_nur_ipv6_bleibt(self):
        with mock.patch.object(netz_ipv4, "ORIGINAL", lambda *a, **k: [V6]):
            self.assertEqual(netz_ipv4.ipv4_zuerst("x", 1), [V6])

    def test_spotify_schaltet_es_ein_und_urllib_nutzt_es(self):
        import spotify  # noqa: F401  (schaltet beim Import ein)
        self.assertIs(socket.getaddrinfo, netz_ipv4.ipv4_zuerst)
        gefragt = []

        def original(*a, **k):
            gefragt.append(a[0])
            return [V6, V4]
        with mock.patch.object(netz_ipv4, "ORIGINAL", original), \
                mock.patch("socket.socket.connect", side_effect=OSError("kein Netz im Test")) as verbinden:
            with self.assertRaises(OSError):
                socket.create_connection(("api.spotify.com", 443), timeout=1)
        self.assertEqual(gefragt, ["api.spotify.com"])
        self.assertEqual(verbinden.call_args_list[0].args[0][0], "35.186.224.24")     # IPv4 zuerst probiert

    def test_diagnose_zeigt_die_reihenfolge_des_systems(self):
        import spotify_netz
        self.assertIs(spotify_netz.ziel_pruefen.__defaults__[0], netz_ipv4.ORIGINAL)


class GaiConf(unittest.TestCase):
    def pruefe(self, text):
        with tempfile.NamedTemporaryFile("w", delete=False) as f:
            f.write(text)
        self.addCleanup(os.remove, f.name)
        return netz_ipv4.gai_ipv4_zuerst(f.name)

    def test_erkennung(self):
        self.assertFalse(self.pruefe("#precedence ::ffff:0:0/96  100\n#precedence ::ffff:0:0/96  10\n"))
        self.assertTrue(self.pruefe("# peppa-box\nprecedence ::ffff:0:0/96  100\n"))
        self.assertFalse(self.pruefe("precedence ::ffff:0:0/96  10\n"))           # Standardwert: IPv6 zuerst
        self.assertFalse(netz_ipv4.gai_ipv4_zuerst("/gibt/es/nicht"))

    def test_einrichtung_traegt_einmal_ein(self):
        """Den Block aus dienst_einrichten.sh mit einer eigenen gai.conf ausführen (ohne sudo), zweimal."""
        with open(os.path.join(ORDNER, "dienst_einrichten.sh")) as f:
            text = f.read()
        anfang = text.index("if ! grep -Eq '^[[:space:]]*precedence")
        ende = text.index("\nfi\n", anfang) + 4
        block = text[anfang:ende]
        with tempfile.TemporaryDirectory() as d:
            conf = os.path.join(d, "gai.conf")
            with open(conf, "w") as f:
                f.write("#precedence ::ffff:0:0/96  100\n")
            block = block.replace("/etc/gai.conf", conf).replace("sudo ", "")
            block = block.replace("systemctl try-restart raspotify", "true")
            for _ in range(2):
                r = subprocess.run(["sh", "-c", block], capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr)
            with open(conf) as f:
                inhalt = f.read()
            self.assertEqual(inhalt.count("\nprecedence ::ffff:0:0/96  100\n"), 1)
            self.assertTrue(netz_ipv4.gai_ipv4_zuerst(conf))


if __name__ == "__main__":
    unittest.main()
