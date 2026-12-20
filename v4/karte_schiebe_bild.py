"""Schnittbilder Karte mit Schiebeplatte → out/karte_schiebe_schnitte.png"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
import karte_schiebe as K

OR, BE, PA = "#E8873A", "#D9C7A3", "#3FAF8F"


def schnitt_y(m, y):
    """Schnitt bei y → Polygone in (x, z)."""
    return [[(p[0], -p[1]) for p in poly] for poly in m.rotate([90, 0, 0]).slice(y).to_polygons()]


def schnitt_x(m, x):
    """Schnitt bei x → Polygone in (y, z)."""
    return [[(p[1], p[0]) for p in poly] for poly in m.rotate([0, 90, 0]).slice(-x).to_polygons()]


def zeichne(ax, polys, farbe, label=None):
    for i, pts in enumerate(polys):
        ax.add_patch(Polygon(pts, closed=True, fc=farbe, ec="#333333", lw=0.6, label=label if i == 0 else None))


def main():
    R, P, Pa = K.karte_rahmen(), K.schiebeplatte(), K.papier(0.25)
    fig, axs = plt.subplots(1, 3, figsize=(19, 5.2))
    ax = axs[0]
    for m, f, l in ((R, OR, "Karte (Rahmen)"), (P, BE, "Schiebeplatte"), (Pa, PA, "Cover 0,25 mm")):
        zeichne(ax, schnitt_y(m, 75), f, l)
    ax.set_xlim(-0.5, 10.5); ax.set_ylim(-0.6, 4.6); ax.set_aspect("equal")
    ax.set_title("Schnitt quer durch die linke Schiene (y 75), Vorderseite oben")
    for txt, x, y in (("Lippe 1,0", 4.6, 3.55), ("Außenwand 1,8", 0.1, 2.3), ("45°-Dach hält\ndie Platte hinten", 1.0, 0.35),
                      ("Papier liegt tiefer\nals der Muldenrand", 5.6, 1.6), ("Fenster", 8.0, 3.55)):
        ax.text(x, y, txt, fontsize=8)
    ax.annotate("", (K.FX0, 4.45), (9.5, 4.45), arrowprops=dict(arrowstyle="<-", lw=0.6))
    ax.legend(loc="lower right", fontsize=8)
    ax.set_xlabel("x in mm"); ax.set_ylabel("z in mm (0 = Rückseite)")
    ax = axs[1]
    for m, f in ((R, OR), (P, BE), (Pa, PA)):
        zeichne(ax, schnitt_x(m, 35), f)
    ax.set_xlim(100.5, 112.5); ax.set_ylim(-0.6, 4.6); ax.set_aspect("equal")
    ax.set_title("Schnitt längs durch die Rastung (x 35), oben = Kartenoberkante rechts")
    for txt, x, y in (("oberer Steg", 103.0, 4.15), ("Rastfenster", K.LOCH_Y0 + 0.05, 4.25), ("Nase", 107.2, 3.15),
                      ("Federbalken", 108.6, 1.0), ("Schlitz", K.SY0 - 0.3, -0.45), ("Mulde + Cover", 101.0, 1.6)):
        ax.text(x, y, txt, fontsize=8)
    ax.set_xlabel("y in mm"); ax.set_ylabel("z in mm")
    ax = axs[2]
    for m, f, l in ((R, OR, "Karte"), (K.nfc_deckel(), BE, "NFC-Deckel"), (K.nfc_aufkleber(), "#5A6E8C", "NFC-Aufkleber 0,4")):
        zeichne(ax, schnitt_y(m, K.NFC_Y), f, l)
    ax.set_xlim(17, 37); ax.set_ylim(-0.6, 4.6); ax.set_aspect("equal")
    ax.set_title(f"Schnitt quer durch den NFC-Deckel (y {K.NFC_Y}), Rückseite unten")
    for txt, x, y in (("45°-Kante hält den Deckel", 17.3, -0.45), ("Vorderseite", 26.0, 3.55)):
        ax.text(x, y, txt, fontsize=8)
    ax.legend(loc="center right", fontsize=8)
    ax.set_xlabel("x in mm"); ax.set_ylabel("z in mm")
    fig.tight_layout()
    fig.savefig("out/karte_schiebe_schnitte.png", dpi=150)


if __name__ == "__main__":
    main()
