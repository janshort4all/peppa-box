"""Prüfung des Reparatursatzes an Basis v2 und Deckel v2 ohne Zunge. Schreibt out/PRUEFBERICHT.md. Aufruf: python3 check_reparatur.py"""
import math, os, sys
import numpy as np
import trimesh
import reparatur as R
from reparatur import V, D, box

OUT = os.path.join(R.HERE, "out")
LINES, FAILS = [], []
RHO, E, MU = 1.27, 1800.0, 0.3        # ANNAHMEN PETG


def say(s=""):
    LINES.append(s); print(s)


def ok(c, t):
    say(("OK    " if c else "FEHLER ") + t)
    if not c:
        FAILS.append(t)


def vol(m):
    return 0.0 if m.is_empty() else m.volume()


def inter(a, b):
    return vol(a ^ b)


def tm(m):
    me = m.to_mesh()
    return trimesh.Trimesh(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts), process=False)


base, inl, lid = R.base_drilled(), V.inlay(), R.lid_broken()
aus, inn, ins, clip, pin = R.outer_frame(), R.inner_frame(), R.insert(), R.clip(), R.clip_pin()
scr = R.screws()
cards = V.cards_stack(V.card_mesh())
say("# Prüfbericht Reparatursatz Verschluss (automatisch erzeugt von reparatur_v2/check_reparatur.py)")
say(); say("Ausgang: Modell v2, Fenster 32 × 18 mm. Das echte Fenster ist nicht nachgemessen.")
say(); say("## 1. Netze")
for n, m in (("Außenrahmen", aus), ("Innenrahmen", inn), ("Rasteinsatz", ins), ("Lasche (gedruckt, vorgebogen)", R.clip_free()[0]), ("Stift", pin)):
    t = tm(m)
    ok(t.is_watertight and len(m.decompose()) == 1, f"{n}: wasserdicht, ein Körper, {vol(m) / 1000 * RHO:.1f} g massiv")

say(); say("## 2. Geschlossen (Überschneidung mm³)")
frame = aus + inn
for n, a, b in (("Außenrahmen ↔ Deckel", aus, lid), ("Innenrahmen ↔ Deckel", inn, lid), ("Außen- ↔ Innenrahmen", aus, inn), ("Außenrahmen ↔ Basis", aus, base),
                ("Außenrahmen ↔ Einsatz", aus, ins), ("Innenrahmen ↔ Inlay", inn, inl), ("Innenrahmen ↔ 30 Karten", inn, cards), ("Innenrahmen ↔ Basis", inn, base),
                ("Lasche ↔ Basis", clip, base), ("Lasche ↔ Einsatz", clip, ins), ("Lasche ↔ Außenrahmen", clip, aus),
                ("Lasche ↔ Deckel", clip, lid), ("Stift ↔ Lasche", pin, clip), ("Schrauben ↔ Deckel", scr, lid), ("Schrauben ↔ Innenrahmen", scr, inn),
                ("Schrauben ↔ Stift", scr, pin), ("Schrauben ↔ Lasche", scr, clip), ("Einschubbahn Stiftkopf ↔ Dome", R.cyl_x(D.CHEEK_X1, 40, D.Y_PIN, D.Z_CPIN, 3.2), aus)):
    v = inter(a, b)
    lim = 1.5 if n.endswith("↔ Deckel") and "rahmen" in n else 0.05   # Wandwölbung 0,1 mm: Rahmen liegt an, federt
    ok(v < lim, f"{n}: {v:.3f}")
v = inter(pin, aus); p = math.pi / 4 * (V.PIN_D ** 2 - V.HOLE_PRESS ** 2) * D.CHEEK_W
ok(v < 1.4 * p + 1, f"Stift ↔ Außenrahmen: {v:.1f} = gewollte Pressung im linken Lager (rechnerisch {p:.1f})")
tip = R.YI + R.T_I - 0.3 - R.SCR_L
eng = (R.YO) - tip
front = tm(aus).vertices[:, 1].min()
say(f"Schraube 3,0 × 12: {eng:.1f} mm Gewinde im Außenrahmen; Spitze {tip - front:.1f} mm hinter der Vorderkante der Lager")
ok(eng >= 6.0, "Gewindelänge ≥ 6 mm (2 × Durchmesser)")
v = inter(ins, base)
ok(0.3 < v < 6, f"Einsatz ↔ Basis: {v:.2f} mm³ = gewollte Pressung der 4 Quetschrippen (je Seite {D.X_INS + R.RIB - V.TW / 2 - V.REC_SIDE:.2f} mm)")
rib = v
for x, z in R.SCREWS[2:]:
    g = R.cyl_y(x, z, tip, R.YO - 0.7, 1.25 + 1.5) - R.cyl_y(x, z, tip - 1, R.YO, 1.3)
    ok(vol(g - aus) < 0.05, f"Wand um das Kernloch der Sicherungsschraube x {x:+.1f}: ≥ 1,5 mm")
ring = R.cyl_y(R.X_SCR, R.Z_SCR, tip, R.YO - 0.7, 1.25 + 1.5) - R.cyl_y(R.X_SCR, R.Z_SCR, tip - 1, R.YO, 1.3)
ok(vol(ring - aus) < 0.05, "Wand um das Kernloch überall ≥ 1,5 mm")

es, blk = R.e_screws(), R.block()
for n, o in (("Basis", base), ("Inlay", inl), ("30 Karten", cards), ("Außenrahmen", aus), ("Innenrahmen", inn), ("Lasche", clip)):
    ok(inter(es, o) + inter(blk, o) < 0.05, f"Einsatzschrauben und Gegenblock ↔ {n}: {inter(es, o) + inter(blk, o):.3f}")
ok(inter(es, ins) < 0.05, f"Einsatzschrauben ↔ Einsatz: {inter(es, ins):.3f}")
t = tm(blk); ok(t.is_watertight and len(blk.decompose()) == 1, f"Gegenblock: wasserdicht, ein Körper, {vol(blk) / 1000 * RHO:.1f} g massiv")
eg = R.Y_ETIP - R.Y_BW
ok(eg >= 6, f"Einsatzschrauben 3,0 × 12: {eg:.1f} mm Gewinde im Gegenblock")
ok(R.Y_BW + R.BL_D - R.Y_ETIP - 0.8 >= 1.2, f"Spitzen verdeckt, dahinter {R.Y_BW + R.BL_D - R.Y_ETIP - 0.8:.1f} mm Material")
for q in (-R.X_E, R.X_E):
    g = R.cyl_y(q, R.Z_E, R.Y_BW + 0.7, R.Y_ETIP, 1.25 + 2.0) - R.cyl_y(q, R.Z_E, R.Y_BW, R.Y_ETIP + 1, 1.3)
    ok(vol(g - blk) < 0.05, f"Wand um das Kernloch x {q:+.1f}: ≥ 2 mm")
w = max(inter(blk.translate([0, dy, 0]), inl) + inter(blk.translate([0, dy, 0]), base) for dy in np.arange(0, 12, 0.5))
ok(w < 0.05, f"Gegenblock bei eingesetztem Inlay von hinten ansetzbar: {w:.3f}")
w = max(inter(blk.translate([0, 12, dz]), inl) for dz in np.arange(0, 60, 1.0))
ok(w < 0.05, f"Gegenblock von oben ins Kartenfach einführbar: {w:.3f}")
lm = max(inter(V.rot_lid(aus + inn + clip + scr, a), blk) + inter(V.rot_lid(aus + inn + clip + scr, a), es) for a in range(0, 97, 1))
ok(lm < 0.05, f"Deckel, Rahmen und Lasche schwenken frei an Block und Schrauben vorbei: {lm:.3f}")
_c = cards ^ V.box(-30, R.YO, 60, 30, R.YO + 80, 80)
say(f"Gegenblock steht {R.BL_D:.1f} mm ins Kartenfach vor; vorderste Karte dort {(_c.bounding_box()[1] - R.Y_BW - R.BL_D):.0f} mm hinter dem Block")
F_e = 2 * 3.0 * 1.9 * 15
ok(F_e > 100, f"Halt des Einsatzes nach oben: 2 Schrauben auf Lochleibung ca. {F_e:.0f} N (15 MPa angenommen), dazu Zahn und Schürze")
F_z = 2 * math.pi * 3.0 * eg * 0.5 * 8
say(f"Halt nach vorn: Gewinde im PETG rechnerisch ca. {F_z:.0f} N (8 MPa auf halber Fläche angenommen, quer zu den Schichten)")

say(); say("## 3. Einbauwege")
w = max(inter(ins.translate([0, -dy, 0]), base) for dy in np.arange(0.5, 6, 0.5)); ok(w < rib + 0.1, f"Einsatz waagerecht von vorn, nur die Rippen klemmen: {w:.2f}")
w = max(inter(inn.translate([0, dy, 0]), lid) for dy in np.arange(0.2, 12, 0.4)); ok(w < 1.5, f"Innenrahmen von innen: {w:.3f}")
w = max(inter(pin.translate([dx, 0, 0]), aus - R.bearings()) + inter(pin.translate([dx, 0, 0]), clip) for dx in range(1, 40)); ok(w < 0.05, f"Stift von rechts: {w:.3f}")

say(); say("## 4. Deckelschwenk (1°-Schritte)")
ins0 = ins ^ box(-D.X_INS, -200, 0, D.X_INS, 200, 200)      # Einsatz ohne Quetschrippen (die liegen verpresst in der Mulde)
moving, still = aus + inn + scr, base + ins0
w = wc = 0
for a in range(1, 97):
    L = V.rot_lid(moving, a)
    w = max(w, inter(L, still), inter(L, inl)); wc = max(wc, inter(L, cards))
ok(w < 0.05, f"Rahmen schwenkt 0–96° frei an Basis, Einsatz, Inlay: {w:.3f}")
ok(wc < 0.05, f"Rahmen berührt die 30 Karten nicht: {wc:.3f}")
hz = box(-10, -90, D.Z_HC - 8, 10, R.YO + D.HOOK_D + 1, 80)
w, hd = 0, []
for a in range(1, 97):
    h = V.rot_lid(clip, a) ^ (still + inl)
    if not h.is_empty():
        k = h ^ hz
        w = max(w, vol(h) - vol(k))
        if not k.is_empty():
            b = k.bounding_box(); hd.append(b[4] - b[1])
ok(w < 0.05, f"Lasche außer am Haken frei: {w:.3f}")
say(f"Haken muss beim Schließen {max(hd):.2f} mm ausweichen"); ok(max(hd) <= D.HOOK_D + D.CL_GAP + 0.3, "Federweg wie ausgelegt")
# senkrecht stehende Karten vorn (schlechtester Fall): Abstand Innenrahmen zur Fachwand
over = (R.YI + R.T_I) - V.Y_FI + V.BY
say(f"Innenrahmen steht innen {R.T_I} mm vor der Deckelwand, das sind {(R.YI + R.T_I) - (R.YI + V.G_I + V.IW):.1f} mm über die Fachwand hinaus (Karten haben dort {V.FS:.0f} mm Luft)")

say(); say("## 5. Toleranzen")
for dy, t in ((0.3, "Deckel 0,3 mm weiter hinten"), (-0.5, "Deckel 0,5 mm weiter vorn")):
    m = (aus + inn).translate([0, dy, 0])
    ok(inter(m, base) + inter(m, ins) + inter(m, inl) < 0.05, f"{t}: Rahmen bleibt frei")
for dx in (-0.5, 0.5):
    m = (aus + inn).translate([dx, 0, 0]); ok(inter(m, base + ins) < 0.05, f"Rahmen {dx:+.1f} mm seitlich versetzt: frei")
rest = V.Z_ROOT - R.Z_B1
ok(inter(inn, R.lid_broken(rest - 0.3)) < 1.5, f"Rest der alten Zunge bis {rest - 0.3:.1f} mm unter der Bruchlinie stört nicht")
cover = R.Z_P1 - 4 - V.Z_ROOT
say(f"Reißt das Fenster höher aus, deckt der Rahmen noch {cover:.0f} mm mehr ab. Zulässiges Fenster: Breite mindestens {2 * R.BOSS_X + .4:.1f}, Höhe {R.Z_B1 + .3 - V.P:.1f} bis {R.Z_P1 - 5 - V.P:.0f} mm")
eng_t = V.GROOVE_D - 0.2
ok(eng_t - R.SET_BACK >= 0.35, f"Einsatz kann unter Zug nur {R.SET_BACK} mm bis zur Schürze ausweichen, Zahn bleibt {eng_t - R.SET_BACK:.1f} mm in der Rastnut")
ok(eng_t - R.SET_BACK - 0.3 > 0, f"auch bei 0,3 mm Spiel im Scharnier nach vorn: noch {eng_t - R.SET_BACK - 0.3:.1f} mm (dazu die Klemmung der Rippen)")

say(); say("## 6. Kräfte (gerechnet, ANNAHMEN: E = 1800 MPa, Reibung 0,3)")
py, pz = D.clip_pivot(); t, b = D.CL_T, D.CL_W; I = b * t ** 3 / 12
Lh, Lg, Lp = pz - (D.Z_HC - D.HOOK_FLAT / 2), pz - (D.Z_GRIP + 2.9), pz - (D.Z_PAD + 0.75)
d = R.clip_free()[1]; P0 = 3 * E * I * d / Lp ** 3; dh = D.HOOK_D + 0.2
Po = dh * 6 * E * I / (Lh ** 2 * (3 * Lg - Lh)) + P0 * Lp / Lg
eps = Po * Lg * t / 2 / I / E
say(f"Feder {b:.0f} × {t} mm, Wurzel → Haken {Lh:.1f} mm")
ok(3 <= Po <= 9, f"Öffnen an der Griffnase ca. {Po:.1f} N")
ok(eps <= 0.010, f"Dehnung der Feder beim Öffnen {eps * 100:.2f} % (deckel_fuer_v2 hatte 1,2 %)")
Ph = 3 * E * I * dh / Lh ** 3 + P0 * Lp / Lh; ta = math.tan(math.radians(D.LEAD_ANG)); Wc = Ph * (MU + ta) / (1 - MU * ta)
ok(Wc <= 15, f"Schließen ca. {Wc:.0f} N")
thin = min(vol(clip ^ box(-7, -90, z, 7, R.YO - D.CL_GAP, z + 0.05)) / 14 / 0.05 for z in np.arange(58, D.Z_BLK0, 0.25))
prof = R.V.CrossSection([V._ccw(R.clip_profile())]); op = prof.offset(-0.7, R.V.manifold3d.JoinType.Round if hasattr(R.V, "manifold3d") else __import__("manifold3d").JoinType.Round)
ok(len(op.decompose()) == 1, f"Lasche nirgends dünner als 1,4 mm (dünnste Stelle ist die Feder, {thin:.1f} mm)")
tipm = tm(clip ^ box(-8, R.YO + 0.01, D.Z_HC - 6, 8, R.YO + 5, D.Z_HC + 0.01)); _, dm, _ = trimesh.proximity.closest_point(tm(base), tipm.vertices)
hook_in = d * Lh / Lp - d * Lh ** 2 * (3 * Lp - Lh) / (2 * Lp ** 3)
ok(dm.min() - hook_in > 0.1, f"Haken hat in der Fingermulde {dm.min() - hook_in:.2f} mm Luft (Vorspannung eingerechnet)")
F_card = (vol(cards) / 1000 * RHO + vol(lid) / 1000 * RHO + 25) / 1000 * 9.81
say(f"Last mit der Box auf dem Kopf: 30 Karten und Deckel höchstens {F_card:.0f} N, am Verschluss etwa die Hälfte = {F_card / 2:.0f} N")
F_fr = 2 * MU * 2 * 50
say(f"Klemmung: 2 Schrauben mit je 50 N Restkraft (ANNAHME, PETG kriecht) halten an beiden Seiten der Wand {F_fr:.0f} N gegen Verschieben")
ok(F_fr > 2.5 * F_card / 2, f"Klemmung allein trägt das {F_fr / (F_card / 2):.1f}-Fache; ohne Sicherungsschrauben")
F_hole = 2 * 3.0 * V.T * 15
ok(F_hole > 100, f"Mit den 2 Sicherungsschrauben durch die Deckelwand: Formschluss, Lochleibung ca. {F_hole:.0f} N (15 MPa angenommen)")
edge = R.X_S2 - 1.5 - V.TW / 2 - V.SLOT
ok(edge >= 2.5, f"Bohrung {edge:.1f} mm neben dem Fenster, {R.Z_S2 - 1.5 - V.P:.1f} mm über der Deckelunterkante")
Fh, Fp, Ft = D.HOOK_W * 1.5 * 15, 2 * math.pi * 4 * 10, 2 * D.X_INS * 1.5 * 10
say(f"Tragkraft: Haken {Fh:.0f} N, Stift {Fp:.0f} N, Zahn {Ft:.0f} N (10–15 MPa angenommen)")
say(); say("## 7. Ergebnis"); say("Alle Prüfungen bestanden." if not FAILS else "NICHT bestanden:\n" + "\n".join("- " + f for f in FAILS))
open(os.path.join(OUT, "PRUEFBERICHT.md"), "w").write("\n".join(LINES) + "\n")
sys.exit(1 if FAILS else 0)
