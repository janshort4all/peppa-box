"""Peppa Box – Halterung fürs Auto (Rückenschale), Druckmodell.

Ein Teil aus PETG, einfarbig, ohne Schrauben, nichts wird an der Box befestigt.
Koordinaten wie die Box (model.py): x links→rechts, y vorne(0)→hinten, z hoch, z = 0 Standfläche der Box.

Halt der Box nur über die Form:
  Boden (unten), Rückwand und Eckumgriffe hinten (hinten/seitlich), Seitenränder (seitlich),
  Lippe über der hinteren Oberkante (oben hinten), Nase der Federzunge vorne (vorne, 6 mm hohe senkrechte Fläche).
  Kippen nach vorn verlangt, dass die Box vorne über die Nase steigt – das verhindert die Lippe hinten.
Rastung: Die Nase trägt innen eine 45°-Spitze, die in die Fuge vorn unten an der Box greift (Fase der Boden-Oberkante,
  darüber die waagerechte Korpus-Unterkante). Drückt die Box nach vorn, schiebt die Fase die Spitze nach oben: Die Nase
  kann unter Last nicht absinken (sie müsste dafür die Box zurückschieben). Ohne Spitze würde die Last 6–7 mm über der
  Zungenachse die Zunge nach unten biegen, lange bevor der Querriegel anliegt.
Einsetzen: Box auf Bodenhöhe von vorn bis an die Rückwand einschieben, sie drückt die Zunge über die Rampe nach unten,
  die Zunge schnappt vor der Box hoch.
Herausnehmen: Box mit den Fingern 1 mm nach hinten drücken (löst die Spitze aus der Fuge), Nase mit dem Daumen ganz nach
  unten drücken, Box nach vorn ziehen. Die Schale muss dabei hängen (die Zunge federt nach unten).
Gurtband (25 mm): beide Enden doppelt umgeschlagen in je einer Gurttasche hinten oben, je zwei Schrauben 3 × 16 quer;
  oben läuft das Band einmal vor den Kopfstützenstangen entlang.

Ausgaben (v4/out):
  17_halterung_auto_PETG.stl                  Druckteil, Druckausrichtung = Einbaulage (Boden auf der Platte)
  17f_modifier_halterung_FUZZY_aussenhaut.stl  Modifier „Fuzzy Skin: Kontur“ nur auf den Sichtflächen außen
"""
import math, os, sys
import numpy as np
from manifold3d import Manifold, CrossSection, JoinType

HERE = os.path.dirname(os.path.abspath(__file__))
import model as M
from model import rr, slab, box, cyl_x, cyl_y, cyl_z, ext_yz, ext_xz

W, HB, R = M.W, M.HB, M.R
Y_MUND = M.W - M.WALL - M.USBC["spalt"]          # Buchsenmund in der Box = Stirnfläche des Steckers

HP = {}


def hp(name, v, s, q=""):
    HP[name] = dict(v=v, s=s, q=q)
    return v


# ------------------------------------------------------------------------------------------------
# Parameter
# ------------------------------------------------------------------------------------------------
SP = hp("SP", 0.8, "festgelegt", "Luft Box ↔ Schale seitlich und hinten je Seite (Fuzzy Skin der Box ±0,25 + Drucktoleranz)")
SP_OBEN = hp("SP_OBEN", 0.6, "vorläufig", "Luft Oberkante Box ↔ Lippe. Box-Höhe laut Modell 140,0 – an der echten Box hinten links/rechts messen")
WAND = hp("WAND", 3.5, "festgelegt", "Wandstärke Rückwand, Eckumgriffe, Seitenränder")
BODEN = hp("BODEN", 5.0, "festgelegt", "Bodenstärke")
RAND_H = hp("RAND_H", 8.0, "festgelegt", "Seitenränder über der Standfläche (Klinke z 24, Mutter Ø 8: Unterkante 20)")
Y_WRAP = hp("Y_WRAP", 116.0, "vorläufig", "Eckumgriffe hinten beginnen bei y (Box: gerade Seite bis y 124). Riemenpunkt links y 104, z 118 – Kopf/Riemen 12 mm Abstand; offen, ob der Riemen montiert ist")
LIPPE_T = hp("LIPPE_T", 3.0, "festgelegt", "Dicke der Lippe über der hinteren Oberkante")
LIPPE_Y = hp("LIPPE_Y", 137.5, "festgelegt", "Lippe reicht innen bis y (Box-Rückwand oben 137–140): 3,3 mm Überhang beim Druck, 2,5 mm Auflage auf dem Wandrand")
LIPPE_ECK = hp("LIPPE_ECK", 2.5, "festgelegt", "an den Ecken greift die Lippe so weit über die Kontur")
BAND_T = hp("BAND_T", 14.0, "festgelegt", "Tiefe des Bands hinter der Rückwand (Gurttaschen, Schrauben von der Lehnenseite)")
STECKER = hp("STECKER", dict(l=20.0, b=10.0, h=6.0, kabel_d=4.0, biege_f=4.0, luft=2.0), "vorläufig",
             "Ladekabel steckt beim Fahren hinten in der Box (gerader Stecker, Jan 21.12.). l = Kunststoffgehäuse ab Stirnfläche "
             "(Jan: ca. 2 cm, genau messen), b × h Gehäuse (Jan 04.11. gemessen 10 × 6), kabel_d vorläufig 4,0 (messen), "
             "Biegeradius = biege_f × Kabeldicke (Kabelmitte), luft = Abstand Kabelbogen ↔ Lehne")

GURT_D = hp("GURT_D", 1.5, "Annahme Jan", "Dicke Stabilit Gurtband 25 mm PP (BAUHAUS nennt keine Dicke; aus 24 g/m geschätzt 1–1,8 mm)")
TASCHE_X = hp("TASCHE_X", (25.0, 115.0), "festgelegt", "Mitten der zwei Gurttaschen (90 mm auseinander)")
TASCHE = hp("TASCHE", dict(b=28.0, s=3.8, aw=5.0, tief=30.0, r=2.5), "festgelegt",
            "Gurttasche je Seite: senkrechter Schlitz von oben ins Band, Breite b, Weite s (Gurtende doppelt umgeschlagen: 2 × 1,5 + 0,8 Luft), "
            "Außenwand aw zur Lehne, Tiefe tief ab Oberkante, Radius r an der Einführkante")
SCHRAUBE = hp("SCHRAUBE", dict(d=3.0, l=16.0, kopf=6.0, kern=2.5, durch=3.2, z_ab_oben=(9.0, 22.0)), "festgelegt",
              "Senkschraube 3 × 16 (BAUHAUS 10800499, brüniert), je Tasche 2 untereinander, von der Lehnenseite durch Außenwand, "
              "beide Gurtlagen und in den Kunststoff dahinter. Durchgang 3,2 in der Außenwand, Kernloch 2,5 dahinter, Senkung Ø 6,2 / 90°. "
              "Kopf Ø 6 wie bei Jans Senkschrauben 3 × 12 gemessen")
BAND_X = hp("BAND_X", (2.0, 138.0), "festgelegt", "Band hinten oben, x von–bis (fast volle Breite)")
BAND_Z0 = hp("BAND_Z0", 100.0, "festgelegt", "Unterkante Band an der Wand (darunter 45°-Schräge, druckt ohne Stütze); Taschenboden liegt 3 mm über der Schräge")
LEISTE = hp("LEISTE", (36.0, 104.0, 20.0), "festgelegt", "Abstandsleiste hinten unten: x von, x bis, Höhe an der Wand. "
            "Mittig, endet 8 mm vor dem Ladekabel (x 112), das daneben frei nach unten läuft")
OBEN_STUECK = hp("OBEN_STUECK", (48.0, 92.0), "festgelegt", "Abstandsstück oben auf dem Band, zwischen den Gurttaschen (Schrauben bleiben "
                 "zugänglich): x von, x bis. Unterseite setzt die 45°-Schräge des Bands fort")
FENSTER = hp("FENSTER", ((36.5, 103.5), 42.0, (42.0, 74.0)), "festgelegt",
             "2 Fenster hinten (USB-C rechts x 107,5–120,5, Lüftung links x 19,5–53,5, Anschlussfeld z 46,5–69,5): Mitten, Breite, z von–bis; Enden voll gerundet → Brücke beim Druck 10 mm")
ZUNGE = hp("ZUNGE", (50.0, 70.0, 3.5, 1.5), "festgelegt", "Federzunge: Breite, Länge ab Nase bis Wurzel, Dicke, Schlitzbreite. "
           "Trägt beim Aufprall die ganze Kraft nach vorn auf Zug, dazu das Moment aus 6–7 mm Hebel über der Achse (Breite 50 dafür)")
ZUNGE_HALS = hp("ZUNGE_HALS", dict(t=4.5, l=20.0, rampe=10.0, r=1.0), "festgelegt",
                "Zunge direkt hinter der Nase verstärkt: Dicke 4,5 (Oberseite 0,5 unter der Box) auf 20 mm, dann Rampe 10 mm "
                "auf die Federdicke; innen Ausrundung R 1 zwischen Nasenfläche und Zunge. Dort sitzt das größte Moment beim Aufprall; "
                "beim Daumendruck ist das Moment dort fast null, die Federkraft steigt nur um ca. 3 %")
RIEGEL = hp("RIEGEL", (10.0, 0.5), "festgelegt", "Querriegel vor der Nase auf Bodenhöhe (vordere Kante der Bodenplatte): Tiefe, Luft zur Nase. "
            "Trägt nicht: Die Spitze hält die Nase oben, dabei kippt die Nase vom Riegel weg")
NASE_SPITZE = hp("NASE_SPITZE", dict(z_oben=3.6, anlage=0.6), "festgelegt",
                 "45°-Spitze innen an der Nase, greift in die Fuge vorn unten an der Box (Fase der Boden-Oberkante 45° × 0,8 von "
                 "z 3,2 bis 4,0, darüber Korpus-Unterkante waagerecht; am gedruckten Korpus vorn x 9–131). Untere Fläche parallel "
                 "zur Fase: Die Box liegt nach 0,6 mm an der Spitze an (an der ebenen Nasenfläche erst nach 0,8). Oberseite z 3,6: "
                 "0,4 Luft zur Korpus-Unterkante für Toleranzen (Zunge leicht verzogen, Boden dünner); unter Last schiebt die Fase "
                 "die Spitze bis an die Korpus-Unterkante hoch. Spitze 0,6 über die Nasenfläche hinaus")
NASE = hp("NASE", (6.0, 2.0, 35.0), "festgelegt", "Nase: Höhe über der Standfläche, Plateau vor der Box, Rampenwinkel")
RIPPE = hp("RIPPE", 0.5, "festgelegt", "Andrückrippen innen (Halbkreis R 1,5), stehen so weit vor: Restluft 0,3, nimmt Klappern")
FASE_UNTEN = hp("FASE_UNTEN", 0.8, "festgelegt", "Fase an der Bodenunterkante (Elefantenfuß)")

ZB = -BODEN                              # Unterseite Boden
Z_OBEN = HB + SP_OBEN                    # Unterseite Lippe
Z_TOP = Z_OBEN + LIPPE_T                 # Oberkante Schale
YI = W + SP                              # Rückwand innen
YA = YI + WAND                           # Rückwand außen
_st = STECKER
ABST = hp("ABST", math.ceil(2 * (Y_MUND + _st["l"] + _st["biege_f"] * _st["kabel_d"] + _st["kabel_d"] / 2 + _st["luft"] - YA)) / 2,
          "vorläufig (aus STECKER)",
          "Abstand Rückwand ↔ Lehne = Stecker + Kabelbogen + Luft − (Box-Wand, Spalt, Rückwand). Leiste unten und Abstandsstück oben "
          "liegen an der Lehne, Schale parallel zur Lehne")


def kontur(off):
    return rr(-off, -off, W + off, W + off, R + off)


def schale_grund():
    innen, aussen = kontur(SP), kontur(SP + WAND)
    boden = slab(aussen, ZB, 0)
    fase = Manifold.hull(slab(kontur(SP + WAND - FASE_UNTEN), ZB, ZB + 0.01) + slab(aussen, ZB + FASE_UNTEN, ZB + FASE_UNTEN + 0.01))
    boden = (boden - slab(aussen, ZB - 1, ZB + FASE_UNTEN)) + fase
    ring_h = slab(aussen, -0.01, Z_OBEN) - slab(innen, -1, Z_OBEN + 1)
    hinten = ring_h ^ box(-30, Y_WRAP, -1, W + 30, W + 30, Z_OBEN + 1)
    ring_r = slab(aussen, -0.01, RAND_H) - slab(innen, -1, RAND_H + 1)
    seiten = ring_r ^ (box(-30, -SP - WAND - 1, -1, -SP + 0.01, Y_WRAP + 1, RAND_H + 1) +
                       box(W + SP - 0.01, -SP - WAND - 1, -1, W + 30, Y_WRAP + 1, RAND_H + 1))
    # Vorderkante der Ränder weich auslaufen (Viertelkreis R = Randhöhe)
    for x0, x1 in ((-SP - WAND - 1, -SP + 0.5), (W + SP - 0.5, W + SP + WAND + 1)):
        rund = cyl_x(x0, x1, -SP - WAND + RAND_H, 0, RAND_H)
        seiten = seiten - (box(x0, -SP - WAND - 1, 0, x1, -SP - WAND + RAND_H, RAND_H + 1) - rund)
    lippe = (slab(aussen, Z_OBEN - 1.0, Z_TOP) - slab(innen, Z_OBEN - 2.0, Z_OBEN)
             - slab(rr(LIPPE_ECK, LIPPE_ECK, W - LIPPE_ECK, LIPPE_Y, R - LIPPE_ECK), Z_OBEN - 3, Z_TOP + 1)) ^ \
        box(-30, Y_WRAP, Z_OBEN - 2, W + 30, W + 30, Z_TOP + 1)
    return boden + hinten + seiten + lippe


def tasche_y():
    """y-Lage der Gurttasche: (Taschenwand innen, Taschenwand außen, Außenfläche Band)."""
    yb = YA + BAND_T
    y1 = yb - TASCHE["aw"]
    y0 = y1 - TASCHE["s"]
    return y0, y1, yb


def band():
    """Massives Band hinten oben, fast volle Breite, mit zwei Gurttaschen. Gurtende doppelt umgeschlagen von oben
    in den Schlitz, je zwei Senkschrauben quer von der Lehnenseite durch Außenwand, beide Gurtlagen und dahinter in den Kunststoff.
    Lagen im Schlitz (von außen nach innen): tragender Strang bis zur Falz unten, dann das umgeschlagene Ende."""
    x0, x1 = BAND_X
    y0, y1, yb = tasche_y()
    pts = [(YA - 3.0, BAND_Z0 - 3.0), (yb, BAND_Z0 + BAND_T), (yb, Z_TOP), (YA - 3.0, Z_TOP)]
    cs = CrossSection([pts]).offset(-3.0, JoinType.Round).offset(3.0, JoinType.Round)
    b = ext_yz(cs, x0, x1)
    keil = CrossSection([[(YA - 3.0, BAND_Z0 - 3.0 - 0.03), (YA + 4.0, BAND_Z0 + 4.0 - 0.03), (YA + 4.0, BAND_Z0 + 20.0), (YA - 3.0, BAND_Z0 + 20.0)]])
    b = b + ext_yz(keil, x0, x1)
    b = b ^ slab(rr(x0, YA - 2, x1, yb + 0.01, 8.0), BAND_Z0 - 4, Z_TOP + 1)
    k, sc = TASCHE, SCHRAUBE
    zb = Z_TOP - k["tief"]
    for xc in TASCHE_X:
        xa, xe = xc - k["b"] / 2, xc + k["b"] / 2
        b = b - slab(rr(xa, y0, xe, y1, 0.8), zb, Z_TOP + 5)
        # Einführkante oben gerundet (Viertelkreis an beiden Schlitzkanten): abziehen, was außerhalb des Radius liegt
        r = k["r"]
        for yk, sgn in ((y0, -1), (y1, 1)):
            ecke = box(xa, min(yk, yk + sgn * r), Z_TOP - r, xe, max(yk, yk + sgn * r), Z_TOP + 1)
            b = b - (ecke - cyl_x(xa - 1, xe + 1, yk + sgn * r, Z_TOP - r, r))
        for dz in sc["z_ab_oben"]:
            z = Z_TOP - dz
            b = b - cyl_y(y1 - 0.5, yb + 1, xc, z, sc["durch"] / 2)                       # Durchgang Außenwand
            # Senkung 90°: Kegel von Ø 6,2 an der Außenfläche bis Ø 3,2
            h = ((sc["kopf"] + 0.2) - sc["durch"]) / 2
            kegel = Manifold.cylinder(h + 0.02, sc["durch"] / 2, (sc["kopf"] + 0.2) / 2 + 0.02, 48)   # entlang +z
            b = b - kegel.rotate([-90, 0, 0]).translate([xc, yb - h, z])
            spitze = yb - sc["l"]                                                            # Schraubenspitze
            b = b - cyl_y(spitze - 0.5, y0 + 0.01, xc, z, sc["kern"] / 2)                  # Kernloch hinter dem Gurt
    return b, (y0, y1, yb)


def oben_stueck():
    """Abstandsstück oben: verlängert das Band zwischen den Gurttaschen bis an die Lehne. Unterseite = Fortsetzung der
    45°-Schräge unter dem Band (druckt ohne Stütze), Rückseite liegt an der Lehne."""
    x0, x1 = OBEN_STUECK
    y_b = YA + BAND_T
    yl = YA + ABST
    z_s = BAND_Z0 - 3.0 + (yl - (YA - 3.0))                    # 45°-Linie unter dem Band bis zur Lehne
    y_v = y_b - 8.0                                            # Vorderkante tief im Band: deren Rundung bleibt verdeckt
    pts = [(y_v, BAND_Z0 - 3.0 + (y_v - (YA - 3.0))), (yl, z_s), (yl, Z_TOP), (y_v, Z_TOP)]
    cs = CrossSection([pts]).offset(-2.5, JoinType.Round).offset(2.5, JoinType.Round)
    return ext_yz(cs, x0, x1) ^ slab(rr(x0, y_b - 3, x1, yl + 0.01, 6.0), BAND_Z0, Z_TOP + 1)


def leiste():
    x0, x1, h = LEISTE
    yb = YA + ABST
    pts = [(YA - 1.0, ZB), (yb, ZB), (yb, ZB + 6.0), (YA, h), (YA - 1.0, h)]
    cs = CrossSection([pts]).offset(-2.0, JoinType.Round).offset(2.0, JoinType.Round)
    l = ext_yz(cs, x0, x1) ^ slab(rr(x0, YA - 2, x1, yb + 0.01, 8.0), ZB - 1, h + 1)
    # Elefantenfuß: untere Außenkante gefast
    l = l - Manifold.hull(box(x0 - 1, yb - FASE_UNTEN, ZB - 1, x1 + 1, yb + 1, ZB) +
                          box(x0 - 1, yb + 0.5, ZB - 1, x1 + 1, yb + 1, ZB + FASE_UNTEN + 0.5))
    return l


def fenster():
    (xa, xb), bw, (z0, z1) = FENSTER
    r = (z1 - z0) / 2
    f = []
    for xc in (xa, xb):
        cs = rr(xc - bw / 2, z0, xc + bw / 2, z1, r - 0.01)        # Profil (x, z)
        f.append(ext_xz(cs, YI - 2, YA + 2))
    return f[0] + f[1]


def zunge_teile():
    """Schlitze, Tasche, Nase und Querriegel. Rückgabe: (abziehen, Nase, Riegelplatte, Maße)."""
    b, L, t, s = ZUNGE
    h, plateau, ang = NASE
    tief, luft = RIEGEL
    xa, xb = W / 2 - b / 2, W / 2 + b / 2
    y_nase = -SP                                  # senkrechte Fläche der Nase (vor der Box)
    y_wurzel = y_nase + L
    run = h / math.tan(math.radians(ang))         # Rampe von z 0 bis z h
    y_p = y_nase - plateau
    y_f = y_p - run                               # Vorderfläche der Nase unten (liegt am Riegel an)
    y_r1 = y_f - luft                             # Riegel hinten
    y_r0 = y_r1 - tief                            # Riegel vorne = Vorderkante der Schale
    schlitze = (box(xa - s, y_r1, ZB - 1, xa, y_wurzel, 1) + box(xb, y_r1, ZB - 1, xb + s, y_wurzel, 1) +
                cyl_z(xa - s / 2, y_wurzel, ZB - 1, BODEN + 2, s / 2) + cyl_z(xb + s / 2, y_wurzel, ZB - 1, BODEN + 2, s / 2) +
                box(xa - s, y_r1, ZB - 1, xb + s, y_f + 0.3, 1))
    tasche = box(xa - 0.01, y_f, ZB + t, xb + 0.01, y_wurzel + s / 2, 1)
    pts = [(y_nase, ZB), (y_nase, h), (y_p, h), (y_f, 0.0), (y_f, ZB)]
    cs = CrossSection([pts]).offset(-0.6, JoinType.Round).offset(0.6, JoinType.Round)
    nase = ext_yz(cs, xa, xb)
    zo, an = NASE_SPITZE["z_oben"], NASE_SPITZE["anlage"]
    c = (M.BASE_T - M.EDGE_V) + an                # untere Fläche der Spitze: z = y + c (parallel zur Fase der Box)
    spitze = CrossSection([[(y_nase - 0.3, y_nase - 0.3 + c), (zo - c, zo), (y_nase - 0.3, zo)]])
    nase = nase + ext_yz(spitze, xa, xb)
    hk = ZUNGE_HALS
    zk, z1 = ZB + hk["t"], ZB + t
    y1, y2 = y_nase + hk["l"], y_nase + hk["l"] + hk["rampe"]
    hals = CrossSection([[(y_nase - 0.1, ZB), (y2, ZB), (y2, z1), (y1, zk), (y_nase - 0.1, zk)]])
    r = hk["r"]
    kehle = (CrossSection.square([r + 0.1, r + 0.1]).translate([y_nase - 0.1, zk - 0.1]) -
             CrossSection.circle(r, 64).translate([y_nase + r, zk + r]))
    nase = nase + ext_yz(hals + kehle, xa, xb)
    o = SP + WAND
    rp = R + o
    pl = rr(-o, y_r0, W + o, W / 2, rp)
    pl_in = rr(-o + FASE_UNTEN, y_r0 + FASE_UNTEN, W + o - FASE_UNTEN, W / 2, rp - FASE_UNTEN)
    platte = slab(pl, ZB + FASE_UNTEN, 0) + Manifold.hull(slab(pl_in, ZB, ZB + 0.01) + slab(pl, ZB + FASE_UNTEN, ZB + FASE_UNTEN + 0.01))
    return schlitze + tasche, nase, platte, (xa, xb, y_r0, y_f, y_nase, y_wurzel)


def rippen():
    rr_ = 1.5
    d = rr_ - RIPPE
    r = []
    for y in (40.0, 90.0):                                   # Seitenränder
        r += [cyl_z(-SP - d, y, 0.6, RAND_H - 1.2, rr_), cyl_z(W + SP + d, y, 0.6, RAND_H - 1.2, rr_)]
    yw = (Y_WRAP + (W - R)) / 2                              # gerades Stück der Eckumgriffe
    r += [cyl_z(-SP - d, yw, 10, HB - 20, rr_), cyl_z(W + SP + d, yw, 10, HB - 20, rr_)]
    r.append(cyl_z(70.0, YI + d, 10, HB - 20, rr_))          # Rückwand innen: Mittelsteg zwischen den Fenstern
    for x in (22.0, 118.0):                                  # über den Fenstern
        r.append(cyl_z(x, YI + d, FENSTER[2][1] + 6, HB - 10 - FENSTER[2][1] - 6, rr_))
    k = Manifold()
    for c in r:
        k = k + c
    return k ^ slab(kontur(SP + 0.01), 0.5, HB)              # nur der Teil innerhalb der Wand-Innenkontur zählt


def halterung():
    s = schale_grund()
    b, _ = band()
    s = s + b + oben_stueck() + leiste() - fenster()
    weg, nase, platte, _ = zunge_teile()
    s = (s + platte) - weg + nase
    s = s + rippen()
    return s


def ladekabel():
    """Hüllkörper Ladestecker + Kabel (gerader Stecker): Gehäuse ab Buchsenmund nach hinten, dann Bogen nach unten
    (Radius biege_f × d an der Kabelmitte), dann senkrecht bis unter die Schale. Rückgabe: (Gehäuse, Kabel)."""
    st = STECKER
    x, z = M.USBC["x"], M.USBC["z"]
    ye = Y_MUND + st["l"]
    geh = ext_xz(rr(x - st["b"] / 2, z - st["h"] / 2, x + st["b"] / 2, z + st["h"] / 2, 1.5), Y_MUND, ye)
    d, r = st["kabel_d"], st["biege_f"] * st["kabel_d"]
    pk = []
    for i in range(13):
        a = math.radians(90.0 * i / 12)
        pk.append(Manifold.sphere(d / 2, 24).translate([x, ye + r * math.sin(a), z - r + r * math.cos(a)]))
    kab = Manifold()
    for a_, b_ in zip(pk[:-1], pk[1:]):
        kab = kab + Manifold.batch_hull([a_, b_])
    kab = kab + cyl_z(x, ye + r, ZB - 15, (z - r) - (ZB - 15) + 0.01, d / 2)
    kab = kab + ext_xz(rr(x - d / 2, z - d / 2, x + d / 2, z + d / 2, d / 2 - 0.01), ye - 0.5, ye + 0.01)
    return geh, kab


def fuzzy_modifier():
    """Haut 1 mm an den sichtbaren Außenflächen (Seiten, Rückwand außen, Ränder außen). Glatt bleiben:
    Innenflächen, Unterseite, Lippe oben, Fensterkanten, Band/Leiste/Kanal (liegen an der Lehne), Zunge."""
    haut = slab(kontur(SP + WAND + 1.0), FASE_UNTEN + ZB + 1.0, Z_OBEN - 0.5) - slab(kontur(SP + WAND - 1.0), ZB - 1, Z_TOP + 1)
    (xa, xb), bw, (z0, z1) = FENSTER
    for xc in (xa, xb):
        haut = haut - ext_xz(rr(xc - bw / 2 - 1.5, z0 - 1.5, xc + bw / 2 + 1.5, z1 + 1.5, (z1 - z0) / 2 + 1.5), YI - 3, YA + 3)
    haut = haut - box(BAND_X[0] - 2, YA - 3, BAND_Z0 - 6, BAND_X[1] + 2, YA + 30, Z_TOP + 2)
    haut = haut - box(LEISTE[0] - 2, YA - 3, ZB - 2, LEISTE[1] + 2, YA + 30, LEISTE[2] + 3)
    haut = haut - box(-40, -60, ZB - 2, W + 40, 0.5, RAND_H + 3)   # Platte vorne mit Zunge/Nase/Riegel bleibt glatt
    return haut


def netz(man):
    """Manifold → trimesh, Dreiecke ohne Fläche (aus Vereinigungen) entfernt."""
    import trimesh
    m = man.to_mesh()
    t = trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts))
    t.update_faces(t.nondegenerate_faces())
    t.remove_unreferenced_vertices()
    return t


def export():
    out = os.path.join(HERE, "out")
    t = netz(halterung().translate([0, 0, -ZB]))      # Unterseite auf z = 0 (Druckplatte); Modifier gleich verschoben
    assert t.is_watertight
    t.export(os.path.join(out, "17_halterung_auto_PETG.stl"))
    f = netz(fuzzy_modifier().translate([0, 0, -ZB]))
    f.export(os.path.join(out, "17f_modifier_halterung_FUZZY_aussenhaut.stl"))
    return t, f


if __name__ == "__main__":
    t, f = export()
    print("Volumen cm³", round(t.volume / 1000, 1), "dicht", t.is_watertight, "Maße", np.round(t.bounds, 1).tolist(),
          "Modifier dicht", f.is_watertight)
