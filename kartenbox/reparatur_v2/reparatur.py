"""Reparatursatz für den Verschluss der gedruckten Kartenbox v2 (Basis UND Deckel bleiben, nur die abgebrochene Rastzunge wird ersetzt).

Ausgang: Zunge ist an der Wurzel abgebrochen, im Deckel bleibt ein Fenster (Modell 32 mm breit, 18 mm hoch, unten offen).
Teile:
  - Außenrahmen: Platte vorn auf dem Deckel, deckt das Fenster ab, trägt die Lagerböcke der Lasche.
  - Innenleiste: innen am Deckel, nimmt die 2 Schrauben des Außenrahmens auf (Spitzen verdeckt).
  - Gegenblock: innen an der Basis, nimmt die 2 Schrauben des Einsatzes auf.
  Alle 4 Schrauben 3,0 × 12 werden von VORN gebohrt und gedreht (von innen stünde die hintere Deckelwand der Bohrmaschine im Weg).
  - Rasteinsatz: in der Mulde der Basis, Zahn in der alten Rastnut, waagerechte Haltefläche unten. Unter der Schürze 0,4 mm zurückgesetzt.
  - Klemmlasche + Stift: Bauart deckel_fuer_v2, aber 18 mm breit und 3 mm längere Feder (weniger Dehnung).
Koordinaten wie model_v2 (x rechts, y nach hinten, z oben, Box geschlossen)."""
import math, os, sys
from manifold3d import Manifold, CrossSection
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "deckel_fuer_v2"))
import model_v2 as V
import deckel as D

box, cyl_x = V.box, V.cyl_x
ADD = V.manifold3d_op("add")
YO = V.Y_OUT_F                 # Außenfläche vorn (Mitte), Deckel und Basis bündig
YI = YO + V.T + 0.24           # Innenfläche Deckelwand vorn; 0,24: Wand ist gewölbt, die ebene Platte liegt an ihren Seiten auf

# --- Vorhandene Schraube (gemessen, STECKBRIEF 03.11.): 3,0 × 12 Senkkopf, Kopf Ø 6
SCR_L, SCR_CLR, SCR_PILOT, SCR_HEAD, SCR_CONE_D = 12.0, 3.6, 2.5, 6.4, 1.5
DRILL = 3.5                    # Bohrer: Durchgang mit Luft, damit die Schraube nur im Gegenstück greift und die Wand sicher klemmt
X_S, Z_S = 21.4, 88.0          # Rahmenschrauben neben dem Fenster und neben den Lagerböcken
# --- Außenrahmen
T_P = 2.4                      # Platte (12 Schichten)
PX_ = 26.0                     # halbe Breite
Z_P0, Z_P1 = V.P + 0.2, 105.0
R_P = 4.0
AP_X = 8.0                     # Schürze halbe Breite: verdeckt hinter der Lasche, Schraubenköpfe des Einsatzes bleiben frei
Z_AP = 69.3                    # Unterkante Schürze
# --- Innenleiste
Z_I0, Z_I1 = V.Z_LIP + 0.7, 93.2
IL_X = 26.0
# --- Rasteinsatz
SET_BACK = 0.3                 # unter der Schürze zurückgesetzt (Schürze liegt in der Ebene der Außenfläche)
Z_STEP = 68.8
Z_INS1 = 77.0
# Einsatz: 2 vorhandene Senkschrauben 3,0 × 12 von vorn durch Einsatz und Muldenrückwand in einen gedruckten Gegenblock innen
# (Jan 23.12.: keine M3-Schrauben mit Muttern, nur die Schrauben der Peppa Box). |x| > 8: neben dem Haken.
X_E, Z_E = 11.8, 72.9
BL_X, BL_Z0, BL_Z1, BL_D = 18.0, 66.5, 77.2, 9.2
HEAD_IN = 0.10                 # Kopf liegt so tief unter der Vorderfläche des Einsatzes
RIB = 0.30                     # Quetschrippen an beiden Enden: Einsatz klemmt ohne Kleber in der Mulde (Übermaß 0,15 je Seite)

# Lasche/Lager/Stift aus deckel.py mit angepassten Maßen
D.Y_LF = YO - T_P
D.CL_T, D.PRE_N = 1.5, 1.5
D.CL_W, D.CL_X = 18.0, 9.0
D.CHEEK_X0 = D.CL_X + D.CHEEK_CLR
D.CHEEK_W = 7.0
D.CHEEK_X1 = D.CHEEK_X0 + D.CHEEK_W
D.Z_BLK0 = 91.0
D.Z_CPIN = D.Z_BLK0 + D.BLK_H / 2
D.Y_PIN = D.Y_LF - 0.02 - D.BLK_T / 2
D.Z_KNEE = Z_AP - 0.4
YP = D.Y_LF


def _xz(pts, y0, y1):
    return V._xz_prism(pts, y0, y1)


def rr_pts(x0, z0, x1, z1, r, n=12):
    out = []
    for cx, cz, a0 in ((x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180), (x1 - r, z0 + r, 270)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            out.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return out


def cyl_y(x, z, y0, y1, r0, r1=None, seg=48):
    r1 = r0 if r1 is None else r1
    m = Manifold.cylinder(y1 - y0, r0, r1, seg).rotate([-90, 0, 0])
    return m.translate([x, y0, z])


def tear_y(x0, x1, d, flat):
    """Bohrung entlang x, Spitze nach vorn (-y = oben im Druck), Spitze bei r+flat gekappt."""
    r = d / 2
    m = V.teardrop_x(x0, x1, 0, 0, d, up=True).rotate([90, 0, 0])      # z -> -y
    if m.bounding_box()[1] > -r * 1.2:
        m = m.mirror([0, 1, 0])
    m = m ^ box(x0 - 1, -(r + flat), -r - 1, x1 + 1, r + 1, r + 1)
    return m.translate([0, D.Y_PIN, D.Z_CPIN])


def bearings():
    parts = []
    for s in (-1, 1):
        x0, x1 = sorted((s * D.CHEEK_X0, s * D.CHEEK_X1))
        foot = box(x0, YP - 0.6, 83.0, x1, YP + 0.5, 103.8)
        rib = box(x0, D.Y_PIN - 1.6, 87.5, x1, YP, D.Z_CPIN)
        # Kanten außen gefast (0,6)
        cy = [cyl_x(x0 + 0.6, x1 - 0.6, D.Y_PIN, D.Z_CPIN, 4.8, 64), cyl_x(x0, x1, D.Y_PIN, D.Z_CPIN, 4.2, 64)]
        parts.append(Manifold.batch_hull(cy + [foot, rib]))
    return Manifold.batch_boolean(parts, ADD)


def outer_frame():
    c = 0.8
    a = rr_pts(-PX_, Z_P0, PX_, Z_P1, R_P)
    b = rr_pts(-PX_ + c, Z_P0 + c, PX_ - c, Z_P1 - c, R_P - c)
    plate = Manifold.batch_hull([_xz(a, YP + c, YO), _xz(b, YP, YO)])
    a = rr_pts(-AP_X, Z_AP, AP_X, Z_P0 + 8, 1.5)
    b = rr_pts(-AP_X + c, Z_AP + c, AP_X - c, Z_P0 + 8, 0.7)
    apron = Manifold.batch_hull([_xz(a, YP + c, YO), _xz(b, YP, YO)])
    m = plate + apron + bearings()
    cut = [tear_y(-D.CHEEK_X1 - 1, -D.CHEEK_X0 + 0.5, V.HOLE_PRESS, 0.3),
           tear_y(D.CHEEK_X0 - 0.5, D.CHEEK_X1 + 1, V.HOLE_SLIP, 0.3),
           tear_y(D.CHEEK_X1 - V.HEAD_T - 0.2, D.CHEEK_X1 + 1, V.HEAD_D + 0.6, 0.3)]
    for x in (-X_S, X_S):
        cut.append(cyl_y(x, Z_S, YP - 1, YO + 1, SCR_CLR / 2))
        cut.append(cyl_y(x, Z_S, YP + HEAD_IN, YP + HEAD_IN + (SCR_HEAD - SCR_CLR) / 2, SCR_HEAD / 2, SCR_CLR / 2))
        cut.append(cyl_y(x, Z_S, YP - 1, YP + HEAD_IN + 0.01, SCR_HEAD / 2))
    return m - Manifold.batch_boolean(cut, ADD)


Y_STIP = YP + HEAD_IN + SCR_L   # Spitzen der Rahmenschrauben


def bar(hx, z0, z1, y0, d, xs, zs, tip, c=2.0):
    """Leiste/Block mit verdeckten Kernlöchern, Kanten nach innen gefast."""
    m = Manifold.batch_hull([_xz(rr_pts(-hx, z0, hx, z1, 2.0), y0, y0 + d - c), _xz(rr_pts(-hx + c, z0 + c, hx - c, z1 - c, 1.2), y0, y0 + d)])
    k = []
    for q in (-xs, xs):
        k += [cyl_y(q, zs, y0 - 0.01, tip + 0.8, SCR_PILOT / 2), cyl_y(q, zs, y0 - 0.01, y0 + 0.8, SCR_PILOT / 2 + 0.8, SCR_PILOT / 2)]
    return m - Manifold.batch_boolean(k, ADD)


def inner_bar():
    return bar(IL_X, Z_I0, Z_I1, YI, Y_STIP + 0.8 + 1.3 - YI, X_S, Z_S, Y_STIP)


def insert():
    """Prisma entlang x: unten Lippe (Haltefläche), darüber zurückgesetzt, Zahn in der Rastnut; Rückfläche = Klebefläche."""
    yb = V.Y_RB - 0.1
    yf, ys = YO + 0.02, YO + SET_BACK
    (y0, z0), (y1, z1), (_, zh1), (_, zh0) = V.groove_profile()
    yt = y1 - 0.2
    zf = lambda y: z0 + (y - y0) * (z1 - z0) / (y1 - y0) + 0.25
    zh = lambda y: zh0 + (y - y0) * (zh1 - zh0) / (y1 - y0) - 0.15
    pts = [(yf, D.Z_INS0), (yb, D.Z_INS0), (yb, zf(yb)), (yt, zf(yt)), (yt, zh(yt)), (yb, zh(yb)), (yb, Z_INS1),
           (ys + 0.9, Z_INS1), (ys, Z_INS1 - 1.8), (ys, Z_STEP + 0.1), (yf, Z_STEP - 0.5)]
    m = V._yz_prism(pts, -D.X_INS, D.X_INS)
    zr0, zr1 = D.Z_INS0 + 0.6, 75.0
    for s in (-1, 1):
        x = s * D.X_INS
        for y in (yb - 0.55, ys + 0.75):
            tri = [(x - s * 0.3, y - 0.5), (x, y - 0.4), (x + s * RIB, y), (x, y + 0.4), (x - s * 0.3, y + 0.5)]
            lo = [(px if abs(px) <= abs(x) else x + s * 0.02, py) for px, py in tri]
            m = m + Manifold.batch_hull([Manifold.extrude(CrossSection([V._ccw(tri)]), zr1 - zr0 - 0.6).translate([0, 0, zr0 + 0.6]),
                                         Manifold.extrude(CrossSection([V._ccw(lo)]), 0.05).translate([0, 0, zr0])])
    cut = []
    for q in (-X_E, X_E):
        cut.append(cyl_y(q, Z_E, YO - 1, V.Y_RB + 1.5, SCR_CLR / 2))
        cut.append(cyl_y(q, Z_E, ys + HEAD_IN, ys + HEAD_IN + (SCR_HEAD - SCR_CLR) / 2, SCR_HEAD / 2, SCR_CLR / 2))
        cut.append(cyl_y(q, Z_E, ys - 2, ys + HEAD_IN + 0.01, SCR_HEAD / 2))
    return m - Manifold.batch_boolean(cut, ADD)


def screws():
    y0 = YP + HEAD_IN
    return Manifold.batch_boolean([cyl_y(x, Z_S, y0, y0 + SCR_L, 1.5) + cyl_y(x, Z_S, y0, y0 + SCR_CONE_D, 3.0, 1.5) for x in (-X_S, X_S)], ADD)


def drill():
    return cyl_y(X_S, Z_S, YO - 1, YI + 1, DRILL / 2) + cyl_y(-X_S, Z_S, YO - 1, YI + 1, DRILL / 2)


Y_BW = YO + V.BOSS_T           # Innenseite der Wand hinter der Mulde
Y_ETIP = YO + SET_BACK + HEAD_IN + SCR_L


def block():
    return bar(BL_X, BL_Z0, BL_Z1, Y_BW, BL_D, X_E, Z_E, Y_ETIP)


def e_screws():
    y0 = YO + SET_BACK + HEAD_IN
    return Manifold.batch_boolean([cyl_y(q, Z_E, y0, Y_ETIP, 1.5) + cyl_y(q, Z_E, y0, y0 + SCR_CONE_D, 3.0, 1.5) for q in (-X_E, X_E)], ADD)


def base_drilled():
    return V.base() - Manifold.batch_boolean([cyl_y(q, Z_E, YO + 1, YO + 8, DRILL / 2) for q in (-X_E, X_E)], ADD)


def lid_broken(rest=0.0):
    """Gedruckter Deckel v2 ohne Zunge (rest = stehen gebliebener Rest an der Bruchkante)."""
    m = V.lid() - box(-V.TW / 2 - V.SLOT, YO - 6, 60, V.TW / 2 + V.SLOT, YI + 1.5, V.Z_ROOT - rest)
    return m - drill()


def clip_profile():
    """Wie deckel.clip_profile, aber außen gerade bis zur Griffnase. Dort war am Knie eine Kerbe, die den Querschnitt auf unter 1 mm
    schwächte (auch in deckel_fuer_v2); jetzt ist der untere Teil durchgehend dicker als die Feder."""
    yi, yo, yb = YP - D.CL_GAP, YP - D.CL_GAP - D.CL_T, YO - D.CL_GAP
    yh, z0, z1, B = YP - 0.02, D.Z_BLK0, D.Z_BLK0 + D.BLK_H, D.BLK_T
    hz1, hz0, yt = D.Z_HC, D.Z_HC - D.HOOK_FLAT, YO + D.HOOK_D
    gz, g = D.Z_GRIP, GRIP
    return [(yb, hz0 - (yt - yb) / math.tan(math.radians(D.LEAD_ANG))), (yt, hz0), (yt, hz1), (yb, hz1), (yb, D.Z_KNEE), (yi, D.Z_KNEE), (yi, z0 - 0.01),
            (yh, z0), (yh, z1), (yh - B + 1.5, z1), (yh - B, z1 - 1.5), (yh - B, z0 + 1.5), (yh - B + 1.5, z0),
            (yo - 2.5, z0 - 0.01), (yo - 1.2, z0 - 1.0), (yo - 0.4, z0 - 2.4), (yo, z0 - 4.0),
            (yo, gz + g + 4.6), (yo - g + 0.6, gz + 5.0), (yo - g, gz + 4.0), (yo - g, gz + 2.2), (yo - g + 0.5, gz + 1.0), (yo - g + 1.6, gz + 0.2),
            (yo - g + 3.0, gz), (YO - 0.05, gz + 0.6), (YO - 0.05, D.Z_PAD + 1.5), (yb, D.Z_PAD + 2.0)]


GRIP = 4.5                     # Griffnase vor der Lasche
D.clip_profile = clip_profile
clip, clip_free, clip_pin = D.clip, D.clip_free, D.clip_pin

_ROT = {"aussen": [-90, 0, 0], "innen": [90, 0, 0], "block": [90, 0, 0], "lasche": [0, -90, 0]}
# aussen: Rückseite auf der Platte; innen, block: Wandseite mit den Kernlöchern auf der Platte


def orient(name, m):
    r = m.rotate(_ROT.get(name, [0, 0, 0]))
    b = r.bounding_box()
    return r.translate([-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]])
