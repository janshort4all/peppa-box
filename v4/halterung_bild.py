"""Bilder zur Halterung fürs Auto: out/halterung_ansicht.png (Ansichten + Schnitt durch die Mitte)."""
import os, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
from manifold3d import Manifold

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "v3"))
import model as M
import halterung as H
import halterung_check as K
from concept3 import render, C

OUT = os.path.join(HERE, "out")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONTB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
BEIGE, ORANGE, BLAU = C["beige"], C["orange"], (34, 48, 92)
SCHALE = (222, 208, 184)


def gurt():
    """Gurtband (Darstellung) je Schnalle: tragender Strang außen von oben, durch den oberen Schlitz hinein, hinter dem Mittelsteg
    herunter, durch den unteren Schlitz heraus, außen am Mittelsteg hoch und als loses Ende unter dem tragenden Strang nach oben."""
    k = H.SCHNALLE
    zT0, zM1, zM0, zB = H.schnalle_z()
    yb = H.YA + H.ABST
    d = 1.2
    g = Manifold()
    for xc in H.SCHNALLE_X:
        x0, x1 = xc - 12.5, xc + 12.5
        trag = M.box(x0, yb + d + 0.2, zT0 + 0.5, x1, yb + 2 * d + 0.2, H.Z_TOP + 60)
        rein = Manifold.hull(M.box(x0, yb + d + 0.2, zT0 + 0.5, x1, yb + 2 * d + 0.2, zT0 + 1.5) + M.box(x0, H.YA + 0.5, zM1 + 0.3, x1, H.YA + 1.7, zM1 + 1.5))
        innen = M.box(x0, H.YA + 0.5, zM0 - 1.5, x1, H.YA + 1.7, zM1 + 1.5)
        raus = M.box(x0, H.YA + 0.5, zB + 0.3, x1, yb + 1.2, zB + 1.5)
        aussen = M.box(x0, yb + 0.1, zB + 0.3, x1, yb + 1.2, H.Z_TOP + 45)
        g = g + trag + rein + innen + raus + aussen
    return g


def main():
    h = H.halterung()
    bt = K.box_teile()
    gr_b, gr_o = M.gitter()
    box = [(bt["Korpus"], BEIGE, None), (bt["Boden"], BEIGE, None), (gr_b, BEIGE, None), (gr_o, ORANGE, None),
           (bt["Drehknopf"], ORANGE, None), (bt["Ein-Taste"], ORANGE, None), (bt["Karte"], ORANGE, None)]
    lid_o, lid_b = M.deckel()
    box += [(lid_o, ORANGE, None), (lid_b, BEIGE, None)]
    g = (gurt(), BLAU, None)
    alle = box + [(h, SCHALE, None), g]
    a = render(alle, 14, -34, size=760, scale=1.9, center=(70, 68, 85))
    b = render(alle, 16, 148, size=520, scale=1.4, center=(70, 75, 95), light=(0.5, 0.7, 0.8))
    c = render([(h, SCHALE, None)], 24, -34, size=520, scale=1.5, center=(70, 70, 65))
    cut = M.box(-50, -60, -20, H.SCHNALLE_X[0], 220, 260)
    sch = [(m ^ cut, col, tg) for (m, col, tg) in box] + [(h ^ cut, SCHALE, None), (gurt() ^ cut, BLAU, None)]
    d = render(sch, 2, -90, size=620, scale=1.65, center=(70, 70, 75), light=(0.7, -0.3, 0.6))
    W_, H_ = 1400, 1300
    cv = Image.new("RGB", (W_, H_), (245, 241, 234))
    cv.paste(a, (0, 60)); cv.paste(b, (820, 60)); cv.paste(c.resize((440, 440)), (20, 820)); cv.paste(d, (720, 600))
    dr = ImageDraw.Draw(cv)
    ft, fs = ImageFont.truetype(FONTB, 30), ImageFont.truetype(FONT, 19)
    dr.text((30, 18), "Peppa Box – Halterung fürs Auto (17_halterung_auto_PETG.stl)", fill=(50, 44, 38), font=ft)
    dr.text((830, 70), "von hinten: Gurtenden in den eingebauten Schnallen", fill=(110, 100, 90), font=fs)
    dr.text((40, 810), "Schale allein", fill=(110, 100, 90), font=fs)
    dr.text((740, 610), "Schnitt durch die linke Schnalle", fill=(110, 100, 90), font=fs)
    notiz = ["Lippe hinten oben", "2 eingebaute Spannschnallen", "Rückwand, 2 Fenster", "Federzunge + Nase",
             "Querriegel vorne", "Abstandsleiste unten"]
    for i, n in enumerate(notiz):
        dr.text((480, 880 + 30 * i), "– " + n, fill=(70, 62, 54), font=fs)
    p = os.path.join(OUT, "halterung_ansicht.png")
    cv.save(p)
    print(p)


if __name__ == "__main__":
    main()


def schnalle_schnitt():
    """out/halterung_schnalle_schnitt.png: Schnitt durch die linke Schnalle mit Gurtweg (zum Einfädeln)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    t = H.netz(H.halterung())
    zT0, zM1, zM0, zB = H.schnalle_z()
    yb, YA = H.YA + H.ABST, H.YA
    fig, ax = plt.subplots(figsize=(7.5, 7.5))
    sec = t.section(plane_origin=[H.SCHNALLE_X[0], 0, 0], plane_normal=[1, 0, 0])
    from matplotlib.path import Path
    from matplotlib.patches import PathPatch
    verts, codes = [], []
    for e in sec.discrete:
        yz = e[:, 1:3]
        verts += yz.tolist()
        codes += [Path.MOVETO] + [Path.LINETO] * (len(yz) - 2) + [Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(verts, codes), fc=(0.87, 0.82, 0.72), ec=(0.35, 0.3, 0.25), lw=1))
    blau = (0.13, 0.19, 0.36)
    k = H.SCHNALLE
    trag = [(yb + 1.9, 165), (yb + 1.9, zT0 + 0.8), (yb - 1.0, zT0 - 1.2), (YA + k["c"] - 1.6, zM1 - 0.6), (YA + k["c"] - 1.6, zM0 - 0.4),
            (YA + k["c"] - 0.4, zM0 - 1.6), (yb - 0.4, zM0 - 1.6), (yb + 0.7, zM0 - 0.4), (yb + 0.7, 160)]
    ax.plot([q[0] for q in trag], [q[1] for q in trag], color=blau, lw=3.2, solid_capstyle="round", solid_joinstyle="round")
    ax.annotate("", xy=(yb + 1.9, 156), xytext=(yb + 1.9, 163), arrowprops=dict(arrowstyle="<-", color=blau, lw=1.5))
    kw = dict(fontsize=10.5, color=(0.25, 0.22, 0.2))
    ax.text(yb + 4.0, 162, "von den Stangen (trägt)", **kw)
    ax.text(yb + 4.0, 152, "loses Ende, liegt unter\ndem tragenden Strang", **kw)
    ax.text(yb + 4.0, zT0 - 3.0, "hier klemmt der tragende\nStrang das lose Ende", **kw)
    ax.text(YA - 17.0, (zM0 + zM1) / 2, "Rückwand\n(zur Box)", **kw)
    ax.text((YA + H.SCHNALLE["c"] + yb) / 2, (zM0 + zM1) / 2 - 1.5, "Mittel-\nsteg", ha="center", fontsize=9, color=(0.25, 0.22, 0.2))
    ax.text((YA + yb) / 2 + 3, (zT0 + H.Z_TOP) / 2 - 1, "oberer Steg", ha="center", **kw)
    ax.text(yb - 1, 106, "Lehne →", **kw)
    ax.text(yb + 4.0, zM0 - 9.0, "unten offen: hier kommt das\nEnde beim Einfädeln heraus", **kw)
    ax.annotate("", xy=((YA + yb) / 2 + 2, zM0 - 6), xytext=(yb + 3.5, zM0 - 7.5), arrowprops=dict(arrowstyle="->", color=(0.4, 0.36, 0.3), lw=1))
    ax.set_xlim(YA - 20, yb + 30)
    ax.set_ylim(100, 168)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("Spannschnalle im Schnitt (links, x 25): Weg des Gurtbands", fontsize=12)
    p = os.path.join(OUT, "halterung_schnalle_schnitt.png")
    fig.savefig(p, dpi=110, bbox_inches="tight")
    print(p)


if __name__ == "__main__":
    schnalle_schnitt()
