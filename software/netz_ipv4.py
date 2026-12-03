"""IPv4 vor IPv6 für die Programme der Box (Player, Eltern-Seite). Nur Standardbibliothek.

Befund 03.12.2026 (Diagnose „Spotify-Server erreichbar“): Die Box hat eine IPv6-Adresse und einen IPv6-Weg, aber
die IPv6-Adressen der Spotify-Server antworten nicht (gew4-dealer, gew4-spclient, api.spotify.com: nach 5 s keine
Antwort; IPv4 in 22–30 ms). Das System nennt IPv6 zuerst. Folgen:
  - Player: Jede Anfrage an die Web-API öffnet eine neue Verbindung, wartet erst ZEITLIMIT (8 s) auf IPv6, dann
    IPv4. Jeder Befehl (Pause, Weiter, Gerät suchen) kam dadurch ca. 8 s zu spät.
  - Raspotify/librespot: Die Steuerverbindung (Dealer) wartet bis zum Zeitlimit des Systems (ca. 127 s), darum
    kannte Spotify die Box erst gut 2 min nach jedem Start. Das behebt /etc/gai.conf (dienst_einrichten.sh).

einschalten() sortiert die Ergebnisse der Namensauflösung in diesem Prozess: IPv4 zuerst, IPv6 bleibt als
Rückfall. ORIGINAL ist die unveränderte Auflösung (für die Diagnose, die die Reihenfolge des Systems zeigt).
"""
import socket

ORIGINAL = socket.getaddrinfo


def ipv4_zuerst(*args, **kwargs):
    ergebnis = ORIGINAL(*args, **kwargs)
    return sorted(ergebnis, key=lambda e: 0 if e[0] == socket.AF_INET else 1)     # stabil: sonst wie vom System


def einschalten():
    """socket.getaddrinfo im ganzen Prozess ersetzen (auch urllib nutzt es über socket.create_connection)."""
    socket.getaddrinfo = ipv4_zuerst


GAI_CONF = "/etc/gai.conf"


def gai_ipv4_zuerst(pfad=GAI_CONF):
    """Ist in /etc/gai.conf IPv4 vor IPv6 eingestellt (gilt für alle Programme, auch Raspotify)?"""
    try:
        with open(pfad) as f:
            for zeile in f:
                teile = zeile.split("#", 1)[0].split()
                if len(teile) == 3 and teile[0] == "precedence" and teile[1] == "::ffff:0:0/96" and int(teile[2]) >= 50:
                    return True
    except (OSError, ValueError):
        pass
    return False
