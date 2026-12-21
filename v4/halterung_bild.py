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
    """Gurtband (Darstellung): Ende doppelt von oben in die Gurttasche, Strang nach oben."""
    y0, y1, yb = H.tasche_y()
    zb = H.Z_TOP - H.TASCHE["tief"]
    g = Manifold()
    for xc in H.TASCHE_X:
        x0, x1 = xc - 12.5, xc + 12.5
        g = g + M.box(x0, y1 - 1.6, zb + 1, x1, y1 - 0.2, H.Z_TOP + 60) + M.box(x0, y0 + 0.2, zb + 1, x1, y0 + 1.6, H.Z_TOP - 4)
    return g


def schrauben():
    y0, y1, yb = H.tasche_y()
    sc = H.SCHRAUBE
    k = Manifold()
    for xc in H.TASCHE_X:
        for dz in sc["z_ab_oben"]:
            k = k + M.cyl_y(yb - 0.6, yb - 0.05, xc, H.Z_TOP - dz, sc["kopf"] / 2)
    return k


def main():
    h = H.halterung()
    bt = K.box_teile()
    gr_b, gr_o = M.gitter()
    box = [(bt["Korpus"], BEIGE, None), (bt["Boden"], BEIGE, None), (gr_b, BEIGE, None), (gr_o, ORANGE, None),
           (bt["Drehknopf"], ORANGE, None), (bt["Ein-Taste"], ORANGE, None), (bt["Karte"], ORANGE, None)]
    lid_o, lid_b = M.deckel()
    box += [(lid_o, ORANGE, None), (lid_b, BEIGE, None)]
    g = (gurt(), BLAU, None)
    alle = box + [(h, SCHALE, None), g, (schrauben(), (25, 25, 27), None)]
    a = render(alle, 14, -34, size=760, scale=1.9, center=(70, 68, 85))
    b = render(alle, 16, 148, size=520, scale=1.4, center=(70, 75, 95), light=(0.5, 0.7, 0.8))
    c = render([(h, SCHALE, None)], 24, -34, size=520, scale=1.5, center=(70, 70, 65))
    cut = M.box(-50, -60, -20, H.TASCHE_X[0], 220, 260)
    sch = [(m ^ cut, col, tg) for (m, col, tg) in box] + [(h ^ cut, SCHALE, None), (gurt() ^ cut, BLAU, None)]
    d = render(sch, 2, -90, size=620, scale=1.65, center=(70, 70, 75), light=(0.7, -0.3, 0.6))
    W_, H_ = 1400, 1300
    cv = Image.new("RGB", (W_, H_), (245, 241, 234))
    cv.paste(a, (0, 60)); cv.paste(b, (820, 60)); cv.paste(c.resize((440, 440)), (20, 820)); cv.paste(d, (720, 600))
    dr = ImageDraw.Draw(cv)
    ft, fs = ImageFont.truetype(FONTB, 30), ImageFont.truetype(FONT, 19)
    dr.text((30, 18), "Peppa Box – Halterung fürs Auto (17_halterung_auto_PETG.stl)", fill=(50, 44, 38), font=ft)
    dr.text((830, 70), "von hinten: Gurtenden verschraubt (Köpfe zur Lehne)", fill=(110, 100, 90), font=fs)
    dr.text((40, 810), "Schale allein", fill=(110, 100, 90), font=fs)
    dr.text((740, 610), "Schnitt durch die linke Gurttasche", fill=(110, 100, 90), font=fs)
    notiz = ["Lippe hinten oben", "2 Gurttaschen, je 2 Schrauben", "Rückwand, 2 Fenster", "Federzunge + Nase",
             "Querriegel vorne", "Abstandsleiste unten"]
    for i, n in enumerate(notiz):
        dr.text((480, 880 + 30 * i), "– " + n, fill=(70, 62, 54), font=fs)
    p = os.path.join(OUT, "halterung_ansicht.png")
    cv.save(p)
    print(p)


if __name__ == "__main__":
    main()
