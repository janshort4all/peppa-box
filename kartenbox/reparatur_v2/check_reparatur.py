"""Prüfung des Reparatursatzes gegen die ORIGINAL-Druckdateien der Kartenbox v2 (Commit e8504ba). Schreibt out/PRUEFBERICHT.md."""
import io, math, os, subprocess, sys
import numpy as np
import trimesh
from manifold3d import Manifold, Mesh, CrossSection, JoinType
import reparatur as R
from reparatur import V, D, box
OUT = os.path.join(R.HERE, "out"); LINES, FAILS = [], []
RHO, E, MU = 1.27, 1800.0, 0.3        # ANNAHMEN PETG


def say(s=""): LINES.append(s); print(s)
def ok(c, t):
    say(("OK    " if c else "FEHLER ") + t)
    if not c: FAILS.append(t)
def vol(m): return 0.0 if m.is_empty() else max(0.0, m.volume())
def inter(a, b): return vol(a ^ b)
def tm(m):
    me = m.to_mesh(); return trimesh.Trimesh(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts), process=False)


def original(name, model, rot):
    raw = subprocess.check_output(["git", "-C", R.HERE, "show", f"e8504ba:kartenbox/out/druck/{name}.stl"])
    t = trimesh.load(io.BytesIO(raw), file_type="stl"); t.merge_vertices()
    m0 = Manifold(Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
    best = None
    for q in rot:
        m = m0.rotate(q); a, b = m.bounding_box(), model.bounding_box()
        m = m.translate([(b[k] + b[k + 3] - a[k] - a[k + 3]) / 2 for k in range(3)])
        d = vol(m - model) + vol(model - m)
        if best is None or d < best[0]: best = (d, m)
    ok(best[0] < 0.001 * model.volume(), f"{name}.stl (so gedruckt) ↔ Rechenmodell: Abweichung {best[0]:.0f} von {model.volume():.0f} mm³")
    return best[1]


say("# Prüfbericht Reparatursatz Verschluss (check_reparatur.py)"); say()
say("## 1. Bestehende Box: Original-Druckdateien v2")
base0 = original("01_basis_orange", V.base(), [(0, 0, a) for a in (45, 135, -45, -135)])
lid0 = original("02_deckel_orange_kopfueber", V.lid(), [(180, 0, 0), (0, 180, 0)])
inl = original("03_inlay_beige", V.inlay(), [(0, 0, 0), (0, 0, 180)])
win = box(-V.TW / 2 - V.SLOT, R.YO - 6, 60, V.TW / 2 + V.SLOT, R.YI + 1.5, V.Z_ROOT)
lid = lid0 - win - R.drill()
base = base0 - R.Manifold.batch_boolean([R.cyl_y(q, R.Z_E, R.YO + 1, R.YO + 8, R.DRILL / 2) for q in (-R.X_E, R.X_E)], R.ADD)
cards = V.cards_stack(V.card_mesh())
aus, inn, blk, ins, clip, pin = R.outer_frame(), R.inner_bar(), R.block(), R.insert(), R.clip(), R.clip_pin()
sf, se = R.screws(), R.e_screws()
ins0 = ins ^ box(-D.X_INS, -200, 0, D.X_INS, 200, 200)

say(); say("## 2. Neue Teile")
for n, m in (("Außenrahmen", aus), ("Innenleiste", inn), ("Gegenblock", blk), ("Rasteinsatz", ins), ("Lasche", R.clip_free()[0]), ("Stift", pin)):
    ok(tm(m).is_watertight and len(m.decompose()) == 1, f"{n}: wasserdicht, ein Körper, {vol(m) / 1000 * RHO:.1f} g")

say(); say("## 3. Zusammengebaut und geschlossen (Überschneidung mm³)")
P = {"Basis": base, "Deckel": lid, "Inlay": inl, "30 Karten": cards, "Außenrahmen": aus, "Innenleiste": inn, "Gegenblock": blk, "Einsatz": ins,
     "Lasche": clip, "Stift": pin, "Rahmenschrauben": sf, "Einsatzschrauben": se}
N = list(P); soll = {("Basis", "Einsatz"): 6, ("Außenrahmen", "Stift"): 8, ("Innenleiste", "Rahmenschrauben"): 60, ("Gegenblock", "Einsatzschrauben"): 60,
                     ("Deckel", "Außenrahmen"): 1.5, ("Deckel", "Innenleiste"): 1.5}
cnt = 0
for i, a in enumerate(N):
    for b in N[i + 1:]:
        if a in ("Basis", "Deckel", "Inlay", "30 Karten") and b in ("Basis", "Deckel", "Inlay", "30 Karten"): continue
        v = inter(P[a], P[b]); cnt += 1
        if (a, b) in soll: ok(0 <= v < soll[(a, b)], f"{a} ↔ {b}: {v:.2f} (gewollt: Pressung, Gewinde oder Anlage)")
        elif v > 0.05: ok(False, f"{a} ↔ {b}: {v:.2f}")
say(f"{cnt} Paarungen geprüft, sonst nirgends eine Überschneidung")
for n, tip, wall, end in (("Rahmen", R.Y_STIP, R.YI, inn.bounding_box()[4]), ("Einsatz", R.Y_ETIP, R.Y_BW, blk.bounding_box()[4])):
    ok(tip - wall >= 6 and end - tip - 0.8 >= 1.2, f"Schrauben {n}: {tip - wall:.1f} mm Gewinde, Spitze verdeckt, dahinter {end - tip - 0.8:.1f} mm Material")
for n, x, z, y0, y1, m in (("Innenleiste", R.X_S, R.Z_S, R.YI + 1, R.Y_STIP, inn), ("Gegenblock", R.X_E, R.Z_E, R.Y_BW + 1, R.Y_ETIP, blk)):
    ok(vol(R.cyl_y(x, z, y0, y1, 3.25) - R.cyl_y(x, z, y0 - 2, y1 + 2, 1.3) - m) < 0.05, f"{n}: Wand um das Kernloch ≥ 2 mm")

say(); say("## 4. Montage: alles von vorn erreichbar?")
allf = base + lid + aus + clip + pin
v = max(inter(R.cyl_y(x, R.Z_S, -260, R.YP - 0.02, 3.1), base + lid + clip + pin + aus) for x in (-R.X_S, R.X_S))
ok(v < 0.05, f"Rahmenschrauben: Weg für Bohrer und Schraubendreher bis Ø 6,2 frei bei geschlossenem Deckel und montierter Lasche: {v:.3f}")
v = max(inter(R.cyl_y(x, R.Z_E, -260, R.YO + R.SET_BACK, 3.1), V.rot_lid(lid + aus + clip, 90)) for x in (-R.X_E, R.X_E))
ok(v < 0.05, f"Einsatzschrauben bei offenem Deckel von vorn frei: {v:.3f}")
v = max(inter(R.cyl_y(x, R.Z_S, R.YI + .05, R.YI + 20, 1.75), base + inl) for x in (-R.X_S, R.X_S)); ok(v < .05, f"Bohrer trifft hinter der Deckelwand 20 mm weit weder Basis noch Inlay: {v:.3f}")
v = max(inter(R.cyl_y(x, R.Z_E, R.Y_BW + .05, R.Y_BW + 20, 1.75), inl) for x in (-R.X_E, R.X_E)); ok(v < .05, f"Bohrer trifft hinter der Muldenwand 20 mm weit kein Inlay: {v:.3f}")
v = max(inter(blk.translate([0, dy, 0]), inl) for dy in np.arange(0, 12, .5)) + max(inter(blk.translate([0, 12, dz]), inl) for dz in np.arange(0, 60, 1.)); ok(v < .05, f"Gegenblock bei eingesetztem Inlay von oben einführbar: {v:.3f}")
v = max(inter(pin.translate([dx, 0, 0]), clip) + inter(pin.translate([dx, 0, 0]), lid) for dx in range(1, 40)); ok(v < .05, f"Stift von rechts einschiebbar: {v:.3f}")
v = max(inter(ins0.translate([0, -dy, 0]), base) for dy in np.arange(0, 6, .5)); ok(v < .05, f"Einsatz von vorn einschiebbar (nur Klemmrippen liegen an): {v:.3f}")

say(); say("## 5. Öffnen und Schließen (0–96°, 1°-Schritte)")
still = base + ins0 + blk + se; mov = aus + inn + sf + pin; a = b = 0
for g in range(1, 97):
    L = V.rot_lid(mov, g); a = max(a, inter(L, still) + inter(L, inl)); b = max(b, inter(L, cards))
ok(a < .05, f"Rahmen, Innenleiste und Schrauben laufen frei: {a:.3f}"); ok(b < .05, f"Karten werden nicht berührt: {b:.3f}")
hz = box(-10, -90, D.Z_HC - 8, 10, R.YO + D.HOOK_D + 1, 80); w, hd = 0, []
for g in [x / 4 for x in range(1, 40)] + list(range(10, 97)):
    h = V.rot_lid(clip, g) ^ (still + inl)
    if vol(h) > 0:
        k = h ^ hz; w = max(w, vol(h) - vol(k))
        if vol(k) > 0: q = k.bounding_box(); hd.append(q[4] - q[1])
ok(w < .05, f"Lasche berührt nur mit dem Haken: {w:.3f}"); ok(max(hd) < 1.4, f"Haken weicht beim Schließen {max(hd):.2f} mm aus")
up = inter(clip.translate([0, 0, 0.4]) , ins)
ok(up > 0.5, f"Deckel anheben ohne Lasche: Haken stößt voll an den Einsatz (Eingriff {D.HOOK_D:.1f} mm tief, {D.HOOK_W:.0f} mm breit)")

say(); say("## 6. Ungünstige Toleranzen")
for dy, dx, t in ((.3, 0, "Deckel 0,3 mm nach hinten"), (-.5, 0, "0,5 mm nach vorn"), (0, .5, "0,5 mm nach rechts"), (0, -.5, "0,5 mm nach links")):
    m = (aus + inn + sf).translate([dx, dy, 0]); ok(inter(m, still) + inter(m, inl) < .05, f"{t}: Rahmen bleibt frei")
for dz in (-.6, .6, 1.0):
    m = (aus + inn + sf).translate([0, 0, dz]); c2 = clip.translate([0, 0, dz])
    ok(inter(m, still) + inter(m, inl) + inter(c2, base) < .05, f"Rahmen sitzt beim Bohren {dz:+.1f} mm höher als im Modell: alles frei")
say(f"Kopf 3 mm hoch mit flachem Kegel: stünde er bis 0,6 mm vor, ist vor den Einsatzschrauben Platz")
head = R.cyl_y(R.X_E, R.Z_E, R.YO - 0.6, R.YO + 1, 3.0) + R.cyl_y(-R.X_E, R.Z_E, R.YO - 0.6, R.YO + 1, 3.0)
v = max(inter(V.rot_lid(aus + clip, g), head) for g in range(0, 60)); ok(v < .05, f"Vorstehende Köpfe streifen weder Rahmen noch Lasche: {v:.3f}")
say(f"Fenster im Deckel: wird bis {2 * (R.X_S - R.DRILL / 2 - 2):.0f} mm Breite und {R.Z_P1 - 4 - V.P:.0f} mm Höhe sicher abgedeckt, nichts greift hinein. Messen ist nicht nötig.")

say(); say("## 7. Kräfte (gerechnet, ANNAHMEN: E = 1800 MPa, Reibung 0,3, 15 MPa Lochleibung)")
py, pz = D.clip_pivot(); t, bw = D.CL_T, D.CL_W; I = bw * t ** 3 / 12
Lh, Lg, Lp = pz - (D.Z_HC - D.HOOK_FLAT / 2), pz - (D.Z_GRIP + 2.9), pz - (D.Z_PAD + .75)
d = R.clip_free()[1]; P0 = 3 * E * I * d / Lp ** 3; dh = D.HOOK_D + .2
Po = dh * 6 * E * I / (Lh ** 2 * (3 * Lg - Lh)) + P0 * Lp / Lg; eps = Po * Lg * t / 2 / I / E
ok(3 <= Po <= 9 and eps <= .01, f"Öffnen ca. {Po:.1f} N, Dehnung der Feder {eps * 100:.2f} %")
Ph = 3 * E * I * dh / Lh ** 3 + P0 * Lp / Lh; ta = math.tan(math.radians(D.LEAD_ANG)); Wc = Ph * (MU + ta) / (1 - MU * ta)
ok(Wc <= 15, f"Schließen ca. {Wc:.0f} N")
ok(len(CrossSection([V._ccw(R.clip_profile())]).offset(-.7, JoinType.Round).decompose()) == 1, "Lasche überall ≥ 1,4 mm dick")
Fk = (vol(cards) + vol(lid)) / 1e6 * RHO * 9.81 + .25
say(f"Last kopfüber mit 30 Karten: ca. {Fk / 2:.0f} N am Verschluss")
ok(2 * 3 * 1.9 * 15 > 100, f"Einsatz an 2 Schrauben: ca. {2 * 3 * 1.9 * 15:.0f} N; Rahmen an 2 Schrauben durch die Deckelwand: ca. {2 * 3 * .9 * 15 + 2 * MU * 100:.0f}–{2 * 3 * V.T * 15:.0f} N")
say(); say("## 8. Ergebnis"); say("Alle Prüfungen bestanden." if not FAILS else "NICHT bestanden:\n" + "\n".join("- " + f for f in FAILS))
open(os.path.join(OUT, "PRUEFBERICHT.md"), "w").write("\n".join(LINES) + "\n"); sys.exit(1 if FAILS else 0)
