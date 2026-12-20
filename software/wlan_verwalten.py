#!/usr/bin/python3 -I
"""WLANs der Peppa Box verwalten – Helfer fuer die Eltern-Seite (laeuft als root ueber sudo).

Root-eigene Kopie: /usr/local/lib/peppa-box/wlan_verwalten (richtet dienst_einrichten.sh ein,
die sudo-Freigabe erlaubt nur diese Kopie). Die Datei im Repository darf der Benutzer aendern,
die Kopie nicht.

  wlan_verwalten liste                 gespeicherte WLANs der Box + aktive Verbindung (JSON)
  wlan_verwalten suchen                WLANs in der Naehe (JSON)
  wlan_verwalten hinzufuegen           JSON auf stdin: {"ssid", "passwort", "verbinden"}
  wlan_verwalten entfernen KENNUNG     z. B. peppa-wlan-Hotel_Seeblick
  wlan_verwalten verbinden KENNUNG     sicherer Wechsel im Hintergrund (klappt es nicht in 45 s:
                                       zurueck ins vorige WLAN)
  wlan_verwalten wechsel UUID [ALT]    (intern, von "verbinden" ueber systemd-run gestartet)
  wlan_verwalten status                Ergebnis des letzten Wechsels (JSON)

Regeln wie wlan_hinzufuegen.sh (Steckbrief 09.11.2026): NetworkManager-Datei direkt schreiben
(kein "nmcli connection add", das legt Netplan-Dateien an → langsamer Start), 0600, nie aufgeben
(autoconnect-retries=0), WLAN-Stromsparen aus. Das Heim-WLAN (peppa-wlan) wird nie geaendert
oder geloescht. Neue WLANs aus der App bekommen Prioritaet 6 (Heim 10, Hotspots 5): Sind Hotel-
WLAN und Hotspot beide da, nimmt die Box das Hotel-WLAN (kein mobiles Datenvolumen).
Passwoerter kommen nur ueber stdin, stehen nie in der Ausgabe und nie im Protokoll.
Ausgabe immer eine JSON-Zeile: {"ok": true/false, "meldung": ..., ...}.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import uuid as uuidmod

NMDIR = os.environ.get("PEPPA_NM_CONNECTIONS", "/etc/NetworkManager/system-connections")
NMCLI = os.environ.get("PEPPA_NMCLI", "nmcli")
TROCKEN = bool(os.environ.get("PEPPA_TROCKEN"))
STATUS = os.environ.get("PEPPA_WLAN_STATUS", "/run/peppa-box-wlan-wechsel.json")
HEIM = "peppa-wlan"
PRIO_APP = 6
WECHSEL_S = 45
SELBST = os.environ.get("PEPPA_WLAN_SELBST", "/usr/local/lib/peppa-box/wlan_verwalten")


def antwort(ok, meldung="", **mehr):
    print(json.dumps(dict(ok=ok, meldung=meldung, **mehr), ensure_ascii=False))
    return 0 if ok else 1


def nmcli(*args, zeit=30):
    try:
        r = subprocess.run([NMCLI, *args], capture_output=True, text=True, timeout=zeit)
        return r.returncode, r.stdout
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""


# ---------------------------------------------------------------- Dateien

def kurz(ssid):
    """Dateiname aus dem WLAN-Namen, genau wie wlan_hinzufuegen.sh (tr -c 'A-Za-z0-9_-' '_', 40 Zeichen)."""
    return "".join(c if (c.isascii() and (c.isalnum() or c in "_-")) else "_" for c in ssid.encode().decode("latin-1"))[:40]


def maske(text):
    """Wert fuer die Keyfile-Zeile (wie maske() in wlan_hinzufuegen.sh)."""
    text = text.replace("\\", "\\\\")
    return "\\s" + text[1:] if text.startswith(" ") else text


def entmaske(text):
    if text.startswith("\\s"):
        text = " " + text[2:]
    return text.replace("\\\\", "\\")


def lesen(pfad):
    werte, teil = {}, None
    try:
        with open(pfad, encoding="utf-8", errors="replace") as f:
            for zeile in f:
                zeile = zeile.rstrip("\n")
                if zeile.startswith("["):
                    teil = zeile.strip("[]")
                elif "=" in zeile and not zeile.startswith("#"):
                    k, v = zeile.split("=", 1)
                    werte.setdefault(f"{teil}.{k}", v)
    except OSError:
        return None
    return werte


def gespeichert():
    """Alle WLAN-Dateien der Box: Liste von dicts (ohne Passwort)."""
    erg = []
    try:
        namen = sorted(os.listdir(NMDIR))
    except OSError:
        return erg
    for name in namen:
        if not (name.startswith(HEIM) and name.endswith(".nmconnection")):
            continue
        w = lesen(os.path.join(NMDIR, name))
        if not w:
            continue
        kennung = name[:-len(".nmconnection")]
        try:
            prio = int(w.get("connection.autoconnect-priority", "0"))
        except ValueError:
            prio = 0
        erg.append({"kennung": kennung, "ssid": entmaske(w.get("wifi.ssid", "")), "uuid": w.get("connection.uuid", ""),
                    "prioritaet": prio, "heim": kennung == HEIM,
                    "offen": "wifi-security.key-mgmt" not in w})
    erg.sort(key=lambda e: (-e["prioritaet"], e["ssid"].lower()))
    return erg


def aktiv():
    """Aktive WLAN-Verbindung: {uuid, name} oder None."""
    code, aus = nmcli("-t", "-f", "UUID,TYPE,NAME", "connection", "show", "--active", zeit=10)
    if code != 0:
        return None
    for zeile in aus.splitlines():
        teile = teile_lesen(zeile)
        if len(teile) >= 3 and teile[1] == "802-11-wireless":
            return {"uuid": teile[0], "name": teile[2]}
    return None


def teile_lesen(zeile):
    """nmcli -t trennt mit ':' und schreibt ':' im Wert als '\\:'."""
    teile, jetzt, i = [], "", 0
    while i < len(zeile):
        c = zeile[i]
        if c == "\\" and i + 1 < len(zeile):
            jetzt += zeile[i + 1]
            i += 2
            continue
        if c == ":":
            teile.append(jetzt)
            jetzt = ""
        else:
            jetzt += c
        i += 1
    teile.append(jetzt)
    return teile


def neu_laden():
    if not TROCKEN:
        nmcli("connection", "reload", zeit=20)


def nie_aufgeben():
    """Alle WLAN-Dateien der Box: autoconnect-retries=0 ergaenzen (wie wlan_hinzufuegen.sh)."""
    for e in gespeichert():
        pfad = os.path.join(NMDIR, e["kennung"] + ".nmconnection")
        try:
            with open(pfad) as f:
                zeilen = f.read().split("\n")
        except OSError:
            continue
        if any(z.startswith("autoconnect-retries=") for z in zeilen):
            continue
        neu = []
        for z in zeilen:
            neu.append(z)
            if z.startswith("autoconnect-priority="):
                neu.append("autoconnect-retries=0")
        schreiben(pfad, "\n".join(neu))


def schreiben(pfad, inhalt):
    os.makedirs(NMDIR, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=NMDIR, prefix=".peppa-", suffix=".tmp")
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(inhalt)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, pfad)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


# ---------------------------------------------------------------- Befehle

def cmd_liste():
    a = aktiv()
    wlans = gespeichert()
    for e in wlans:
        e["verbunden"] = bool(a and a["uuid"] == e["uuid"])
    fremd = None
    if a and not any(e["verbunden"] for e in wlans):
        fremd = a["name"]                       # z. B. alte Netplan-Verbindung
    for e in wlans:
        e.pop("uuid", None)
    return antwort(True, wlans=wlans, fremd_verbunden=fremd, wechsel=status_lesen())


def cmd_suchen():
    code, aus = nmcli("-t", "-f", "SSID,SIGNAL,SECURITY,FREQ", "device", "wifi", "list", "--rescan", "yes", zeit=30)
    if code != 0:       # "Scanning not allowed" direkt nach einer Suche: vorhandene Liste nehmen
        code, aus = nmcli("-t", "-f", "SSID,SIGNAL,SECURITY,FREQ", "device", "wifi", "list", "--rescan", "no", zeit=15)
    if code != 0:
        return antwort(False, "Die Box konnte nicht nach WLANs suchen.")
    netze = {}
    for zeile in aus.splitlines():
        t = teile_lesen(zeile)
        if len(t) < 4 or not t[0]:
            continue
        try:
            signal = int(t[1])
        except ValueError:
            signal = 0
        frei = t[2].strip() in ("", "--")
        ghz5 = t[3].strip().startswith("5") or t[3].strip().startswith("6")
        alt = netze.get(t[0])
        if alt is None or signal > alt["signal"]:
            netze[t[0]] = {"ssid": t[0], "signal": signal, "offen": frei, "nur_5ghz": ghz5,
                           "wpa3": "WPA3" in t[2] and "WPA2" not in t[2]}
        elif not ghz5:
            alt["nur_5ghz"] = False
    return antwort(True, netze=sorted(netze.values(), key=lambda n: -n["signal"]))


def cmd_hinzufuegen(daten):
    ssid = daten.get("ssid") if isinstance(daten.get("ssid"), str) else ""
    pw = daten.get("passwort") if isinstance(daten.get("passwort"), str) else ""
    if not ssid or len(ssid.encode()) > 32:
        return antwort(False, "Der WLAN-Name muss 1 bis 32 Zeichen lang sein.")
    if any(ord(c) < 32 or ord(c) == 127 for c in ssid + pw):
        return antwort(False, "Name oder Passwort enthält ein unzulässiges Zeichen.")
    if pw and not (8 <= len(pw.encode()) <= 63):
        return antwort(False, "Das Passwort muss 8 bis 63 Zeichen lang sein (oder leer bei einem offenen WLAN).")
    if re.fullmatch(r"[0-9;]+", ssid) and ";" in ssid:
        return antwort(False, "Dieser WLAN-Name lässt sich nicht speichern.")
    vorhanden = gespeichert()
    for e in vorhanden:
        if e["heim"] and e["ssid"] == ssid:
            return antwort(False, f"„{ssid}“ ist das Heim-WLAN der Box. Das bleibt, wie es ist.")
    kennung = f"{HEIM}-{kurz(ssid)}"
    pfad = os.path.join(NMDIR, kennung + ".nmconnection")
    alt = lesen(pfad)
    if alt and entmaske(alt.get("wifi.ssid", "")) != ssid:
        return antwort(False, f"Ein ähnlich geschriebenes WLAN („{entmaske(alt.get('wifi.ssid', ''))}“) ist schon "
                              "eingetragen. Bitte das zuerst löschen.")
    uuid = (alt or {}).get("connection.uuid") or str(uuidmod.uuid4())
    prio = (alt or {}).get("connection.autoconnect-priority") or str(PRIO_APP)
    sicherheit = (f"\n[wifi-security]\nkey-mgmt=wpa-psk\npsk={maske(pw)}\n" if pw else "")
    inhalt = (f"# Peppa Box (erzeugt von der Eltern-Seite, wlan_verwalten): weiteres WLAN\n"
              f"[connection]\nid={kennung}\nuuid={uuid}\ntype=wifi\nautoconnect=true\n"
              f"autoconnect-priority={prio}\nautoconnect-retries=0\n\n"
              f"[wifi]\nmode=infrastructure\nssid={maske(ssid)}\npowersave=2\n{sicherheit}\n"
              f"[ipv4]\nmethod=auto\n\n[ipv6]\nmethod=auto\naddr-gen-mode=default\n\n[proxy]\n")
    pw = ""
    schreiben(pfad, inhalt)
    inhalt = ""
    nie_aufgeben()
    neu_laden()
    text = f"„{ssid}“ {'aktualisiert' if alt else 'gespeichert'}."
    if daten.get("verbinden"):
        return verbinden(kennung, text)
    return antwort(True, text, kennung=kennung)


def finden(kennung):
    for e in gespeichert():
        if e["kennung"] == kennung:
            return e
    return None


def cmd_entfernen(kennung):
    e = finden(kennung)
    if not e:
        return antwort(False, "Dieses WLAN ist nicht (mehr) eingetragen.")
    if e["heim"]:
        return antwort(False, "Das Heim-WLAN der Box lässt sich hier nicht löschen.")
    a = aktiv()
    if a and a["uuid"] == e["uuid"]:
        return antwort(False, f"Mit „{e['ssid']}“ ist die Box gerade verbunden. Erst mit einem anderen WLAN verbinden, "
                              "dann löschen (sonst wäre sie danach nicht mehr erreichbar).")
    try:
        os.unlink(os.path.join(NMDIR, kennung + ".nmconnection"))
    except OSError:
        return antwort(False, "Löschen hat nicht geklappt.")
    neu_laden()
    return antwort(True, f"„{e['ssid']}“ gelöscht.")


def verbinden(kennung, vorher=""):
    e = finden(kennung)
    if not e or not e["uuid"]:
        return antwort(False, "Dieses WLAN ist nicht eingetragen.")
    a = aktiv()
    if a and a["uuid"] == e["uuid"]:
        return antwort(True, (vorher + " " if vorher else "") + f"Die Box ist schon mit „{e['ssid']}“ verbunden.",
                       kennung=kennung, wechsel=False)
    if not TROCKEN:
        status_schreiben({"zustand": "laeuft", "ssid": e["ssid"], "zeit": time.time()})
        args = ["systemd-run", "--no-block", "--collect", "--quiet", "--unit", f"peppa-wlan-wechsel-{int(time.time() * 1000)}",
                SELBST, "wechsel", e["uuid"]] + ([a["uuid"]] if a else [])
        try:
            r = subprocess.run(args, capture_output=True, text=True, timeout=15)
            if r.returncode != 0:
                status_schreiben({"zustand": "fehler", "ssid": e["ssid"], "zeit": time.time()})
                return antwort(False, (vorher + " " if vorher else "") + "Der Wechsel ließ sich nicht starten.")
        except (OSError, subprocess.TimeoutExpired):
            return antwort(False, (vorher + " " if vorher else "") + "Der Wechsel ließ sich nicht starten.")
    return antwort(True, (vorher + " " if vorher else "") + f"Die Box wechselt jetzt zu „{e['ssid']}“.",
                   kennung=kennung, wechsel=True, ssid=e["ssid"], frist_s=WECHSEL_S, zurueck=bool(a))


def cmd_wechsel(neu, alt=None):
    """Im Hintergrund (systemd-run): neues WLAN, sonst zurück ins alte."""
    ssid = next((e["ssid"] for e in gespeichert() if e["uuid"] == neu), "?")
    code, _ = nmcli("--wait", str(WECHSEL_S), "connection", "up", "uuid", neu, zeit=WECHSEL_S + 15)
    if code == 0:
        print(f"WLAN gewechselt zu {ssid}.")
        status_schreiben({"zustand": "ok", "ssid": ssid, "zeit": time.time()})
        return 0
    print(f"WLAN {ssid}: Verbindung fehlgeschlagen.")
    if alt:
        code2, _ = nmcli("--wait", str(WECHSEL_S), "connection", "up", "uuid", alt, zeit=WECHSEL_S + 15)
        print("Zurück ins vorige WLAN." if code2 == 0 else "Auch das vorige WLAN ging nicht; die Box sucht selbst weiter.")
    status_schreiben({"zustand": "zurueck" if alt else "fehler", "ssid": ssid, "zeit": time.time()})
    return 1


def status_schreiben(w):
    try:
        with open(STATUS + ".neu", "w") as f:
            json.dump(w, f, ensure_ascii=False)
        os.chmod(STATUS + ".neu", 0o644)
        os.replace(STATUS + ".neu", STATUS)
    except OSError:
        pass


def status_lesen():
    try:
        with open(STATUS) as f:
            w = json.load(f)
        return w if time.time() - w.get("zeit", 0) < 3600 else None
    except (OSError, ValueError, AttributeError):
        return None


def main(argv):
    if not argv:
        return antwort(False, "Befehl fehlt.")
    befehl, rest = argv[0], argv[1:]
    if befehl == "liste":
        return cmd_liste()
    if befehl == "suchen":
        return cmd_suchen()
    if befehl == "status":
        return antwort(True, wechsel=status_lesen())
    if befehl == "hinzufuegen":
        try:
            daten = json.loads(sys.stdin.read(4096) or "{}")
        except ValueError:
            return antwort(False, "Ungültige Eingabe.")
        if not isinstance(daten, dict):
            return antwort(False, "Ungültige Eingabe.")
        return cmd_hinzufuegen(daten)
    if befehl in ("entfernen", "verbinden") and len(rest) == 1 and re.fullmatch(r"peppa-wlan(-[A-Za-z0-9_-]{1,40})?", rest[0]):
        return cmd_entfernen(rest[0]) if befehl == "entfernen" else verbinden(rest[0])
    if befehl == "wechsel" and 1 <= len(rest) <= 2 and all(re.fullmatch(r"[0-9a-fA-F-]{36}", x) for x in rest):
        return cmd_wechsel(*rest)
    return antwort(False, "Unbekannter Befehl.")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
