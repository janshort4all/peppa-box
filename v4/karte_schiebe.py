"""Karte mit Schiebeplatte (Stand 19.12.2026).

Das Cover (Papier, ohne Kleber) liegt lose in einer flachen Mulde der Schiebeplatte. Die Platte wird von oben in die Karte
geschoben und rastet ein. Die Karte (Rahmen) hat vorne ein Fenster, die Lippen fassen das Papier rundum ein.

Koordinaten wie model.karte_print(): x 0..70 nach rechts, y 0..112 von der Kartenunterkante (steckt im Fach) nach oben,
z 0 = Rückseite, z 4 = Vorderseite. Platte in Endlage (eingerastet).

Grundsätze:
  - Steckteil (y < 43) wie bisher: Umriss, Rille, Einführfase, NFC-Tasche (aus model.py übernommen).
  - Das Papier liegt TIEFER als der Rand der Plattenmulde. Beim Einschieben gleiten die Lippen über den Plattenrand,
    das Papier berührt nichts (kein Klemmen, keine Falten). In Endlage ist es eingefasst, aber nicht gepresst.
  - Rahmen ist ein geschlossener Ring (oberer Steg) → die Schienen können nicht auseinanderfedern.
  - Rastung: Federbalken in der Platte (beidseitig fest), Nase greift in ein Fenster im oberen Steg (Haltefläche 90°).
    Öffnen nur mit Büroklammer/SIM-Nadel durch das Fenster.
  - Druck: Karte Vorderseite unten (Lippen und oberer Steg liegen auf der Platte, keine Brücken),
    Platte Rückseite unten. Keine Stützen.
"""
import math
from manifold3d import Manifold, CrossSection
import model as M
from model import par, rr, box, slab, ext_xz, U

W, H, T = M.CARD_W, M.CARD_H, M.CARD_T

LIPPE = par("KS_LIPPE", 1.0, "festgelegt", "Vorderwand (Lippen, oberer und unterer Steg) dick, z 3..4; liegt beim Druck auf der Platte")
SPIEL = par("KS_SPIEL", 0.3, "festgelegt", "Spiel Platte ↔ Rahmen seitlich (ohne Probedruck großzügig: Druckteile weichen erfahrungsgemäß um ca. ±0,1 mm ab)")
SPIEL_DACH = par("KS_SPIEL_DACH", 0.25, "festgelegt", "Spiel Plattenkante ↔ 45°-Dach, senkrecht zur Schräge (nach hinten 0,35 mm)")
SPIEL_Z = par("KS_SPIEL_Z", 0.2, "festgelegt", "Spiel Plattenvorderseite ↔ Lippen = 1 Schicht. Alle Höhen der Platte liegen im 0,2-mm-Raster, sonst rundet der Slicer")
WAND = par("KS_WAND", 1.8, "festgelegt", "Außenwand der Schiene neben der Nut")
NUT = par("KS_NUT", 1.2, "festgelegt", "Plattenkante greift so weit in die Schiene (unter das 45°-Dach)")
DACH_Z = par("KS_DACH_Z", 1.7, "festgelegt", "Dach der Nut (hält die Platte nach hinten): Höhe über der Rückseite am tiefen Nutende, steigt 45° zur Mündung")
PAPIER = par("KS_PAPIER", 60.0, "festgelegt", "Cover quadratisch, Sollmaß zum Ausschneiden (passt von 59 bis 61, von Hand geschnitten ±1 mm)")
T_SPIEL = par("KS_TASCHE_SPIEL", 0.5, "festgelegt", "Mulde größer als das Soll-Cover, je Seite (ein bis 1 mm zu groß geschnittenes Cover liegt noch flach)")
UEBER = par("KS_UEBERDECKUNG", 2.5, "festgelegt", "Lippe überdeckt den Rand des Soll-Covers je Seite; ganz zur Seite verschoben mindestens 2,0 (bei 59 mm Cover noch 1,0)")
MULDE_T = par("KS_MULDE_T", 0.6, "vorläufig", "Muldentiefe (3 Schichten); Papier bis 0,6 mm Dicke liegt unter dem Rand (Fotopapier ca. 0,25, laminiert ca. 0,4 – nicht gemessen)")
STOP_Y = par("KS_STOP_Y", 43.0, "festgelegt", "Plattenunterkante = Anschlag (0,5 mm über dem Deckel; Steckteil bleibt ganz)")
RAND = par("KS_RAND", 0.8, "festgelegt", "Rand der Mulde unten und oben (2 Linienbreiten)")
SCHLITZ = par("KS_SCHLITZ", 0.8, "festgelegt", "Schlitz zwischen Mulde und Federbalken (2 Linienbreiten)")
BALKEN_X = par("KS_BALKEN_X", (7.0, 63.0), "festgelegt", "Federbalken frei von x0 bis x1 (beidseitig fest)")
BALKEN_T = par("KS_BALKEN_T", 2.2, "berechnet", "Federbalken dick (von hinten); 0,9 mm Federweg ≈ 9 N, Dehnung ≈ 0,8 % (E 1800 MPa angenommen); Nase dadurch kurz und kräftig")
NASE_B = par("KS_NASE_B", 7.0, "festgelegt", "Rastnase breit")
NASE_UEB = par("KS_NASE_UEB", 1.0, "festgelegt", "Nase greift so tief in den oberen Steg (Steg 1,0; Nase bündig mit der Vorderseite, Oberkante 4,0 im Schichtraster). 20.12.: 0,8 hielt nur knapp (Jan)")
STEG_OBEN = par("KS_STEG_OBEN", 3.3, "berechnet", "Steg über dem Rastfenster (trägt die Haltekraft)")
NASE_AB = par("KS_NASE_AB", 0.05, "festgelegt", "Rampe der Nase beginnt so weit über der Unterkante des Federbalkens (saubere Kanten im STL)")
NASE_STEIL = par("KS_NASE_STEIL", 0.2, "festgelegt", "Nase unten (z 2,2–3,0, berührt den Steg nie) steil: erreicht z 3,0 schon 0,2 über dem Fuß; nur darüber 45°-Rampe. Sonst bliebe oben bei bündiger Nase nur ein 0,25-mm-Grat")
NASE_LUFT = par("KS_NASE_LUFT", 0.2, "festgelegt", "Luft Nase ↔ Haltekante in Endlage (Platte hat 0,2 mm Längsspiel)")
FENSTER_LUFT = par("KS_FENSTER_LUFT", 0.25, "festgelegt", "Rastfenster unten größer als die Nase")
FENSTER_LUFT_X = par("KS_FENSTER_LUFT_X", 0.4, "festgelegt", "Rastfenster seitlich größer als die Nase (mehr als das seitliche Spiel, damit die Nase immer einrastet)")
FASE_F = par("KS_FASE_FENSTER", 0.5, "festgelegt", "Fase vorne am Coverfenster (gegen Elefantenfuß, wirkt wie Passepartout)")
FASE_A = par("KS_FASE_AUSSEN", 0.4, "festgelegt", "Fase vorne am Kartenumriss (Vorderseite liegt beim Druck unten)")
RILLE_T = par("KS_RILLE_T", 1.0, "festgelegt", "Rillentiefe der neuen Karte 1,0 (5 Schichten) statt 0,9: 0,9 fällt auf eine Schichtgrenze, der Slicer rundet zufällig")
FASE_E = par("KS_FASE_EINLAUF", 0.5, "festgelegt", "Einlauffasen oben an Steg und Nut, unten an der Platte")

# --- abgeleitete Lagen -----------------------------------------------------------------------------------------
XR = WAND + NUT                       # Innenkante der Schiene (Mündung der Nut)
Z_LIP = T - LIPPE                     # Unterseite der Lippen (3,0)
POCKET = PAPIER + 2 * T_SPIEL
PX0, PX1 = W / 2 - POCKET / 2, W / 2 + POCKET / 2
FX0, FX1 = W / 2 - (PAPIER / 2 - UEBER), W / 2 + (PAPIER / 2 - UEBER)          # Fenster x
PY0 = STOP_Y + RAND                   # Mulde unten
PY1 = PY0 + POCKET                    # Mulde oben
FY0 = PY0 + T_SPIEL + UEBER           # Fenster unten
FY1 = FY0 + (FX1 - FX0)               # Fenster oben (quadratisch)
SY0 = PY1 + RAND                      # Schlitz unten
BY0 = SY0 + SCHLITZ                   # Federbalken unten
NZ_TOP = Z_LIP + NASE_UEB             # Oberkante Nase (4,0 = bündig mit der Vorderseite)
NY_H = H - STEG_OBEN - NASE_LUFT      # Haltefläche der Nase (Endlage)
LOCH_Y1 = H - STEG_OBEN
NY0 = BY0 + NASE_AB                   # Fuß der Rampe auf dem Federbalken
LOCH_Y0 = NY0 + NASE_STEIL - FENSTER_LUFT     # Nase erreicht z 3,0 bei NY0 + NASE_STEIL (darüber 45°-Rampe)
LOCH_X = (W / 2 - NASE_B / 2 - FENSTER_LUFT_X, W / 2 + NASE_B / 2 + FENSTER_LUFT_X)

# --- NFC-Deckel: Schiebedeckel im Steckteil, von der Schiebeplatte verriegelt (Stand 20.12.2026) -------------------
# Der Aufkleber klebt im runden Bett unter einem Schacht in der Kartenrückseite. Der Deckel wird bei herausgenommener
# Schiebeplatte durch den offenen Plattenkanal in den Schacht geschoben (45°-Schwalbenschwanz, hält nach hinten) und rastet
# mit einer kleinen Mulde über einer Noppe ein. Steckt die Schiebeplatte, steht ihre Unterkante 0,1 mm über dem Deckel:
# Der Deckel kann nicht mehr heraus. Kein Kleber, kein filigraner Haken.
NFC_Y = par("KS_NFC_Y", 14.3, "festgelegt", "Mitte des NFC-Aufklebers über der Kartenunterkante (bisher 13,5; 0,8 höher, damit unten 1,5 mm Wand bleiben)")
NFC_R = M.NFC_D / 2 + 0.3
SCH_T = par("KS_NFC_SCHACHT_T", 1.4, "festgelegt", "Schacht für den Deckel tief (ab Rückseite, 7 Schichten); 45° bis 1,0, darunter 0,4 senkrecht")
SCH_A = par("KS_NFC_SCHACHT_A", 13.2, "festgelegt", "halbe Schachtbreite an der Rückseite (Aufkleber Ø 25 passt hindurch)")
BETT_T = par("KS_NFC_BETT_T", 0.6, "festgelegt", "rundes Bett für den Aufkleber unter dem Schacht (Aufkleber 0,4 + 0,2 Luft)")
DK_T = par("KS_NFC_DECKEL_T", 1.0, "festgelegt", "NFC-Deckel dick (5 Schichten); liegt 0,4 unter der Rückseite, nach außen gedrückt noch 0,05 darunter")
DK_SP = par("KS_NFC_SPIEL", 0.25, "festgelegt", "Spiel Deckel ↔ 45°-Flanke senkrecht zur Schräge (waagrecht 0,35): beide Flächen sind 45°-Überhänge und hängen leicht durch")
NOPPE = par("KS_NFC_NOPPE", (38.0, 2.1, 1.5, 0.6), "festgelegt", "Rastnoppe im Schachtboden (3 Schichten, 45°): y, Radius unten, Radius oben, Höhe; Deckel hebt sich 0,6 (0,35 Spiel + 0,25 Biegung) → leichter Klick")
SY_E = NFC_Y - NFC_R                     # Schachtende unten (= Unterkante des Betts)
DK_Y = (SY_E + 0.2, STOP_Y - 0.1)        # Deckel unten / oben (oben 0,1 unter der Plattenunterkante)


def nfc_schacht_profil():
    a = SCH_A
    pts = [(W / 2 - a, -1), (W / 2 - a, 0), (W / 2 - a - 1.0, 1.0), (W / 2 - a - 1.0, SCH_T),
           (W / 2 + a + 1.0, SCH_T), (W / 2 + a + 1.0, 1.0), (W / 2 + a, 0), (W / 2 + a, -1)]
    return poly(pts)


def kegel(x, y, z0, h, r0, r1):
    return Manifold.cylinder(h, r0, r1, M.SEG).translate([x, y, z0])


def nfc_noppe():
    y, r0, r1, h = NOPPE
    return kegel(W / 2, y, SCH_T - h, h, r1, r0)          # steht auf dem Schachtboden (z 1,2), Spitze nach hinten


def nfc_deckel():
    a, d, z0, z1 = SCH_A, DK_SP * math.sqrt(2), SCH_T - DK_T, SCH_T
    pts = [(W / 2 - (a + z0 - d), z0), (W / 2 + (a + z0 - d), z0), (W / 2 + (a + 1.0 - d), 1.0), (W / 2 + (a + 1.0 - d), z1),
           (W / 2 - (a + 1.0 - d), z1), (W / 2 - (a + 1.0 - d), 1.0)]
    dk = ext_xz(poly(pts), DK_Y[0], DK_Y[1])
    y0, xa = DK_Y[0], a + 1.0
    weg = [keil_z(-1, 2, [(W / 2 - xa - 1, y0 - 0.01), (W / 2 - xa + 1.0, y0 - 0.01), (W / 2 - xa - 1, y0 + 2.0)]),   # Ecken unten schräg
           keil_z(-1, 2, [(W / 2 + xa - 1.0, y0 - 0.01), (W / 2 + xa + 1, y0 - 0.01), (W / 2 + xa + 1, y0 + 2.0)]),
           keil_x(0, W, [(y0 - 0.01, z1 - 0.6), (y0 - 0.01, z1 + 0.01), (y0 + 0.6, z1 + 0.01)]),                    # Einlauf über die Noppe
           kegel(W / 2, NOPPE[0], z1 - NOPPE[3], NOPPE[3] + 0.01, NOPPE[2] + 0.3, NOPPE[1] + 0.3 + 0.01)]            # Rastmulde
    weg += [box(W / 2 - 9, y - 0.5, -1, W / 2 + 9, y + 0.5, z0 + 0.4) for y in (32.0, 35.0)]                         # Griffrillen außen
    return dk - U(weg)


def nfc_aufkleber():
    return M.cyl_z(W / 2, NFC_Y, SCH_T + BETT_T - M.NFC_T, M.NFC_T, M.NFC_D / 2)


def umriss():
    """Kartenumriss wie model.karte_print(): unten R 5, oben R 1,5."""
    out = rr(0, 0, W, H, 5.0) ^ CrossSection.square([W, H - 10])
    return out + rr(0, H - 20, W, H, M.CARD_TOP_R)


def poly(pts):
    cs = CrossSection([pts])
    return cs if cs.area() > 0 else CrossSection([pts[::-1]])


def kanal_profil():
    """(x, z) Profil des Plattenkanals im Rahmen: hinten offen, vorne bis unter die Lippen, seitlich Nut mit 45°-Dach."""
    zm = DACH_Z - NUT                 # Dach an der Mündung (0,5)
    pts = [(XR, -1), (XR, zm), (WAND, DACH_Z), (WAND, Z_LIP),
           (W - WAND, Z_LIP), (W - WAND, DACH_Z), (W - XR, zm), (W - XR, -1)]
    return poly(pts)


def keil_x(x0, x1, pts_yz):
    """Prisma entlang x mit Profil in (y, z)."""
    cs = poly(pts_yz)
    return Manifold.extrude(cs, x1 - x0).rotate([90, 0, 90]).translate([x0, 0, 0])


def keil_z(z0, z1, pts_xy):
    return Manifold.extrude(poly(pts_xy), z1 - z0).translate([0, 0, z0])


def vorderfase(cs, z_top, f):
    """Ring, der eine 45°-Fase f an der Oberkante z_top eines konvexen Umrisses cs wegnimmt."""
    voll = slab(cs, z_top - f, z_top + 0.01)
    bleibt = Manifold.batch_hull([slab(cs, z_top - f - 0.01, z_top - f),
                                  slab(cs.offset(-f, M.JoinType.Round, circular_segments=M.SEG), z_top, z_top + 0.01)])
    return voll - bleibt


def karte_rahmen():
    c = slab(umriss(), 0, T)
    c = c - ext_xz(kanal_profil(), STOP_Y, H + 1)                                   # Plattenkanal
    win = box(FX0, FY0, Z_LIP - 0.1, FX1, FY1, T + 1)
    win_f = Manifold.batch_hull([box(FX0, FY0, T - FASE_F, FX1, FY1, T - FASE_F + 0.01),
                                 box(FX0 - FASE_F - 0.01, FY0 - FASE_F - 0.01, T, FX1 + FASE_F + 0.01, FY1 + FASE_F + 0.01, T + 0.01)])
    loch = box(LOCH_X[0], LOCH_Y0, Z_LIP - 0.1, LOCH_X[1], LOCH_Y1, T + 1)
    e = FASE_E
    steg_fase = keil_x(WAND - 0.5, W - WAND + 0.5, [(H - e, Z_LIP - 0.01), (H + 0.01, Z_LIP - 0.01), (H + 0.01, Z_LIP + e)])  # Einlauf hinten am oberen Steg
    nut_fase = U([keil_z(-1, Z_LIP, [(WAND + 0.01, H - e), (WAND + 0.01, H + 0.01), (WAND - e, H + 0.01)]),
                  keil_z(-1, Z_LIP, [(W - WAND - 0.01, H - e), (W - WAND + e, H + 0.01), (W - WAND - 0.01, H + 0.01)])])
    nfc = ext_xz(nfc_schacht_profil(), SY_E, STOP_Y + 0.5) + M.cyl_z(W / 2, NFC_Y, 0, SCH_T + BETT_T, NFC_R)   # Schacht + Bett
    alt, M.RILLE_T = M.RILLE_T, RILLE_T
    rille = M.karte_rille()
    M.RILLE_T = alt
    c = c - U([win, win_f, loch, steg_fase, nut_fase, nfc, rille, M.karte_fase(),
               vorderfase(umriss(), T, FASE_A)])
    return c + nfc_noppe()


# --- Schiebeplatte ---------------------------------------------------------------------------------------------
NASE_X = (W / 2 - NASE_B / 2, W / 2 + NASE_B / 2)
RILLEN_Y = (47.5, 50.5, 53.5)          # Griffrillen hinten (Daumen schiebt die Platte nach oben)


def platte_profil(sp):
    """(x, z) Querschnitt der Platte: Rückseite bündig, Kanten mit 45°-Schräge unter dem Dach der Nut."""
    xs, xt = XR + sp, WAND + sp
    zb = lambda x: DACH_Z - (x - WAND) + SPIEL_DACH * math.sqrt(2)
    zf, cb = Z_LIP - SPIEL_Z, 0.3
    pts = [(xs + cb, 0), (W - xs - cb, 0), (W - xs, cb), (W - xs, zb(xs)), (W - xt, zb(xt)), (W - xt, zf),
           (xt, zf), (xt, zb(xt)), (xs, zb(xs)), (xs, cb)]
    return poly(pts)


def schiebeplatte(sp=None):
    sp = SPIEL if sp is None else sp
    zf = Z_LIP - SPIEL_Z
    p = ext_xz(platte_profil(sp), STOP_Y, H)
    e = 0.3
    weg = [box(PX0, PY0, zf - MULDE_T, PX1, PY1, T),                                   # Mulde fürs Papier
           box(BALKEN_X[0], SY0, -1, BALKEN_X[1], BY0, T),                              # Schlitz
           box(BALKEN_X[0], BY0, BALKEN_T, BALKEN_X[1], H + 1, T),                       # Federbalken vorne dünner
           keil_x(-1, W + 1, [(STOP_Y - 0.01, zf - e), (STOP_Y - 0.01, zf + 0.01), (STOP_Y + e, zf + 0.01)]),   # Einlauf vorne
           keil_x(-1, W + 1, [(STOP_Y - 0.01, -0.01), (STOP_Y - 0.01, 0.3), (STOP_Y + 0.3, -0.01)]),            # Einlauf hinten
           keil_x(-1, W + 1, [(H + 0.01, -0.01), (H + 0.01, 0.3), (H - 0.3, -0.01)])]                          # Oberkante hinten
    weg += [box(20, y - 0.5, -1, 50, y + 0.5, 0.4) for y in RILLEN_Y]
    p = p - U(weg)
    return p + nase()


def nase():
    """Rastnase: unten steil, ab z 3,0 45°-Rampe (Einschieben), Haltefläche oben senkrecht (90°), oben 0,85 mm flach."""
    return keil_x(NASE_X[0], NASE_X[1], [(NY0 - 0.01, BALKEN_T - 0.01), (NY_H, BALKEN_T - 0.01), (NY_H, NZ_TOP),
                                         (NY0 + NASE_STEIL + (NZ_TOP - Z_LIP), NZ_TOP), (NY0 + NASE_STEIL, Z_LIP)])


def papier(t, dx=0.0, dy=0.0, a=None, sp=None):
    """Papier in der Mulde (Dicke t, Kantenlänge a), um dx/dy aus der Mitte verschoben."""
    sp = SPIEL if sp is None else sp
    a = PAPIER if a is None else a
    z0 = Z_LIP - SPIEL_Z - MULDE_T
    cx, cy = W / 2 + dx, (PY0 + PY1) / 2 + dy
    return box(cx - a / 2, cy - a / 2, z0, cx + a / 2, cy + a / 2, z0 + t)


def rahmen_druck(m):
    """Vorderseite nach unten (Drehung um y, keine Spiegelung)."""
    return m.rotate([0, 180, 0]).translate([W, 0, T])


def platte_druck(m):
    b = m.bounding_box()
    return m.translate([0, -b[1], 0])


def stl(m, path):
    import numpy as np, trimesh
    mm = m.to_mesh()
    trimesh.Trimesh(np.asarray(mm.vert_properties)[:, :3], np.asarray(mm.tri_verts), process=False).export(path)



def bauen(out="out"):
    import os
    os.makedirs(out, exist_ok=True)
    dateien = {
        "14_karte_rahmen_orange.stl": rahmen_druck(karte_rahmen()),
        "15_karte_schiebeplatte_orange.stl": platte_druck(schiebeplatte()),
        "16_karte_nfc_deckel_orange.stl": platte_druck(nfc_deckel().translate([0, 0, -(SCH_T - DK_T)])),
    }
    for n, m in dateien.items():
        stl(m, os.path.join(out, n))
    return dateien


if __name__ == "__main__":
    for n, m in bauen().items():
        b = m.bounding_box()
        print(f"{n}: {m.volume() / 1000 * 1.27:.1f} g PETG (voll), {b[3]-b[0]:.1f} × {b[4]-b[1]:.1f} × {b[5]-b[2]:.2f} mm")
