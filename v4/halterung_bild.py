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
    """Gurtband als Schlaufe: zwei Stränge aus Kanal und hinter der Brücke nach oben (Darstellung)."""
    kb, kt = H.KANAL
    x0, x1 = M.W / 2 - 12.5, M.W / 2 + 12.5
    yb = H.YA + H.ABST
    s1 = M.box(x0, H.YA + 1.2, H.BAND_Z0 - 4, x1, H.YA + 2.4, H.Z_TOP + 40)
    s2 = M.box(x0, yb + 0.2, H.BAND_Z0 + H.ABST - 2, x1, yb + 1.4, H.Z_TOP + 40)
    unten = Manifold.hull(M.box(x0, H.YA + 1.2, H.BAND_Z0 - 4, x1, H.YA + 2.4, H.BAND_Z0 - 2.8) +
                          M.box(x0, yb + 0.2, H.BAND_Z0 + H.ABST - 2, x1, yb + 1.4, H.BAND_Z0 + H.ABST - 0.8))
    return s1 + s2 + unten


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
    cut = M.box(-50, -60, -20, M.W / 2, 220, 260)
    sch = [(m ^ cut, col, tg) for (m, col, tg) in box] + [(h ^ cut, SCHALE, None), (gurt() ^ cut, BLAU, None)]
    d = render(sch, 2, -90, size=620, scale=1.65, center=(70, 70, 75), light=(0.7, -0.3, 0.6))
    W_, H_ = 1400, 1300
    cv = Image.new("RGB", (W_, H_), (245, 241, 234))
    cv.paste(a, (0, 60)); cv.paste(b, (820, 60)); cv.paste(c.resize((440, 440)), (20, 820)); cv.paste(d, (720, 600))
    dr = ImageDraw.Draw(cv)
    ft, fs = ImageFont.truetype(FONTB, 30), ImageFont.truetype(FONT, 19)
    dr.text((30, 18), "Peppa Box – Halterung fürs Auto (17_halterung_auto_PETG.stl)", fill=(50, 44, 38), font=ft)
    dr.text((830, 70), "von hinten: Gurtband als Schlaufe", fill=(110, 100, 90), font=fs)
    dr.text((40, 810), "Schale allein", fill=(110, 100, 90), font=fs)
    dr.text((740, 610), "Schnitt durch die Mitte (x 70)", fill=(110, 100, 90), font=fs)
    notiz = ["Lippe hinten oben", "Gurtkanal + Brücke", "Rückwand, 2 Fenster", "Federzunge + Nase",
             "Querriegel vorne", "Abstandsleiste unten"]
    for i, n in enumerate(notiz):
        dr.text((480, 880 + 30 * i), "– " + n, fill=(70, 62, 54), font=fs)
    p = os.path.join(OUT, "halterung_ansicht.png")
    cv.save(p)
    print(p)


if __name__ == "__main__":
    main()
