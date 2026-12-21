"""Peppa Box – Halterung fürs Auto (Rückenschale), Druckmodell.

Ein Teil aus PETG, einfarbig, ohne Schrauben, nichts wird an der Box befestigt.
Koordinaten wie die Box (model.py): x links→rechts, y vorne(0)→hinten, z hoch, z = 0 Standfläche der Box.

Halt der Box nur über die Form:
  Boden (unten), Rückwand und Eckumgriffe hinten (hinten/seitlich), Seitenränder (seitlich),
  Lippe über der hinteren Oberkante (oben hinten), Nase der Federzunge vorne (vorne, 6 mm hohe senkrechte Fläche).
  Kippen nach vorn verlangt, dass die Box vorne über die Nase steigt – das verhindert die Lippe hinten.
Einsetzen: Box auf Bodenhöhe von vorn einschieben, sie drückt die Zunge über die Rampe nach unten, Zunge schnappt vor der Box hoch.
Herausnehmen: Rampe vorne mit dem Daumen nach unten drücken, Box nach vorn ziehen. Schale muss dabei hängen
(oder vorne über eine Tischkante ragen), weil die Zunge nach unten federt.
Gurtband (25 mm) liegt hinten oben in einer U-Rinne (Lehnenseite): unten waagerecht quer, zwei Stränge 90 mm auseinander nach oben,\noben um beide Kopfstützenstangen, Schnalle (Klemmschloss) an den Stangen. An den zwei Umlenkecken ist das Band diagonal umgeschlagen.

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
ABST = hp("ABST", 14.0, "festgelegt", "Abstand Rückwand ↔ Lehne (Band oben und Leiste unten gleich tief: Schale liegt parallel zur Lehne)")
GURT_D = hp("GURT_D", 1.5, "Annahme Jan", "Dicke Stabilit Gurtband 25 mm PP (BAUHAUS nennt keine Dicke; aus 24 g/m geschätzt 1–1,8 mm). Bestimmt die Schlitze")
SCHNALLE_X = hp("SCHNALLE_X", (25.0, 115.0), "festgelegt", "Mitten der zwei eingebauten Schnallen (90 mm auseinander)")
SCHNALLE = hp("SCHNALLE", dict(b=28.0, T=8.0, S=4.0, M=10.0, c=6.0, r=1.5), "festgelegt",
              "Eingebaute Spannschnalle je Seite, von oben: oberer Steg T (volle Tiefe), Schlitz S (4 mm = 2,7 × Banddicke), "
              "Mittelsteg M, darunter offen. Hinter M ein Spalt c zur Rückwand, nach unten offen: zum Einfädeln wird das Ende in den "
              "oberen Schlitz geschoben und kommt unten heraus. b = Breite in x, r = Kantenradius")
BAND_X = hp("BAND_X", (2.0, 138.0), "festgelegt", "Band hinten oben, x von–bis (fast volle Breite)")
BAND_Z0 = hp("BAND_Z0", 100.0, "festgelegt", "Unterkante Band an der Wand (darunter 45°-Schräge, druckt ohne Stütze); volle Tiefe ab z 114, unterer Schlitz ab z 117,6")
LEISTE = hp("LEISTE", (20.0, 120.0, 20.0), "festgelegt", "Abstandsleiste hinten unten: x von, x bis, Höhe an der Wand")
FENSTER = hp("FENSTER", ((36.5, 103.5), 42.0, (42.0, 74.0)), "festgelegt",
             "2 Fenster hinten (USB-C rechts x 107,5–120,5, Lüftung links x 19,5–53,5, Anschlussfeld z 46,5–69,5): Mitten, Breite, z von–bis; Enden voll gerundet → Brücke beim Druck 10 mm")
ZUNGE = hp("ZUNGE", (40.0, 70.0, 3.5, 1.5), "festgelegt", "Federzunge: Breite, Länge ab Nase bis Wurzel, Dicke, Schlitzbreite. Sie federt nur; die Kraft nach vorn nimmt der Querriegel")
RIEGEL = hp("RIEGEL", (10.0, 0.5), "festgelegt", "Querriegel vor der Nase auf Bodenhöhe: Tiefe, Luft zur Nase. Nimmt die Kraft, wenn die Box nach vorn drückt")
NASE = hp("NASE", (6.0, 2.0, 35.0), "festgelegt", "Nase: Höhe über der Standfläche, Plateau vor der Box, Rampenwinkel")
RIPPE = hp("RIPPE", 0.5, "festgelegt", "Andrückrippen innen (Halbkreis R 1,5), stehen so weit vor: Restluft 0,3, nimmt Klappern")
FASE_UNTEN = hp("FASE_UNTEN", 0.8, "festgelegt", "Fase an der Bodenunterkante (Elefantenfuß)")

ZB = -BODEN                              # Unterseite Boden
Z_OBEN = HB + SP_OBEN                    # Unterseite Lippe
Z_TOP = Z_OBEN + LIPPE_T                 # Oberkante Schale
YI = W + SP                              # Rückwand innen
YA = YI + WAND                           # Rückwand außen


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


def schnalle_z():
    """Höhen der Schnallenteile: (z_T0 Unterkante oberer Steg, z_M1 Oberkante Mittelsteg, z_M0 Unterkante Mittelsteg, z_B Boden unterer Schlitz)."""
    k = SCHNALLE
    zT0 = Z_TOP - k["T"]
    zM1 = zT0 - k["S"]
    zM0 = zM1 - k["M"]
    zB = zM0 - k["S"]
    return zT0, zM1, zM0, zB


def band():
    """Massives Band hinten oben, fast volle Breite, mit zwei eingebauten Spannschnallen.
    Gurtweg je Schnalle (Schnitt y–z): tragender Strang kommt außen (Lehnenseite) von oben, läuft um die untere Außenkante
    des oberen Stegs T durch den oberen Schlitz nach innen, hinter dem Mittelsteg M herunter, durch den unteren Schlitz
    unter M nach außen, außen an M wieder hoch und als loses Ende unter dem tragenden Strang an T entlang nach oben.
    Unter M ist alles offen: Einfädeln = Ende in den oberen Schlitz schieben, es kommt unten heraus, außen hochziehen.
    Der tragende Strang drückt das lose Ende an der Kante von T an: Klemmung wächst mit der Last."""
    x0, x1 = BAND_X
    yb = YA + ABST
    pts = [(YA - 3.0, BAND_Z0 - 3.0), (yb, BAND_Z0 + ABST), (yb, Z_TOP), (YA - 3.0, Z_TOP)]
    cs = CrossSection([pts]).offset(-3.0, JoinType.Round).offset(3.0, JoinType.Round)
    b = ext_yz(cs, x0, x1)
    keil = CrossSection([[(YA - 3.0, BAND_Z0 - 3.0 - 0.03), (YA + 4.0, BAND_Z0 + 4.0 - 0.03), (YA + 4.0, BAND_Z0 + 20.0), (YA - 3.0, BAND_Z0 + 20.0)]])
    b = b + ext_yz(keil, x0, x1)
    b = b ^ slab(rr(x0, YA - 2, x1, yb + 0.01, 8.0), BAND_Z0 - 4, Z_TOP + 1)
    k = SCHNALLE
    zT0, zM1, zM0, zB = schnalle_z()
    r = k["r"]
    t_cs = CrossSection([[(YA - 3.0, zT0), (yb, zT0), (yb, Z_TOP), (YA - 3.0, Z_TOP)]]).offset(-r, JoinType.Round).offset(r, JoinType.Round)
    m_cs = CrossSection([[(YA + k["c"], zM0), (yb, zM0), (yb, zM1), (YA + k["c"], zM1)]]).offset(-r, JoinType.Round).offset(r, JoinType.Round)
    for xc in SCHNALLE_X:
        xa, xe = xc - k["b"] / 2, xc + k["b"] / 2
        b = b - box(xa, YA - 0.5, BAND_Z0 - 10, xe, yb + 5, Z_TOP + 5)      # unter dem Mittelsteg offen (Einfädeln)
        b = b + ext_yz(t_cs, xa - 0.02, xe + 0.02) + ext_yz(m_cs, xa - 0.02, xe + 0.02)
    return b, (YA + k["c"], yb)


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
    s = s + b + leiste() - fenster()
    weg, nase, platte, _ = zunge_teile()
    s = (s + platte) - weg + nase
    s = s + rippen()
    return s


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
