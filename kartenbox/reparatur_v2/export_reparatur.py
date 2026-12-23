"""Druckdateien, Zusammenbau, Ansichten und Schichtprüfung. Aufruf: python3 export_reparatur.py (danach check_reparatur.py nicht nötig)"""
import os, sys, glob
import numpy as np
import reparatur as R
from reparatur import V, D
sys.path.insert(0, os.path.join(R.HERE, ".."))
import export as EX
import gegenpruefung as G
OUT, DR = os.path.join(R.HERE, "out"), os.path.join(R.HERE, "out", "druck")

parts = [("aussen", R.outer_frame(), "R1_aussenrahmen.stl"), ("innen", R.inner_bar(), "R2_innenleiste.stl"), ("einsatz", R.insert(), "R3_fangplatte.stl"),
         ("lasche", R.clip_free()[0], "R4a_klemmlasche.stl"), ("lasche_b", R.clip_free(0.6)[0], "R4b_klemmlasche_mehr_hoehenluft_KERBE.stl"), ("stift", R.clip_pin(), "R5_stift.stl"), ("block", R.block(), "R6_gegenblock.stl")]
for n, m, f in parts:
    EX.stl(R.orient(n, m), os.path.join(DR, f))
# alles auf einer Platte: je 2 Laschen, Stifte (Ersatz)
pos = [("aussen", 0, 0), ("innen", 0, 32), ("einsatz", 0, -34), ("lasche", 66, 16), ("lasche_b", 66, -16), ("stift", -56, 8), ("stift", -56, -8), ("block", -58, 32)]
d = {n: m for n, m, _ in parts}
plate = R.V.Manifold.batch_boolean([R.orient(n, d[n]).translate([x, y, 0]) for n, x, y in pos], R.ADD)
EX.stl(plate, os.path.join(DR, "R0_reparatursatz_komplett_eine_platte.stl"), len(pos))
tausch = R.V.Manifold.batch_boolean([R.orient(n, d[n]).translate([x, y, 0]) for n, x, y in (("einsatz", 0, 0), ("lasche", 0, 28), ("lasche_b", 0, -28))], R.ADD)
EX.stl(tausch, os.path.join(DR, "R0c_TAUSCH_fangplatte_und_2_laschen.stl"), 3)
print("Tauschteile", [round(v, 1) for v in tausch.bounding_box()], round(tausch.volume() / 1000 * 1.27, 1), "g")
b = plate.bounding_box(); print("Platte", [round(v, 1) for v in b], "g massiv", round(plate.volume() / 1000 * 1.27, 1))
EX.COL.update({"einsatz": (236, 220, 191), "rahmen": (236, 220, 191)})
txt = ["", "## 9. Schichtprüfung der fertigen STL (0,2 mm, wie im Slicer)"]
for f in sorted(glob.glob(os.path.join(DR, "R[1-6]*.stl"))):
    free, thin, n = G.analyse(f)
    txt.append(f"- **{os.path.basename(f)}** ({n} Schichten): frei {sum(a for _, a, _ in free):.0f} mm², größte Schicht {max([a for _, a, _ in free] or [0]):.1f} mm² {[(round(float(z), 1), round(a, 1)) for z, a, _ in free][:8]}; schmal {sum(a for _, a in thin):.0f} mm²")
print("\n".join(txt))
rep = os.path.join(OUT, "PRUEFBERICHT.md")
body = open(rep).read().split("\n## 9.")[0].rstrip("\n") + "\n"
open(rep, "w").write(body + "\n".join(txt) + "\n")
