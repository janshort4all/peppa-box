"""Tests des Verbindungstests zu den Spotify-Servern (Diagnose, Befund 03.12.2026). Ohne Netz.
Aufruf: cd software && python3 -m unittest -v test_spotify_netz
"""
import socket
import unittest

import spotify_netz

V6 = (socket.AF_INET6, socket.SOCK_STREAM, 6, "", ("2600:1901::1", 4070, 0, 0))
V4 = (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("35.186.224.1", 4070))


def apr():
    return {"accesspoint": ["ap-gew4.spotify.com:4070", "ap-gew1.spotify.com:443", "ap-a:80", "ap-b:80"],
            "dealer": ["gew4-dealer.spotify.com:443", "x:1"], "spclient": ["gew4-spclient.spotify.com:443"]}


class Bericht(unittest.TestCase):
    def test_erste_adresse_ipv6_tot_wird_gemeldet(self):
        gefragt = []

        def gai(host, port, fam, typ):
            gefragt.append((host, port))
            return [V6, V6, V4]                       # doppelte Adresse nur einmal prüfen

        def verb(fam, addr, zeit):
            return (False, zeit, "keine Antwort") if fam == socket.AF_INET6 else (True, 0.02, "")

        text = spotify_netz.bericht(holen=apr, getaddrinfo=gai, verbinden=verb, zeitlimit=5)
        self.assertIn("ap-gew4.spotify.com:4070 (Zugangspunkt)", text)
        self.assertIn("1. IPv6 2600:1901::1: gescheitert nach 5.0 s (keine Antwort)", text)
        self.assertIn("2. IPv4 35.186.224.1: ok in 20 ms", text)
        self.assertNotIn("3. ", text)
        self.assertIn("Auffällig", text)
        # 3 Zugangspunkte, 1 Dealer, 1 Spclient, Web-API
        self.assertEqual(len(gefragt), 6)
        self.assertIn(("api.spotify.com", 443), gefragt)

    def test_alles_gut(self):
        text = spotify_netz.bericht(holen=apr, getaddrinfo=lambda *a: [V4],
                                    verbinden=lambda f, a, z: (True, 0.03, ""))
        self.assertIn("Keine Adresse, die zuerst kommt und nicht antwortet.", text)
        self.assertNotIn("Auffällig", text)

    def test_apresolve_weg_rueckfall(self):
        def kaputt():
            raise OSError("kein Netz")
        text = spotify_netz.bericht(holen=kaputt, getaddrinfo=lambda *a: [V4],
                                    verbinden=lambda f, a, z: (True, 0.03, ""))
        self.assertIn("Rückfall-Server", text)
        self.assertIn("ap.spotify.com:443", text)

    def test_name_nicht_aufloesbar_haelt_den_rest_nicht_auf(self):
        def gai(host, port, fam, typ):
            if host.startswith("ap-gew4"):
                raise socket.gaierror(-3, "Temporary failure in name resolution")
            return [V4]
        text = spotify_netz.bericht(holen=apr, getaddrinfo=gai, verbinden=lambda f, a, z: (True, 0.01, ""))
        self.assertIn("Name nicht auflösbar", text)
        self.assertIn("api.spotify.com:443 (Web-API (Player)):\n  1. IPv4 35.186.224.1: ok", text)

    def test_verbinden_echt_lokal(self):
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.bind(("127.0.0.1", 0))
        srv.listen(1)
        adresse = srv.getsockname()
        try:
            ok, dauer, fehler = spotify_netz.verbinden(socket.AF_INET, adresse, 2)
            self.assertTrue(ok)
        finally:
            srv.close()
        ok, dauer, fehler = spotify_netz.verbinden(socket.AF_INET, adresse, 2)
        self.assertFalse(ok)                           # geschlossen: abgewiesen
        self.assertTrue(fehler)


if __name__ == "__main__":
    unittest.main()
