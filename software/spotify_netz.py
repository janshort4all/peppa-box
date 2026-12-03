#!/usr/bin/env python3
"""Verbindungstest zu den Spotify-Servern, für die Diagnose der Eltern-Seite (nur lesen, ändert nichts).

Anlass (Befund 03.12.2026): Nach jedem Start von Raspotify dauerte es gut 2 min, bis Spotify die Box kannte
(2:17, ca. 2:07). Das passt zur Wartezeit von Linux, bis ein Verbindungsversuch zu einer Adresse aufgegeben
wird, die nicht antwortet (6 Wiederholungen des Verbindungsaufbaus, zusammen ca. 127 s). Vermutung, nicht
belegt: librespot probiert die Adressen eines Spotify-Servers der Reihe nach, und die erste antwortet nicht
(z. B. IPv6). Dieser Test zeigt für die Server, die librespot nutzt, jede Adresse in der Reihenfolge des
Systems mit Ergebnis und Dauer.

Woher die Server kommen: apresolve.spotify.com (wie librespot), sonst feste Rückfall-Adressen.
Von Hand: python3 ~/peppa-box/software/spotify_netz.py
"""
import concurrent.futures
import json
import socket
import time
import urllib.request

import netz_ipv4

APRESOLVE = "https://apresolve.spotify.com/?type=accesspoint&type=dealer&type=spclient"
RUECKFALL = ["ap.spotify.com:443", "ap-gew4.spotify.com:4070"]
WEB_API = "api.spotify.com:443"          # die Web-API, mit der der Player die Box sucht (zum Vergleich)
ZEITLIMIT_S = 5.0                         # je Verbindungsversuch (Linux selbst wartet ca. 127 s)
AP_ANZAHL = 3


def apresolve_holen(zeitlimit=8.0):
    """{"accesspoint": [...], "dealer": [...], "spclient": [...]} von Spotify."""
    with urllib.request.urlopen(APRESOLVE, timeout=zeitlimit) as r:
        return json.loads(r.read().decode("utf-8"))


def verbinden(familie, adresse, zeitlimit):
    """TCP-Verbindung aufbauen und sofort schließen. Gibt (ok, Dauer in s, Fehlertext) zurück."""
    beginn = time.monotonic()
    s = socket.socket(familie, socket.SOCK_STREAM)
    s.settimeout(zeitlimit)
    try:
        s.connect(adresse)
        return True, time.monotonic() - beginn, ""
    except socket.timeout:
        return False, time.monotonic() - beginn, "keine Antwort"
    except OSError as e:
        return False, time.monotonic() - beginn, e.strerror or repr(e)
    finally:
        s.close()


def ziele(apr):
    """Host:Port-Liste mit Herkunft: die ersten Zugangspunkte, Dealer, Spclient, dazu die Web-API."""
    aus = [(z, "Zugangspunkt") for z in (apr.get("accesspoint") or [])[:AP_ANZAHL]]
    aus += [(z, "Dealer") for z in (apr.get("dealer") or [])[:1]]
    aus += [(z, "Spclient") for z in (apr.get("spclient") or [])[:1]]
    aus.append((WEB_API, "Web-API (Player)"))
    return aus


def _host_port(ziel):
    host, _, port = ziel.rpartition(":")
    return host, int(port)


def ziel_pruefen(ziel, getaddrinfo=netz_ipv4.ORIGINAL, verbinden=verbinden, zeitlimit=ZEITLIMIT_S):
    """Alle Adressen eines Servers in der Reihenfolge des Systems: [(Familie, IP, ok, Dauer, Fehler)]."""
    host, port = _host_port(ziel)
    gesehen, adressen = set(), []
    for fam, _typ, _proto, _name, addr in getaddrinfo(host, port, socket.AF_UNSPEC, socket.SOCK_STREAM):
        if addr[0] in gesehen:
            continue
        gesehen.add(addr[0])
        adressen.append((fam, addr))
    ergebnis = []
    for fam, addr in adressen:
        ok, dauer, fehler = verbinden(fam, addr, zeitlimit)
        ergebnis.append(("IPv6" if fam == socket.AF_INET6 else "IPv4", addr[0], ok, dauer, fehler))
    return ergebnis


def bericht(holen=apresolve_holen, getaddrinfo=netz_ipv4.ORIGINAL, verbinden=verbinden,
            zeitlimit=ZEITLIMIT_S):
    """Text für die Diagnose."""
    zeilen = []
    try:
        liste = ziele(holen())
        zeilen.append("Server laut apresolve.spotify.com (wie librespot), Adressen in der Reihenfolge des Systems:")
    except Exception as e:
        liste = [(z, "Rückfall") for z in RUECKFALL] + [(WEB_API, "Web-API (Player)")]
        zeilen.append(f"apresolve.spotify.com nicht erreichbar ({e!r}), Rückfall-Server:")

    def eins(eintrag):
        ziel, art = eintrag
        try:
            return eintrag, ziel_pruefen(ziel, getaddrinfo, verbinden, zeitlimit), None
        except Exception as e:
            return eintrag, [], e

    with concurrent.futures.ThreadPoolExecutor(max_workers=len(liste)) as pool:
        ergebnisse = list(pool.map(eins, liste))
    erste_scheitert = []
    for (ziel, art), adressen, fehler in ergebnisse:
        zeilen.append(f"{ziel} ({art}):")
        if fehler is not None:
            zeilen.append(f"  Name nicht auflösbar: {fehler!r}")
            continue
        for nr, (fam, ip, ok, dauer, text) in enumerate(adressen, 1):
            zeilen.append(f"  {nr}. {fam} {ip}: " + (f"ok in {dauer * 1000:.0f} ms" if ok
                                                       else f"gescheitert nach {dauer:.1f} s ({text})"))
        if adressen and not adressen[0][2] and any(a[2] for a in adressen[1:]):
            erste_scheitert.append(f"{ziel} (zuerst {adressen[0][0]})")
    if erste_scheitert:
        zeilen.append("Auffällig: Bei " + ", ".join(erste_scheitert) + " antwortet die erste Adresse nicht, eine "
                      "spätere schon. Wer die Adressen der Reihe nach probiert, wartet dort jeweils bis zum "
                      "Zeitlimit des Systems (ca. 2 min).")
    else:
        zeilen.append("Keine Adresse, die zuerst kommt und nicht antwortet.")
    return "\n".join(zeilen)


if __name__ == "__main__":
    print(bericht())
