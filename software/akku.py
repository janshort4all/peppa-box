#!/usr/bin/env python3
"""Akkustand vom Waveshare UPS HAT (D) lesen: INA219 an I2C-Bus 1, Adresse 0x43 (laut Waveshare-Wiki).

Nur Lesen, die Einstellung des Chips wird nicht veraendert. Nur Standardbibliothek.
  Spannung: Register 0x02, Bit 15..3, 4 mV je Schritt (INA219-Datenblatt)
  Shunt-Spannung: Register 0x01, vorzeichenbehaftet, 10 uV je Schritt
Waveshare nennt positiv = Akku wird geladen. Am Geraet ist es UMGEKEHRT (gemessen 02.11. und
05.11.2026: mit Netzteil negativ, ohne Netzteil positiv, Spannung mit Netzteil 0,12 V hoeher).
Deshalb VORZEICHEN = -1.
Der Prozentwert ist nur eine grobe Schaetzung aus der Ruhespannung (Waveshare nennt nur: voll = 4,2 V).
Beim Laden liegt die Spannung hoeher als die Ruhespannung, der Wert waere zu hoch. Waehrend des
Ladens wird daher kein Prozentwert geliefert (prozent = None), nur die Richtung.

Test auf dem Pi:  python3 ~/peppa-box/software/akku.py
"""
import fcntl
import json
import os
import time
from collections import deque

BUS = "/dev/i2c-1"
ADRESSE = 0x43
I2C_SLAVE = 0x0703

# Grobe Kennlinie einer Li-Ionen-Zelle (Spannung in V -> Prozent), dazwischen linear.
KENNLINIE = [(3.00, 0), (3.30, 5), (3.50, 15), (3.65, 30), (3.75, 45), (3.85, 60),
             (3.95, 72), (4.05, 85), (4.15, 96), (4.20, 100)]
SCHWELLE_SHUNT_MV = 0.3     # darunter gilt der Strom als "kaum Strom" (ruhend/voll)
VORZEICHEN = -1             # am Geraet gemessen, siehe oben
VOLL_AB_V = 4.10            # kaum Strom bei dieser Spannung: Netzteil steckt, Akku (fast) voll


def _register(fd, reg):
    os.write(fd, bytes([reg]))
    hoch, tief = os.read(fd, 2)
    return (hoch << 8) | tief


def prozent(spannung):
    if spannung <= KENNLINIE[0][0]:
        return 0
    for (u1, p1), (u2, p2) in zip(KENNLINIE, KENNLINIE[1:]):
        if spannung <= u2:
            return round(p1 + (p2 - p1) * (spannung - u1) / (u2 - u1))
    return 100


def lesen():
    """Gibt ein dict zurueck: spannung (V), prozent (Schaetzung), shunt_mv, richtung, fehler."""
    try:
        fd = os.open(BUS, os.O_RDWR)
    except OSError as e:
        return {"fehler": f"I2C nicht verfügbar ({e.strerror})"}
    try:
        fcntl.ioctl(fd, I2C_SLAVE, ADRESSE)
        bus = _register(fd, 0x02)
        shunt = _register(fd, 0x01)
    except OSError as e:
        return {"fehler": f"Akku-Chip antwortet nicht ({e.strerror})"}
    finally:
        os.close(fd)
    return auswerten(bus, shunt)


def auswerten(bus, shunt):
    """Rohwerte der Register 0x02 und 0x01 in Anzeige-Werte umrechnen (ohne Hardware testbar)."""
    spannung = (bus >> 3) * 0.004
    if shunt >= 0x8000:
        shunt -= 0x10000
    shunt_mv = shunt * 0.01 * VORZEICHEN      # positiv = Akku wird geladen
    if shunt_mv > SCHWELLE_SHUNT_MV:
        richtung = "laedt"
    elif shunt_mv < -SCHWELLE_SHUNT_MV:
        richtung = "akku"
    else:
        # Ohne Netzteil zieht der Pi immer deutlich Strom; kaum Strom heisst also Netzteil + voll.
        richtung = "voll" if spannung >= VOLL_AB_V else "ruhend"
    return {"spannung": round(spannung, 3),
            "prozent": None if richtung == "laedt" else prozent(spannung),
            "shunt_mv": round(shunt_mv, 2), "richtung": richtung}


def ansage_name(info):
    """Welche Ansage den Akkustand beschreibt (Mond-Feld 5 s halten, Ein-Taste kurz drücken)."""
    if not info or info.get("fehler"):
        return "akku_unbekannt"
    if info.get("richtung") == "laedt":
        return "akku_laedt"
    if info.get("richtung") == "voll":
        return "akku_voll"
    p = info.get("prozent")
    if p is None:
        return "akku_unbekannt"
    return f"akku_{min(100, max(10, int(p / 10 + 0.5) * 10))}"


LERN_DATEI = os.path.join(os.path.expanduser("~/.config/peppa-box"), "akku_lernen.json")


class Ladezaehler:
    """Akkustand beim Laden durch Mitzählen der Ladung (Live-Anzeige auf der Eltern-Seite).

    Der Widerstandswert des Messwiderstands auf dem UPS HAT (D) ist nicht belegt. Deshalb wird nicht
    in mAh gezählt, sondern in Rohwerten: Shunt-Spannung (mV) mal Zeit (s) = „mVs“. Wie viele mVs
    einem Prozent entsprechen (k), lernt die Box selbst:
      - Laden: Stand vor dem Einstecken (Spannung im Akkubetrieb) bis „voll“ (= 100 %),
        k = gezählte Ladung / (100 − Startwert)
      - Entladen: ab RUHE_NACH_LADEN_S nach dem Abziehen, sobald der geglättete Spannungs-Prozentwert
        um MIN_SPANNE gefallen ist, k = abgeflossene Ladung / gefallene Prozent
    Neue Werte werden mit dem alten gemittelt; Ausreißer (mehr als Faktor 3) verworfen.
    Beim Laden: Stand = Startwert + Ladung / k, höchstens 99 % bis „voll“.
    Grob: Der Startwert kommt aus der Spannung unter Last, also einige Prozent Abweichung."""
    FENSTER_S = 120             # Glättung des Spannungs-Prozentwerts im Akkubetrieb
    START_FRISCH_S = 60         # so alt darf der letzte Akku-Wert beim Einstecken höchstens sein
    RUHE_NACH_LADEN_S = 600     # nach dem Abziehen sinkt die Spannung erst einmal von selbst
    MIN_SPANNE = 25             # Prozentpunkte, über die mindestens gelernt wird
    MAX_DT_S = 30               # Lücken zwischen Messungen (Taste gedrückt, Sparzustand) begrenzen
    STROM_FENSTER_S = 60        # Glättung des Ladestroms für die Restzeit

    def __init__(self, datei=None, log=print):
        self.datei, self.log = datei, log
        self.k = self._laden()
        self._t = None
        self._netz = None
        self._fenster = deque()     # (t, prozent) im Akkubetrieb
        self._strom = deque()       # (t, shunt_mv) beim Laden
        self.start = None
        self.q = 0.0
        self.seit = None
        self.voll = False
        self._akku_seit = None
        self._q_aus = 0.0
        self._anker = None

    def _laden(self):
        if not self.datei:
            return None
        try:
            with open(self.datei) as f:
                k = float(json.load(f).get("k"))
            return k if k > 0 else None
        except (OSError, ValueError, TypeError, AttributeError):
            return None

    def _speichern(self, quelle):
        if not self.datei:
            return
        try:
            os.makedirs(os.path.dirname(self.datei), exist_ok=True)
            tmp = self.datei + ".neu"
            with open(tmp, "w") as f:
                json.dump({"k": self.k, "quelle": quelle, "zeit": time.strftime("%Y-%m-%d %H:%M")}, f)
            os.replace(tmp, self.datei)
        except OSError as e:
            self.log(f"Akku: Gelerntes nicht gespeichert ({e.strerror}).")

    def lernen(self, k_neu, quelle):
        if not k_neu or k_neu <= 0:
            return
        if self.k and not (self.k / 3 <= k_neu <= self.k * 3):
            self.log(f"Akku: Lernwert {k_neu:.0f} aus {quelle} verworfen (bisher {self.k:.0f}).")
            return
        self.k = k_neu if not self.k else 0.5 * self.k + 0.5 * k_neu
        self.log(f"Akku: gelernt aus {quelle}, {self.k:.0f} mVs je Prozent.")
        self._speichern(quelle)

    def _geglaettet(self):
        if not self._fenster:
            return None
        return sum(p for _, p in self._fenster) / len(self._fenster)

    def messung(self, w, t):
        if not w or w.get("fehler") or w.get("richtung") is None:
            return
        dt = 0.0 if self._t is None else max(0.0, min(t - self._t, self.MAX_DT_S))
        self._t = t
        netz = w["richtung"] in ("laedt", "voll")
        shunt = w.get("shunt_mv") or 0.0
        if netz != self._netz:
            if netz:
                frisch = self._fenster and t - self._fenster[-1][0] <= self.START_FRISCH_S
                self.start = round(self._geglaettet()) if frisch else None
                self.q, self.seit, self.voll = 0.0, t, False
                self._strom.clear()
            else:
                self._akku_seit, self._q_aus, self._anker = t, 0.0, None
                self._fenster.clear()
                self.start, self.seit, self.voll = None, None, False
            self._netz = netz
            dt = 0.0
        if netz:
            self.q += shunt * dt
            self._strom.append((t, shunt))
            while self._strom and t - self._strom[0][0] > self.STROM_FENSTER_S:
                self._strom.popleft()
            if w["richtung"] == "voll" and not self.voll:
                self.voll = True
                if self.start is not None and self.start <= 100 - self.MIN_SPANNE and self.q > 0:
                    self.lernen(self.q / (100 - self.start), f"Laden ab {self.start} %")
            return
        self._q_aus += -shunt * dt
        if w.get("prozent") is None:
            return
        self._fenster.append((t, w["prozent"]))
        while self._fenster and t - self._fenster[0][0] > self.FENSTER_S:
            self._fenster.popleft()
        if (t - self._akku_seit < self.RUHE_NACH_LADEN_S
                or t - self._fenster[0][0] < self.FENSTER_S * 0.75):
            return
        p = self._geglaettet()
        if self._anker is None:
            self._anker = (p, self._q_aus)
        elif self._anker[0] - p >= self.MIN_SPANNE:
            self.lernen((self._q_aus - self._anker[1]) / (self._anker[0] - p),
                        f"Entladen {self._anker[0]:.0f}→{p:.0f} %")
            self._anker = (p, self._q_aus)

    def _stand_genau(self):
        if not self._netz:
            return None
        if self.voll:
            return 100.0
        if self.start is None or not self.k:
            return None
        return max(0.0, min(99.0, self.start + self.q / self.k))

    @property
    def status(self):
        """Nur beim Laden: stand (%) oder None, start, seit_s, rest_s (grob), gelernt."""
        if not self._netz or self.seit is None:
            return None
        s = self._stand_genau()
        rest = None
        if s is not None and s < 100 and self._strom:
            strom = sum(x for _, x in self._strom) / len(self._strom)
            if strom > SCHWELLE_SHUNT_MV:
                rest = int((100 - s) * self.k / strom)
        return {"stand": None if s is None else round(s), "start": self.start,
                "seit_s": int(self._t - self.seit), "rest_s": rest, "gelernt": bool(self.k)}


class Akkuwache:
    """Liest den Akku alle ABSTAND_S Sekunden (im Faden der Bedienung, damit sich I2C-Zugriffe und
    die Ein-Taste an SCL nicht in die Quere kommen).
      - Akkubetrieb und höchstens WARNEN_PROZENT: einmal „Mein Akku ist fast leer“ (wieder scharf
        nach dem Laden)
      - Akkubetrieb und AUS_SPANNUNG oder weniger bei AUS_MESSUNGEN Messungen in Folge: Ansage und
        sauber ausschalten, bevor das Akku-Board hart abschaltet (schützt die SD-Karte)
      - merkt den letzten Prozentwert ohne Netzteil (die Eltern-Seite zeigt ihn beim Laden an)
      - gibt jede Messung an den Ladezaehler (Prozent beim Laden, siehe dort)
    Schwellen festgelegt, nicht gemessen (Kennlinie oben: 3,50 V ≈ 15 %, 3,30 V ≈ 5 %)."""
    ABSTAND_S = 15              # Abstand der Auswertung (Warnung, Aus): bleibt, die Schwellen zählen Messungen
    ABSTAND_NETZ_S = 2          # Abstand der Messung selbst: so schnell hört man den Ton nach dem Einstecken
    NETZ_MESSUNGEN = 2          # so viele Messungen in Folge mit Netzteil, bis „Deine Box wird geladen“ kommt
    WARNEN_PROZENT = 15
    AUS_SPANNUNG = 3.30
    AUS_MESSUNGEN = 3

    def __init__(self, lesen=lesen, ansage=None, ausschalten=None, log=print, zaehler=None):
        self.lesen, self.ansage, self.ausschalten, self.log = lesen, ansage, ausschalten, log
        self.zaehler = zaehler or Ladezaehler(log=log)      # ohne Datei: lernt nur bis zum Neustart
        self.wert = None
        self.prozent_ohne_netzteil = None
        self.zeit = None
        self._naechste = 0.0
        self._gewarnt = False
        self._kritisch = 0
        self._aus = False
        self._lesen_ab = 0.0
        self._netz = None               # None = noch unbekannt, sonst: steckte das Netzteil zuletzt?
        self._netz_zaehler = 0          # Messungen in Folge, die vom bisherigen Zustand abweichen

    def tick(self, t):
        if t < self._lesen_ab:
            return
        self._lesen_ab = t + self.ABSTAND_NETZ_S
        try:
            w = self.lesen()
        except Exception as e:
            w = {"fehler": repr(e)}
        self._netzteil(w)
        try:
            self.zaehler.messung(w, t)
        except Exception as e:                  # Mitzählen darf die Wache nie stören
            self.log(f"Akku: Mitzählen fehlgeschlagen {e!r}")
        if t >= self._naechste:
            self._naechste = t + self.ABSTAND_S
            self.verarbeiten(w, t)

    def _netzteil(self, w):
        """Netzteil eingesteckt? Nur der Wechsel von Akkubetrieb auf Netzteil macht die Ansage, nicht
        der Zustand beim Start (dort läuft der Startton) und nicht das Ausstecken. Zwei Messungen in
        Folge gegen Zittern um die Schwelle."""
        if w.get("fehler") or w.get("richtung") is None:
            return
        steckt = w["richtung"] in ("laedt", "voll")
        if self._netz is None or steckt == self._netz:
            self._netz, self._netz_zaehler = steckt, 0
            return
        self._netz_zaehler += 1
        if self._netz_zaehler < self.NETZ_MESSUNGEN:
            return
        self._netz, self._netz_zaehler = steckt, 0
        if steckt:
            self.log("Netzteil eingesteckt.")
            if self.ansage:
                self.ansage("netzteil")
        else:
            self.log("Netzteil abgezogen.")

    def verarbeiten(self, w, t):
        self.zeit = t
        if w.get("fehler"):
            if self.wert is None or self.wert.get("fehler"):
                self.wert = w                       # sonst den letzten guten Wert behalten
            return
        self.wert = w
        richtung = w.get("richtung")
        if richtung in ("laedt", "voll"):
            self._gewarnt, self._kritisch = False, 0
            return
        if w.get("prozent") is not None:
            self.prozent_ohne_netzteil = w["prozent"]
        if w.get("prozent") is not None and w["prozent"] <= self.WARNEN_PROZENT and not self._gewarnt:
            self._gewarnt = True
            self.log(f"Akku schwach ({w['spannung']:.2f} V, ca. {w['prozent']} %).")
            if self.ansage:
                self.ansage("akku_schwach")
        if w.get("spannung", 9) <= self.AUS_SPANNUNG:
            self._kritisch += 1
            if self._kritisch >= self.AUS_MESSUNGEN and not self._aus and self.ausschalten:
                self._aus = True
                self.log(f"Akku leer ({w['spannung']:.2f} V): Box wird sicher ausgeschaltet.")
                self.ausschalten("Akku leer", "akku_leer")
        else:
            self._kritisch = 0

    @property
    def status(self):
        if self.wert is None:
            return None
        return dict(self.wert, prozent_ohne_netzteil=self.prozent_ohne_netzteil, laden=self.zaehler.status)


if __name__ == "__main__":
    print(lesen())
