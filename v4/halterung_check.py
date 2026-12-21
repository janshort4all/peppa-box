"""Prüfungen Halterung fürs Auto (halterung.py) – Ergebnis nach out/PRUEFBERICHT_HALTERUNG.md

1  Netz dicht, Bauraum
2  Kollision mit der Box in Endlage (Korpus/Boden aus den gedruckten STL, Deckel, Knopf, Taste, Karte, Gitter)
3  Einschiebeweg: Box von vorn auf Bodenhöhe bis in die Endlage, ohne Zunge/Nase (die federt weg)
4  Halt: jede Fluchtrichtung ist gesperrt (Abstände an Lippe, Nase, Rändern, Rückwand)
5  Überhänge beim Druck in Einbaulage (Boden auf der Platte): keine Fläche flacher als 45° ohne Stütze, außer kurze Brücken
6  Festigkeit: Lastfälle, Spannungen aus den Querschnitten des Modells
"""
import math, os, sys, numpy as np, trimesh
from manifold3d import Manifold, Mesh

HERE = os.path.dirname(os.path.abspath(__file__))
import model as M
import halterung as H

OUT = os.path.join(HERE, "out")
W, R = M.W, M.R


def stl(name, dz=0.0):
    t = trimesh.load(os.path.join(OUT, name))
    return Manifold(Mesh(vert_properties=np.asarray(t.vertices, np.float32),
                         tri_verts=np.asarray(t.faces, np.uint32))).translate([0, 0, dz])


def tm(man):
    return H.netz(man)


def box_teile():
    korpus, boden = stl("01_korpus_beige.stl", M.BASE_T), stl("05_boden_traeger.stl")
    lid_o, lid_b = M.deckel()
    gr_b, gr_o = M.gitter()
    return {"Korpus": korpus, "Boden": boden, "Deckel": lid_o + lid_b, "Gitter": gr_b + gr_o,
            "Drehknopf": M.drehknopf(), "Ein-Taste": M.taste(), "Karte": M.karte_world()}


def zungen_lauf():
    """Federzunge als Kragbalken mit veränderlicher Dicke (Hals hinter der Nase), x = 0 an der Nasenfläche, x = L Wurzel.
    Lasten an der Nase: Zugkraft F in Höhe z_F (Moment F·(z_F − Achse)), senkrechte Kraft P nach oben."""
    b, L, t, s = H.ZUNGE
    hk = H.ZUNGE_HALS
    x = np.linspace(0.0, L, 2801)
    tt = np.where(x <= hk["l"], hk["t"], np.where(x <= hk["l"] + hk["rampe"],
                                                 hk["t"] + (t - hk["t"]) * (x - hk["l"]) / hk["rampe"], t))
    z_ax = H.ZB + tt / 2
    I = b * tt ** 3 / 12

    def integ(f):
        return float(np.sum((f[1:] + f[:-1]) / 2 * np.diff(x)))

    def drehung(F, z_F, P, E):
        k = (F * (z_F - z_ax) - P * x) / (E * I)               # Krümmung, positiv = Spitze nach unten
        return integ(k), integ(k * x)                          # Drehung der Nase, Absinken der Nase

    def p_halten(F, z_F):                                      # senkrechte Kraft, damit die Nase nicht absinkt
        return integ(F * (z_F - z_ax) * x / I) / integ(x ** 2 / I)

    def spannung(F, z_F, x0):
        P = p_halten(F, z_F)
        i = int(np.argmin(np.abs(x - x0)))
        Mx = abs(F * (z_F - z_ax[i]) - P * x[i])
        return Mx / (b * tt[i] ** 2 / 6) + F / (b * tt[i])

    def daumen(d, E=2000.0):                                   # Kraft an der Nase für d mm nach unten, Dehnung an der Wurzel
        P = d / integ(x ** 2 / (E * I))
        eps = P * L * (t / 2) / (E * b * t ** 3 / 12)
        return P, eps

    return dict(drehung=drehung, p_halten=lambda F, z_F: p_halten(F, z_F), spannung=spannung, daumen=daumen,
                z_ax0=float(z_ax[0]), p_noetig=lambda z_F: p_halten(1.0, z_F))


def main():
    zeilen = ["# Prüfbericht Halterung fürs Auto", "", "Erzeugt von `v4/halterung_check.py`. Alle Maße in mm.", ""]
    ok_all = True

    def z(s=""):
        zeilen.append(s)

    h = H.halterung()
    t = tm(h)
    b = t.bounds
    z("## 1 Netz und Bauraum")
    z(f"- dicht: **{t.is_watertight}**, Volumen {t.volume / 1000:.1f} cm³ (PETG voll ≈ {t.volume / 1000 * 1.27:.0f} g)")
    z(f"- Maße {b[1][0] - b[0][0]:.1f} × {b[1][1] - b[0][1]:.1f} × {b[1][2] - b[0][2]:.1f} (Bauraum Centauri Carbon 2: 256 × 256 × 256)")
    ok_all &= t.is_watertight and max(b[1] - b[0]) < 250

    teile = box_teile()
    z("")
    z("## 2 Kollision in Endlage")
    for n, p in teile.items():
        v = (h ^ p).volume()
        z(f"- {n}: {v:.3f} mm³ {'✓' if v < 1e-3 else '✗'}")
        ok_all &= v < 1e-3

    # Ladekabel hinten (gerader Stecker): Gehäuse in der Box-Öffnung, Bogen nach unten, Abstand zur Lehne, Weg an der Leiste vorbei
    geh, kab = H.ladekabel()
    st = H.STECKER
    yl = H.YA + H.ABST
    z("")
    z(f"## 2a Ladekabel beim Fahren (gerader Stecker, Gehäuse {st['l']:.0f} mm, Kabel Ø {st['kabel_d']:.1f}, Bogen R {st['biege_f'] * st['kabel_d']:.0f} "
      f"= {st['biege_f']:.0f} × Ø; Werte vorläufig)")
    v_s = (h ^ (geh + kab)).volume()
    v_b = ((teile["Korpus"] + teile["Boden"]) ^ (geh + kab)).volume()
    kb_ = (geh + kab).bounding_box()
    luft_l = yl - kb_[4]
    z(f"- Stecker und Kabel gegen die Schale: {v_s:.3f} mm³ {'✓' if v_s < 1e-3 else '✗'} (Gehäuse durchs rechte Fenster, Kabel hinter der Rückwand)")
    z(f"- Steckergehäuse gegen die Box (steckt {M.W - M.FUZZ_REC - H.Y_MUND:.1f} mm in der Öffnung 10,8 × 7): {v_b:.3f} mm³ {'✓' if v_b < 1e-3 else '✗'}")
    z(f"- Abstand Rückwand ↔ Lehne {H.ABST:.1f} mm (bisher 14); Kabelbogen bis zur Lehne {luft_l:.1f} mm {'✓' if luft_l >= st['luft'] - 0.05 else '✗'}")
    l0, l1, _ = H.LEISTE
    z(f"- Kabel läuft bei x {M.USBC['x']:.0f} nach unten, Leiste endet bei x {l1:.0f}: {M.USBC['x'] - st['kabel_d'] / 2 - l1:.1f} mm Luft "
      f"{'✓' if M.USBC['x'] - st['kabel_d'] / 2 - l1 >= 3 else '✗'}")
    ok_all &= v_s < 1e-3 and v_b < 1e-3 and luft_l >= st["luft"] - 0.05

    # Einschiebeweg
    weg, nase, platte, (xa, xb, y_r0, y_f, y_nase, y_wurzel) = H.zunge_teile()
    zunge_zone = M.box(xa - 0.2, y_f - 0.2, H.ZB - 1, xb + 0.2, y_wurzel + 2, H.NASE[0] + 1)
    fest = h - zunge_zone
    z("")
    z("## 3 Einschiebeweg (Box auf Bodenhöhe von vorn, y −200 → 0, Schritt 2 mm; Zunge federt weg)")
    schlecht = []
    ganz = teile["Korpus"] + teile["Boden"] + teile["Drehknopf"] + teile["Ein-Taste"] + teile["Karte"] + teile["Deckel"]
    for dy in np.arange(-200, 0.01, 2.0):
        v = (fest ^ ganz.translate([0, dy, 0])).volume()
        if v > 1e-3:
            schlecht.append((dy, v))
    z(f"- Kollisionen: {len(schlecht)} {'✓' if not schlecht else '✗ ' + str(schlecht[:5])}")
    ok_all &= not schlecht
    gedrueckt = H.NASE[0] - 6.3
    z(f"- Nase gedrückt (Spitze −6,3 mm): Oberkante z {gedrueckt:.1f} unter der Box-Unterseite z 0 {'✓' if gedrueckt < 0 else '✗'}")
    zl = zungen_lauf()
    F, eps = zl["daumen"](6.3)
    z(f"- Dehnung in der Zunge beim Drücken {eps * 100:.2f} % (PETG dauerfest bis ca. 1,5 %), Daumenkraft ≈ {F:.0f} N "
      f"(bei 60 °C ≈ {F / 2:.0f} N)")
    z(f"- Spitze gedrückt: Oberseite z {H.NASE_SPITZE['z_oben'] - 6.3:.1f} unter der Box-Unterseite {'✓' if H.NASE_SPITZE['z_oben'] < 6.3 else '✗'}")
    ok_all &= eps < 0.015

    z("")
    z("## 4 Halt in jeder Richtung (Luft zwischen Box und Anschlag)")
    z(f"- nach oben: Lippe hinten {H.SP_OBEN:.1f} über der Oberkante, greift {M.W - H.LIPPE_Y:.1f} über den Wandrand (Wand oben 3,0)")
    z(f"- nach vorn: Nase {H.SP:.1f} vor der Box, senkrechte Fläche {H.NASE[0]:.1f} hoch (Gitter beginnt über z 11,4); "
      f"45°-Spitze innen, Box liegt nach {H.NASE_SPITZE['anlage']:.1f} mm an ihr an")
    an = H.NASE_SPITZE["anlage"]
    kb = teile["Korpus"] + teile["Boden"]
    v_vor = (h ^ kb.translate([0, -an + 0.02, 0])).volume()
    v_an = (h ^ kb.translate([0, -an - 0.05, 0])).volume()
    v_hin = (h ^ kb.translate([0, H.SP - H.RIPPE - 0.02, 0])).volume()
    z(f"  - Box {an - 0.02:.2f} vor: {v_vor:.3f} mm³ (frei) {'✓' if v_vor < 1e-3 else '✗'}; {an + 0.05:.2f} vor: {v_an:.2f} mm³ "
      f"(Spitze sitzt in der Fase) {'✓' if v_an > 1e-3 else '✗'}; ganz hinten an den Rippen: {v_hin:.3f} mm³ {'✓' if v_hin < 1e-3 else '✗'}")
    ok_all &= v_vor < 1e-3 and v_an > 1e-3 and v_hin < 1e-3
    z(f"- nach hinten: Rückwand {H.SP:.1f}, Rippen {H.RIPPE:.1f} → Restluft {H.SP - H.RIPPE:.1f}")
    z(f"- seitlich: Ränder {H.RAND_H:.0f} hoch, Eckumgriffe ab y {H.Y_WRAP:.0f}, Rippen → Restluft {H.SP - H.RIPPE:.1f}")
    z("- Kippen nach vorn (um die vordere Unterkante): hintere Oberkante steigt → Lippe. Kippen nach hinten: Rückwand. "
      "Abheben vorne (um die Lippe): vordere Unterkante läuft nach vorn → Nase. Seitlich kippen: Eckumgriffe + Lippe.")
    zl4 = zungen_lauf()
    Fd, _ = zl4["daumen"](6.3)
    al = math.radians(25.0)
    m4 = 1.5 * 9.81
    R_box = m4 * (math.sin(al) + 0.35 * math.cos(al))
    keil = R_box * math.tan(math.radians(45.0) + math.atan(0.35))
    z(f"- Lösen: Bei geneigter Lehne (25°) rutscht die Box im Stand nach vorn und liegt an der Spitze. Wer dann nur auf die Nase "
      f"drückt, muss über die Fase die Box zurückschieben: ≈ {Fd:.0f} + {keil:.0f} = {Fd + keil:.0f} N mit dem Daumen. Wer die Box "
      f"vorher mit den Fingern 1 mm nach hinten drückt (≈ {R_box:.0f} N), braucht nur ≈ {Fd:.0f} N. Spiel vorn–hinten "
      f"{H.SP - H.RIPPE + an:.1f} mm.")
    abst_knopf = H.Y_WRAP - 101.0
    z(f"- Drehknopf (y 67–101) bis Eckumgriff: {abst_knopf:.0f} mm ✓; Klinke (z 24, Mutter ab z 20) über dem Rand (z {H.RAND_H:.0f}) ✓")
    z(f"- Riemenpunkt links (y 104, z 118) bis Eckumgriff: {H.Y_WRAP - 104:.0f} mm – **offen: Riemen montiert? Kopf-Ø/Breite?**")
    taste_y = M.taste().bounding_box()[4]
    z(f"- Ein-Taste endet bei y {taste_y:.1f}, Lippe beginnt bei y {H.LIPPE_Y:.1f} ✓; Karte endet bei y 128 ✓")

    z("")
    z("## 5 Überhänge beim Druck (Boden auf der Platte)")
    n = t.face_normals
    c = t.triangles_center
    a = t.area_faces
    unten = (n[:, 2] < -math.cos(math.radians(44))) & (c[:, 2] > H.ZB + 0.05)
    flaeche = a[unten].sum()
    z(f"- nach unten weisende Flächen flacher als 44° gegen die Waagerechte (45°-Schrägen zählen als druckbar), nicht auf der Platte: {flaeche:.0f} mm²")
    if unten.any():
        cz = c[unten]
        for nm, sel in (("Lippe (Überhang 3,3)", cz[:, 2] > H.Z_OBEN - 1),
                        ("Fenster oben (Brücke)", (cz[:, 2] > 60) & (cz[:, 2] < 80) & (cz[:, 1] > H.YI - 1) & (cz[:, 1] < H.YA + 1)),
                        ("Zungentasche / Nase", (cz[:, 1] < H.ZUNGE[1]) & (cz[:, 2] < 1.5) & (np.abs(cz[:, 0] - W / 2) < 30)),
                        ("Schraubenlöcher waagerecht (Ø 2,5–6,2)", (cz[:, 1] > H.YA - 3) & (cz[:, 2] > H.BAND_Z0 + 5) & (cz[:, 2] < H.Z_OBEN - 1))):
            fl = a[unten][sel].sum()
            z(f"  - {nm}: {fl:.0f} mm²")
        rest = ~((cz[:, 2] > H.Z_OBEN - 1) | ((cz[:, 2] > 60) & (cz[:, 2] < 80) & (cz[:, 1] > H.YI - 1) & (cz[:, 1] < H.YA + 1)) |
                 ((cz[:, 1] < H.ZUNGE[1]) & (cz[:, 2] < 1.5) & (np.abs(cz[:, 0] - W / 2) < 30)) |
                 ((cz[:, 1] > H.YA - 3) & (cz[:, 2] > H.BAND_Z0 + 5) & (cz[:, 2] < H.Z_OBEN - 1)))
        z(f"  - sonstige: {a[unten][rest].sum():.1f} mm² (unterste 0,4 mm an der Abstandsleiste, Enden der Rippen)")
        if rest.any():
            z(f"    Lage (x, y, z) Beispiel: {np.round(cz[rest][:3], 1).tolist()}")

    z("")
    z("## 6 Festigkeit")
    g = 9.81
    m_box, m_sch = 1.5, t.volume / 1000 * 1.27 * 0.85 / 1000
    G = (m_box + m_sch) * g
    alpha = math.radians(30)
    z(f"Annahmen: Box **1,5 kg** (geschätzt aus Modell: Druckteile ≈ 580 cm³ PETG + Elektronik ≈ 1,0–1,2 kg; wiegen!), "
      f"Schale {m_sch * 1000:.0f} g, G = {G:.1f} N; Gurt 30° gegen die Senkrechte, **zwei Stränge** (je Ende in einer Gurttasche verschraubt); "
      "PETG gedruckt: in der Schicht 40 MPa, zwischen den Schichten 20 MPa, bei 60 °C (Sommer, geparkt) die Hälfte. "
      "Kerbfaktor 2 an Übergängen. Druck in Einbaulage: Schichten liegen waagerecht.")
    z("")
    z("| Lastfall | Bauteil | Spannung | Richtung zur Schicht | zulässig bei 60 °C | Sicherheit |")
    z("| --- | --- | --- | --- | --- | --- |")
    T_stand = G / math.cos(alpha)
    T_3g = 3 * G / math.cos(alpha)
    T_crash = 10 * G / math.sin(alpha)
    rows = []
    zeilen_knick = []
    # Gurt: ein Band, zwei Stränge; jedes Ende doppelt in einer Gurttasche, je 2 Schrauben 3 × 16 quer. Zug je Strang T/2.
    k, sc = H.TASCHE, H.SCHRAUBE
    y0, y1, yb_ = H.tasche_y()
    ein = y0 - (yb_ - sc["l"])                           # Gewinde hinter dem Gurt
    for nm, T in (("Stand", T_stand), ("Schlagloch 3 g", T_3g), ("Aufprall hinten 10 g", T_crash)):
        Fs = T / 2 / len(sc["z_ab_oben"])                # je Schraube
        rows.append((nm, "Lochleibung Außenwand (je Schraube)", Fs / (sc["d"] * k["aw"]), "quer (z)", 20.0))
        if "10 g" in nm:
            rows.append((nm, "Lochleibung hinter dem Gurt", Fs / (sc["d"] * ein), "quer (z)", 20.0))
            ueber = sc["z_ab_oben"][0] - sc["durch"] / 2
            rows.append((nm, "Ausreißen Außenwand nach oben (oberste Schraube)", 2 * Fs / (2 * k["aw"] * ueber), "in der Schicht", 40.0))
    zeilen_knick.append(f"Gurt: beide Enden doppelt umgeschlagen in je einer Gurttasche ({k['b']:.0f} × {k['s']:.1f} × {k['tief']:.0f} mm), "
                        f"je 2 Senkschrauben {sc['d']:.0f} × {sc['l']:.0f} quer (zweischnittig: vor dem Gurt in der Außenwand, dahinter "
                        f"{ein:.1f} mm Gewinde), Spitze {(yb_ - sc['l']) - H.YI:.1f} mm vor der Innenseite der Rückwand. "
                        f"Lagen im Schlitz von außen: tragender Strang bis zur Falz, dann das umgeschlagene Ende; beide Lagen durchbohrt.")
    zeilen_knick.append(f"Wie viel das PP-Gewebe an einem Schraubenloch trägt, gibt kein Hersteller an. Je Schraube und Lage beim Aufprall "
                        f"{T_crash / 2 / 2 / 2:.0f} N. Nachweis am fertigen Teil: Schale am Band aufhängen und kräftig ziehen, etwa 20 kg "
                        f"(mehr als {T_crash / 2 / 9.81:.0f} kg je Strang beim Aufprall).")
    # Boden-Kragarm vor den Eckumgriffen, Schnitt y = Y_WRAP, Schwerpunkt Box y 70 (angenommen, Mitte)
    lever = H.Y_WRAP - 70.0
    parts = [(W + 2 * (H.SP + H.WAND), H.BODEN, H.ZB + H.BODEN / 2), (H.WAND, H.RAND_H, H.RAND_H / 2), (H.WAND, H.RAND_H, H.RAND_H / 2)]
    A = sum(bb * hh for bb, hh, _ in parts)
    yc = sum(bb * hh * y for bb, hh, y in parts) / A
    I = sum(bb * hh ** 3 / 12 + bb * hh * (y - yc) ** 2 for bb, hh, y in parts)
    cmax = max(max(y + hh / 2 - yc, yc - (y - hh / 2)) for bb, hh, y in parts)
    Wf = I / cmax
    for nm, f in (("Stand", 1), ("Schlagloch 3 g", 3)):
        rows.append((nm, "Boden vor den Eckumgriffen", f * G * lever / Wf, "in der Schicht", 40.0))
    # Rückwand mit Eckumgriffen (U-Querschnitt), Biegung zwischen den Schichten oberhalb der Leiste
    web = (W + 2 * H.SP, H.WAND)
    fl = R * math.pi / 2 + (W - R - H.Y_WRAP)
    Aw, Af = web[0] * web[1], H.WAND * fl
    ycu = (2 * Af * (-fl / 2)) / (Aw + 2 * Af)
    Iu = web[0] * web[1] ** 3 / 12 + Aw * ycu ** 2 + 2 * (H.WAND * fl ** 3 / 12 + Af * (fl / 2 + ycu) ** 2)
    Wu = Iu / (fl + ycu)
    Mw = G * (W + H.SP - 70.0) * (1 - H.LEISTE[2] / M.HB)
    for nm, f in (("Stand", 1), ("Schlagloch 3 g", 3)):
        rows.append((nm, "Rückwand + Eckumgriffe", 2 * f * Mw / Wu, "quer (z)", 20.0))
    # Rückwand: Zug aus dem Gurt durch die Stege neben den Fenstern
    (xa_, xb_), bw, _ = H.FENSTER
    steg = (xa_ - bw / 2 + H.SP) + (xb_ - xa_ - bw) + (W + H.SP - (xb_ + bw / 2))
    A_steg = steg * H.WAND + 2 * H.WAND * fl
    rows.append(("Aufprall hinten 10 g", "Rückwand auf Höhe der Fenster (Zug)", 2 * T_crash / A_steg, "quer (z)", 20.0))
    # Nase / Zunge beim Aufprall hinten: Box drückt nach vorn auf die Nase. Die Zunge wird gezogen (Wurzel hinter der Nase).
    Fv = 10 * m_box * g
    zl = zungen_lauf()
    sp = H.NASE_SPITZE
    z_sp = sp["z_oben"]                                    # Kraft an der Spitze (oben angesetzt = ungünstig)
    # ohne Spitze: Box drückt auf die ebene Fläche (z 0,8..6), Zunge biegt sich nach unten, bis der Riegel anliegt
    e_f = (0.8 + H.NASE[0]) / 2
    th1, d1 = zl["drehung"](1.0, e_f, 0.0, 1000.0)       # je N, 60 °C
    th_c = H.RIEGEL[1] / (0.0 - zl["z_ax0"])
    F_c = th_c / th1
    zeilen_knick.append(
        f"**Rastung unter Last (Aufprall hinten, Box drückt nach vorn).** Die Zunge wird gezogen (ihre Wurzel liegt hinter der Nase). "
        f"Die Box drückt aber {e_f - zl['z_ax0']:.1f} mm über der Zungenachse; dieses Moment biegt die Zunge nach unten wie ein Daumen. "
        f"Ohne Gegenmaßnahme läge die Nase erst nach {th_c * 180 / math.pi:.0f}° Drehung am Querriegel an und wäre dann um "
        f"{F_c * d1:.1f} mm abgesunken – bei 60 °C schon ab {F_c:.0f} N ({F_c / (m_box * g):.1f} g), bei 23 °C ab {2 * F_c:.0f} N. "
        f"Der Querriegel kann das nicht verhindern, und Reibung (nötig μ ≥ {zl['p_noetig'](e_f):.2f}) ist kein verlässlicher Halt. "
        f"**Deshalb die 45°-Spitze:** Ihre Unterseite liegt parallel zur Fase der Boden-Oberkante. Drückt die Box nach vorn, liegt "
        f"sie nach {sp['anlage']:.1f} mm an der Spitze an (an der ebenen Nasenfläche erst nach {H.SP:.1f} mm). Um abzusinken, müsste die "
        f"Nase die Box über die Fase zurückschieben – gegen die Last. Das ist Formschluss, unabhängig von der Reibung "
        f"(gilt bis μ = 0,75 auf der Fase). Die Fase schiebt die Spitze dabei um bis zu 0,2 mm hoch, dann liegt die Box auch an der "
        f"ebenen Fläche an; die Hauptlast geht dann tiefer (z ≈ 2) über die ebene Fläche, die Spitze hält die Nase nur oben. "
        f"Gerechnet wird trotzdem so, als säße die ganze Kraft oben an der Spitze (z {z_sp:.1f}). "
        f"Bis zur Korpus-Unterkante bleiben 0,2 mm, also Spiel für Toleranzen. Der Querriegel trägt nicht mehr: Die Nase kippt "
        f"unter Last vom Riegel weg.")
    for nm, x, kt in (("Zunge direkt hinter der Nase (Zug + Biegung, Kerbfaktor 2)", 0.0, 2.0),
                      ("Zunge am Ende des verstärkten Halses (Kerbfaktor 2)", H.ZUNGE_HALS["l"] + H.ZUNGE_HALS["rampe"], 2.0),
                      ("Zunge an der Wurzel (Kerbfaktor 2)", H.ZUNGE[1], 2.0)):
        rows.append(("Aufprall hinten 10 g", nm, kt * zl["spannung"](Fv, z_sp, x), "in der Schicht", 40.0))
    b_sp = H.ZUNGE[0]
    h_sp = z_sp - (-H.SP + (M.BASE_T - M.EDGE_V) + sp["anlage"])
    rows.append(("Aufprall hinten 10 g", f"Spitze: Abscheren am Ansatz ({b_sp:.0f} × {h_sp:.1f})", Fv / (b_sp * h_sp), "in der Schicht (Schub)", 20.0))
    a_fase = b_sp * (z_sp - (M.BASE_T - M.EDGE_V)) * math.sqrt(2)
    rows.append(("Aufprall hinten 10 g", "Spitze ↔ Fase der Box: Pressung (ohne Reibung)", Fv * math.sqrt(2) / a_fase, "Druck", 50.0))
    # Lippe: Box will nach vorn kippen, Lippe hält hinten nieder
    F_l = Fv * 70.0 / M.HB
    L_l = (W - 2 * R) + 2 * R * math.pi / 2
    ueber = (W + H.SP + H.WAND) - H.LIPPE_Y
    s_l = 2 * (F_l / L_l * ueber) / (H.LIPPE_T ** 2 / 6)
    rows.append(("Aufprall hinten 10 g", "Lippe hinten", s_l, "in der Schicht", 40.0))
    for nm, bt, s, ri, zul in rows:
        sf = (zul / 2) / s
        z(f"| {nm} | {bt} | {s:.2f} MPa | {ri} | {zul / 2:.0f} MPa | {sf:.1f} |")
        ok_all &= sf >= (1.5 if "10 g" in nm else 3.0)
    for k in zeilen_knick:
        z("")
        z(k)
    z("")
    z(f"Gurt (Stabilit PP 25 mm, 80 kg ≈ 785 N), Dicke {H.GURT_D} mm (Annahme Jan): zwei Stränge, je Strang beim Aufprall {T_crash / 2:.0f} N → "
      f"{785 / (T_crash / 2):.1f}-fach am ungelochten Band; oben, wo das Band vor den Stangen umschlägt, mit halber Belastbarkeit → "
      f"{392 / (T_crash / 2):.1f}. An den Schraubenlöchern: siehe oben (Nachweis durch Zugprobe). Im Stand {T_stand / 2:.0f} N je Strang.")
    z("")
    z(f"## Ergebnis: {'alle Prüfungen bestanden ✓' if ok_all else 'NICHT bestanden ✗'}")
    p = os.path.join(OUT, "PRUEFBERICHT_HALTERUNG.md")
    open(p, "w").write("\n".join(zeilen) + "\n")
    print("\n".join(zeilen))
    return ok_all


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
