"""Bilder zur Halterung fürs Auto: out/halterung_ansicht.png (Ansichten + Schnitt durch die Gurttasche),
out/halterung_rastung_schnitt.png (Schnitt durch Nase und Spitze in der Mitte)."""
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
    geh, kab = H.ladekabel()
    kabel = (geh + kab) ^ M.box(-50, -50, H.ZB - 4, 250, 250, 300)
    alle = box + [(h, SCHALE, None), g, (schrauben(), (25, 25, 27), None), (kabel, (45, 45, 48), None)]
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
    dr.text((830, 70), "von hinten: Gurtenden verschraubt, Ladekabel steckt", fill=(110, 100, 90), font=fs)
    dr.text((40, 810), "Schale allein", fill=(110, 100, 90), font=fs)
    dr.text((740, 610), "Schnitt durch die linke Gurttasche", fill=(110, 100, 90), font=fs)
    notiz = ["Lippe hinten oben", "2 Gurttaschen, je 2 Schrauben", "Rückwand, 2 Fenster", "Federzunge + Nase mit 45°-Spitze",
             "Querriegel vorne", "Abstand zur Lehne 32,5: Leiste unten,", "Abstandsstück oben"]
    for i, n in enumerate(notiz):
        dr.text((480, 880 + 30 * i), "– " + n, fill=(70, 62, 54), font=fs)
    p = os.path.join(OUT, "halterung_ansicht.png")
    cv.save(p)
    print(p)


def rastung_schnitt():
    """Schnitt x = 70 durch Nase, Spitze und Zunge; Box an der Spitze anliegend."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.path import Path
    from matplotlib.patches import PathPatch
    plt.rcParams["font.family"] = "DejaVu Sans"
    bt = K.box_teile()
    h = H.halterung()
    an = H.NASE_SPITZE["anlage"]

    def schnitt(ax, m, fc, ec, dy=0.0):
        t = H.netz(m.translate([0, dy, 0]))
        sec = t.section(plane_origin=[70, 0, 0], plane_normal=[1, 0, 0])
        v, c = [], []
        for e in sec.discrete:
            v += e[:, 1:3].tolist()
            c += [Path.MOVETO] + [Path.LINETO] * (len(e) - 2) + [Path.CLOSEPOLY]
        ax.add_patch(PathPatch(Path(v, c), fc=fc, ec=ec, lw=0.8))

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(15, 6.2), gridspec_kw=dict(width_ratios=[1.55, 1]))
    sch = tuple(np.array(SCHALE) / 255)
    kor, bod = (0.93, 0.89, 0.80), (0.80, 0.84, 0.76)
    for ax, lim in ((a1, (-24, 34, -7, 10)), (a2, (-3.2, 2.6, -1.2, 5.2))):
        schnitt(ax, bt["Korpus"], kor, (0.35, 0.3, 0.25), -an)
        schnitt(ax, bt["Boden"], bod, (0.3, 0.35, 0.28), -an)
        schnitt(ax, h, sch, (0.45, 0.36, 0.25))
        ax.set_xlim(lim[0], lim[1]); ax.set_ylim(lim[2], lim[3]); ax.set_aspect("equal")
        ax.set_xticks([]); ax.set_yticks([])
        for sp_ in ax.spines.values():
            sp_.set_color((0.8, 0.78, 0.74))
    kw = dict(fontsize=10.5, color=(0.25, 0.22, 0.2))
    pf = dict(arrowstyle="-", color=(0.45, 0.42, 0.4), lw=0.7)
    a1.set_title("Schnitt durch die Mitte (x 70): Box liegt vorn an der Spitze an", fontsize=12.5, loc="left")
    a1.annotate("Querriegel (vordere Kante)", (-17, -2.5), (-23, -6.3), arrowprops=pf, **kw)
    a1.annotate("Rampe 35° (hier drücken)", (-7, 2.9), (-22, 7.5), arrowprops=pf, **kw)
    a1.annotate("Nase 6 mm", (-1.8, 5.6), (-9, 8.8), arrowprops=pf, **kw)
    a1.annotate("Hals 4,5 mm (20 mm lang)", (8, -2.5), (2, -6.3), arrowprops=pf, **kw)
    a1.annotate("Federzunge 3,5 mm", (31, -3.3), (19, -6.3), arrowprops=pf, **kw)
    a1.text(12, 1.6, "Boden der Box", **kw)
    a1.text(3.0, 7.4, "Korpus (Box)", **kw)
    a1.annotate("Fuge vorn unten an der Box", (0.0, 3.8), (15, 8.6), arrowprops=pf, **kw)
    a2.set_title("Detail: 45°-Spitze in der Fuge", fontsize=12.5, loc="left")
    a2.annotate("Spitze 45° (Nase)", (-0.6, 3.35), (-3.0, 4.75), arrowprops=pf, **kw)
    a2.annotate("Fase am Boden 0,8", (0.0, 3.6), (0.5, 2.3), arrowprops=pf, **kw)
    a2.annotate("Korpus-Unterkante", (1.0, 4.0), (0.3, 4.75), arrowprops=pf, **kw)
    a2.text(-0.62, 3.72, "0,4", fontsize=9, color=(0.35, 0.3, 0.25))
    a2.annotate("ebene Fläche: 0,2 Luft", (-0.75, 1.8), (-3.0, 1.0), arrowprops=pf, **kw)
    a2.annotate("Ausrundung R 1", (-0.6, -0.35), (-3.0, -0.9), arrowprops=pf, **kw)
    a2.annotate("", (-0.95, 4.05), (-0.4, 3.5), arrowprops=dict(arrowstyle="-|>", color=(0.75, 0.25, 0.1), lw=1.8))
    a2.text(-3.0, 2.55, "Box drückt nach vorn:\ndie Fase schiebt\ndie Spitze hoch", fontsize=10, color=(0.75, 0.25, 0.1))
    fig.tight_layout()
    p = os.path.join(OUT, "halterung_rastung_schnitt.png")
    fig.savefig(p, dpi=110)
    print(p)


def usb_schnitt():
    """Schnitt x = USB-C durch Box, Schale, Stecker und Kabel; Lehne als Linie."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.path import Path
    from matplotlib.patches import PathPatch
    plt.rcParams["font.family"] = "DejaVu Sans"
    bt = K.box_teile()
    h = H.halterung()
    geh, kab = H.ladekabel()
    xs = M.USBC["x"]

    def schnitt(ax, m, fc, ec, x=xs):
        t = H.netz(m)
        sec = t.section(plane_origin=[x, 0, 0], plane_normal=[1, 0, 0])
        if sec is None:
            return
        v, c = [], []
        for e in sec.discrete:
            v += e[:, 1:3].tolist()
            c += [Path.MOVETO] + [Path.LINETO] * (len(e) - 2) + [Path.CLOSEPOLY]
        ax.add_patch(PathPatch(Path(v, c), fc=fc, ec=ec, lw=0.8))

    fig, ax = plt.subplots(figsize=(9, 9.5))
    schnitt(ax, bt["Korpus"], (0.93, 0.89, 0.80), (0.35, 0.3, 0.25))
    schnitt(ax, bt["Boden"], (0.80, 0.84, 0.76), (0.3, 0.35, 0.28))
    schnitt(ax, h, tuple(np.array(SCHALE) / 255), (0.45, 0.36, 0.25))
    schnitt(ax, h, (0.86, 0.80, 0.70), (0.45, 0.36, 0.25, 0.6), x=70.0)      # Leiste und Abstandsstück liegen in der Mitte
    schnitt(ax, geh + kab, (0.18, 0.18, 0.2), (0.1, 0.1, 0.1))
    yl = H.YA + H.ABST
    ax.plot([yl, yl], [-10, 160], color=(0.55, 0.2, 0.15), lw=2.2)
    ax.text(yl + 1.5, 80, "Lehne", rotation=90, color=(0.55, 0.2, 0.15), fontsize=12, va="center")
    kw = dict(fontsize=10.5, color=(0.25, 0.22, 0.2))
    pf = dict(arrowstyle="-", color=(0.45, 0.42, 0.4), lw=0.7)
    st = H.STECKER
    ax.annotate(f"Stecker gerade, Gehäuse {st['l']:.0f} mm", (H.Y_MUND + 10, M.USBC["z"] + 3), (100, 92), arrowprops=pf, **kw)
    ax.annotate(f"Kabelbogen R {st['biege_f'] * st['kabel_d']:.0f} (Ø {st['kabel_d']:.0f})", (H.Y_MUND + st['l'] + 12, M.USBC["z"] - 8),
                (118, 30), arrowprops=pf, **kw)
    ax.annotate("Kabel läuft neben\nder Leiste nach unten", (H.Y_MUND + st['l'] + 16, 10), (100, -14), arrowprops=pf, **kw)
    ax.annotate("Leiste unten (Mitte)", (160, 3), (150, 20), arrowprops=pf, **kw)
    ax.annotate("Abstandsstück oben (Mitte)", (168, 140), (110, 155), arrowprops=pf, **kw)
    ax.annotate("", (H.YA, 104), (yl, 104), arrowprops=dict(arrowstyle="<->", color=(0.55, 0.2, 0.15), lw=1.2))
    ax.text(H.YA + 6, 106.5, f"{H.ABST:.1f} mm".replace(".", ","), color=(0.55, 0.2, 0.15), fontsize=10.5)
    ax.text(40, 60, "Box", fontsize=13, color=(0.3, 0.27, 0.22))
    ax.set_xlim(20, 190); ax.set_ylim(-20, 162); ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
    ax.set_title(f"Schnitt durch die USB-C-Buchse (x {xs:.0f}), Ladekabel steckt", fontsize=12.5, loc="left")
    fig.tight_layout()
    p = os.path.join(OUT, "halterung_usb_schnitt.png")
    fig.savefig(p, dpi=100)
    print(p)


if __name__ == "__main__":
    main()
    rastung_schnitt()
    usb_schnitt()
