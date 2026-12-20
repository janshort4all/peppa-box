"""Prüfung Karte mit Schiebeplatte: Passung, Einschieben ohne Klemmen, Rastung, Steckteil, Druckbarkeit.
Schreibt out/PRUEFBERICHT_KARTE_SCHIEBEPLATTE.md."""
import math, os, glob
import numpy as np
from manifold3d import Manifold, Mesh, JoinType
import model as M
import karte_schiebe as K

EPS = 1e-3
L = []


def log(s=""):
    print(s)
    L.append(s)


def hits(a, b):
    return (a ^ b).volume() > EPS


def kontakt(fest, beweglich, richtung, bis=2.0):
    """Kleinster Weg in Richtung, bis beweglich an fest stößt (Bisektion, 0,005 mm)."""
    d = np.asarray(richtung, float)
    if not hits(fest, beweglich.translate(list(d * bis))):
        return None
    lo, hi = 0.0, bis
    while hi - lo > 0.005:
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if hits(fest, beweglich.translate(list(d * mid))) else (mid, hi)
    return hi


def frei(fest, beweglich, richtung, bis=2.0):
    """Kleinster Weg in Richtung, bis beweglich nicht mehr in fest steckt (Bisektion, 0,005 mm)."""
    d = np.asarray(richtung, float)
    if not hits(fest, beweglich):
        return 0.0
    lo, hi = 0.0, bis
    while hi - lo > 0.005:
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if hits(fest, beweglich.translate(list(d * mid))) else (lo, mid)
    return hi


def nase():
    return K.nase()


def main():
    R = K.karte_rahmen()
    log("# Prüfbericht Karte mit Schiebeplatte (karte_schiebe_check.py)\n")
    log(f"Fenster {K.FX1 - K.FX0:.1f} × {K.FY1 - K.FY0:.1f} mm, Mulde {K.POCKET:.1f} × {K.POCKET:.1f} × {K.MULDE_T} mm, Cover {K.PAPIER:.0f} × {K.PAPIER:.0f} mm.\n")

    log("## 1. Endlage und Spiel\n")
    log("| Spiel | Überschneidung | vor (Lippe) | zurück (Dach) | links | rechts | nach oben (Rastung) | nach unten (Anschlag) |")
    log("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for sp in (K.SPIEL,):
        P = K.schiebeplatte(sp)
        w = [kontakt(R, P, d) for d in ((0, 0, 1), (0, 0, -1), (-1, 0, 0), (1, 0, 0), (0, 1, 0), (0, -1, 0))]
        f = lambda v: "frei" if v is None else f"{v:.2f}"
        log(f"| {sp:.2f} | {(R ^ P).volume():.3f} mm³ | " + " | ".join(f(v) for v in w) + " |")
    log(f"\nWerte = Weg in mm bis zur Berührung. Erwartet: vor = {K.SPIEL_Z} (eine Schicht), zurück = {K.SPIEL_DACH}·√2 (45°-Dach), seitlich = Spiel, "
        f"nach oben = {K.NASE_LUFT} (Nase an der Haltekante), nach unten = 0 (Platte steht auf dem Anschlag).\n")

    log("## 2. Einschieben\n")
    Pk = K.schiebeplatte() - nase()            # Platte ohne Nase (die Nase federt mit dem Balken)
    schlimm = max((R ^ Pk.translate([0, dy, 0])).volume() for dy in np.arange(0, 72, 0.25))
    log(f"- Platte ohne Nase über den ganzen Weg (0–72 mm, Schritt 0,25): größte Überschneidung {schlimm:.4f} mm³ (muss 0 sein).")
    papiere = []
    for t in (0.25, 0.45, 0.6):
        for a in (K.PAPIER - 1.0, K.PAPIER, K.POCKET):
            s = (K.POCKET - a) / 2
            for dx, dy in ((-s, -s), (s, s), (0, 0)):
                papiere.append((t, a, dx, dy, K.papier(t, dx, dy, a)))
    worst = 0.0
    for t, a, dx, dy, pa in papiere:
        assert (pa ^ K.schiebeplatte()).volume() < EPS, "Papier liegt nicht in der Mulde"
        for y in np.arange(0, 72, 0.5):
            worst = max(worst, (R ^ pa.translate([0, y, 0])).volume())
    log(f"- Papier (0,25 / 0,45 / 0,6 mm dick; {K.PAPIER - 1.0:.1f} / {K.PAPIER:.1f} / {K.POCKET:.1f} mm; in die Ecken verschoben) berührt "
        f"beim Einschieben den Rahmen: größte Überschneidung {worst:.4f} mm³ (muss 0 sein).")
    z_rand = K.Z_LIP - K.SPIEL_Z
    log(f"- Abstand Papieroberseite ↔ Lippe in Endlage: {K.Z_LIP - (z_rand - K.MULDE_T + 0.25):.2f} mm (0,25 mm Papier), "
        f"{K.Z_LIP - (z_rand - K.MULDE_T + 0.45):.2f} mm (0,45 mm). Das Papier liegt bis {K.MULDE_T} mm Dicke unter dem Muldenrand: "
        "Lippen und Stege gleiten über den Rand, an keine Papierkante.")
    p, w = K.POCKET / 2, (K.FX1 - K.FX0) / 2
    log(f"- Halt des Covers (Fenster {2 * w:.0f} × {2 * w:.0f}, Mulde {2 * p:.1f} × {2 * p:.1f}): Überdeckung der Lippe über dem Papierrand, "
        "mittig und im ungünstigsten Fall (Cover ganz an eine Seite gerutscht). Damit der Rand unter der Lippe herauskommt, müsste sich das "
        "Cover im Fenster nach vorn wölben (Kreisbogen gerechnet):\n")
    log("| Cover | Überdeckung mittig | ungünstigste Seite | nötige Wölbung zum Herausrutschen |")
    log("| --- | --- | --- | --- |")
    for a in (59.0, 59.5, 60.0, 60.5, 61.0):
        if a > 2 * p + 1e-9:
            log(f"| {a:.1f} mm | passt nicht flach in die Mulde | | |")
            continue
        m = a - p - w
        h = math.sqrt(3 * (a - m) * m / 8) if m > 0 else 0.0
        log(f"| {a:.1f} mm | {a / 2 - w:.2f} mm | {m:.2f} mm | {h:.1f} mm |")
    log(f"\n- Das Cover liegt {K.T - (K.Z_LIP - K.SPIEL_Z - K.MULDE_T + 0.25):.1f} mm hinter der Vorderseite (0,25-mm-Papier): Finger und andere Karten reiben nicht darüber.\n")
    N = nase()
    tief = 0.0
    for dy in np.arange(0, 4.5, 0.05):
        tief = max(tief, frei(R, N.translate([0, dy, 0]), (0, 0, -1)))
    log(f"- Federweg der Nase beim Einschieben (Rahmen-Steg): {tief:.2f} mm nach hinten.")

    log("\n## 3. Rastung\n")
    P = K.schiebeplatte()
    log(f"- Nase greift {K.NZ_TOP - K.Z_LIP:.2f} mm in den oberen Steg; ist die Platte ganz nach hinten gedrückt "
        f"({K.SPIEL_DACH * math.sqrt(2):.2f} mm), noch {K.NZ_TOP - K.Z_LIP - K.SPIEL_DACH * math.sqrt(2):.2f} mm.")
    hinten = P.translate([0, 0, -K.SPIEL_DACH * math.sqrt(2) + 0.01])
    log(f"- Nach hinten gedrückt und nach oben gezogen: blockiert = {hits(R, hinten.translate([0, 1.0, 0]))} (muss True sein).")
    ohne = (R ^ P.translate([0, 0.5, 0])).volume() > EPS
    log(f"- Haltefläche 90° (senkrecht zur Zugrichtung): Ziehen drückt die Nase nicht weg. Blockiert bei 0,5 mm Zug: {ohne}.")
    E, b, t, l = 1800.0, K.H - K.BY0, K.BALKEN_T, K.BALKEN_X[1] - K.BALKEN_X[0]
    I = b * t ** 3 / 12
    F = 192 * E * I * tief / l ** 3
    sig = F * l / 8 * (t / 2) / I
    log(f"- Federbalken {l:.0f} × {b:.1f} × {t:.1f} mm, beidseitig fest: Kraft für {tief:.2f} mm ≈ {F:.1f} N, Spannung ≈ {sig:.0f} MPa "
        f"(Dehnung ≈ {sig / E * 100:.2f} %). Annahme E = 1800 MPa (PETG), nicht gemessen.")
    wurzel = K.NY_H - K.NY0
    hebel = (K.Z_LIP + K.NZ_TOP) / 2 - K.BALKEN_T
    sn = 57 * hebel / (K.NASE_B * wurzel ** 2 / 6)
    log(f"- Nase {K.NASE_B:.0f} mm breit, Fuß {wurzel:.1f} mm lang: Fall der Karte auf die Unterkante (Platte 13 g, ca. 450 g Verzögerung "
        f"≈ 57 N, grob geschätzt) biegt den Nasenfuß mit ≈ {sn:.0f} MPa – quer zu den Schichten (Haftung PETG grob 20–30 MPa, nicht gemessen).")
    hl = K.LOCH_X[1] - K.LOCH_X[0]
    Is = 1.0 * K.STEG_OBEN ** 3 / 12
    log(f"- Steg über dem Rastfenster {K.STEG_OBEN:.1f} × {K.LIPPE:.1f} mm, Fenster {hl:.1f} mm breit: bei 50 N Zug ≈ "
        f"{50 * hl / 8 * (K.STEG_OBEN / 2) / Is:.0f} MPa (beidseitig eingespannt gerechnet, ungünstig; PETG ca. 50 MPa).")

    log("\n## 4. Steckteil, Umriss, Einbau\n")
    alt = M.karte_print()
    for yb in (42.5, 43.0):
        cut = M.box(-1, -1, -1, M.CARD_W + 1, yb, M.CARD_T + 1)
        d1, d2 = ((alt ^ cut) - (R ^ cut)).volume(), ((R ^ cut) - (alt ^ cut)).volume()
        log(f"- y < {yb}: alte Karte minus neue {d1:.2f} mm³, neue minus alte {d2:.2f} mm³.")
    fase = (K.vorderfase(K.umriss(), M.CARD_T, K.FASE_A) ^ alt ^ M.box(-1, -1, -1, 71, 42.5, 5)).volume()
    log(f"  (Unterschied = Fase {K.FASE_A} mm vorne an den Seitenkanten ({fase:.2f} mm³) , Rille 0,1 tiefer, neuer NFC-Schacht hinten "
        "und das um 0,8 mm höhere Aufkleberbett (unten wieder voll). Außen wird die Karte nirgends größer, siehe nächste Zeile.)")
    ganz = R + P
    raus = (ganz - K.slab(K.umriss(), 0, M.CARD_T)).volume()
    log(f"- Karte + Platte ragen über den alten Umriss (70 × 112 × 4, Ecken unten R 5, oben R 1,5) hinaus: {raus:.4f} mm³.")
    welt = M.to_world(M._karte_nach_kartenrahmen(ganz))
    kf = M.kartentasche()
    log(f"- Gesteckt im Kartenfach: Überschneidung neue Karte {abs((welt ^ kf).volume()):.4f} mm³ "
        f"(alte Karte {(M.karte_world() ^ kf).volume():.4f} mm³).")
    lid_o, lid_b = M.deckel()
    log(f"- Gesteckt im Deckelschlitz: {abs((welt ^ (lid_o + lid_b)).volume()):.4f} mm³.")
    log(f"- Rille und Einführfase aus model.py übernommen (RAST_ALPHA {M.RAST_ALPHA}°); NFC: Schacht mit Schiebedeckel (Abschnitt 6).")
    log(f"- Gewicht (voll gerechnet, PETG 1,27 g/cm³): Karte {R.volume() / 1000 * 1.27:.0f} g, Platte {P.volume() / 1000 * 1.27:.0f} g.")

    log("\n## 6. NFC-Deckel (Schiebedeckel im Steckteil)\n")
    D, A = K.nfc_deckel(), K.nfc_aufkleber()
    Ro = R - K.nfc_noppe()
    log(f"- Endlage: Deckel ∩ Karte {abs((R ^ D).volume()):.4f} mm³, Deckel ∩ Schiebeplatte {abs((D ^ P).volume()):.4f} mm³, "
        f"Aufkleber ∩ Karte {abs((A ^ R).volume()):.4f}, Aufkleber ∩ Deckel {abs((A ^ D).volume()):.4f} mm³ (alle 0).")
    weg = max((Ro ^ D.translate([0, dy, 0])).volume() for dy in np.arange(0, 42, 0.25))
    log(f"- Einschieben durch den Plattenkanal (0–42 mm, ohne Rastnoppe gerechnet): größte Überschneidung {weg:.4f} mm³ (muss 0 sein).")
    starr = kontakt(Ro, D, (0, 0, -1), 0.5)
    hub = max(frei(K.nfc_noppe(), D.translate([0, dy, 0]), (0, 0, -1)) for dy in np.arange(0.3, 8, 0.1))
    log(f"- Rastung: Über die Noppe muss sich der Deckel {hub:.2f} mm heben; {starr:.2f} mm gibt das Spiel her, {hub - starr:.2f} mm biegt er sich "
        f"(1-mm-Deckel, 28 mm breit, an den Kanten geführt → leichter Klick). Ohne Hub blockiert er nach {kontakt(R, D, (0, 1, 0)):.2f} mm.")
    zmin = D.translate([0, 0, -starr]).bounding_box()[2]
    log(f"- Nach außen gedrückt steht der Deckel bei z {zmin:.2f} mm (0 = Rückseite, negativ hieße vorstehend); normal liegt er {K.SCH_T - K.DK_T:.1f} mm tiefer. "
        f"Nach hinten herausfallen kann er nicht (45°-Kanten greifen je {K.SCH_A + 1.0 - K.DK_SP * math.sqrt(2) - K.SCH_A:.2f} mm unter die Schachtflanken).")
    log(f"- Mit eingesteckter Schiebeplatte: Deckel kann {kontakt(P, D, (0, 1, 0)):.2f} mm nach oben, dann steht er an der Plattenunterkante – "
        "das ist weniger, als er zum Verlassen der Rastmulde bräuchte; heraus kommt er nur, wenn die Platte draußen ist.")
    log(f"- Aufkleber liegt {K.SCH_T + K.BETT_T - M.NFC_T:.1f}–{K.SCH_T + K.BETT_T:.1f} mm hinter der Rückseite (bisher 0,4–0,8): 1,0 mm weiter vom Leser. "
        "Leser schaffte 3 cm durch Plexiglas (Steckbrief) → unkritisch, Lesetest an der ersten Karte.")

    log("\n## 5. Druckbarkeit (fertige STL in Druckausrichtung, Schichten 0,2 mm wie ein Slicer)\n")
    log("Frei = Fläche einer Schicht, die nicht auf der Schicht darunter steht (um 0,2 mm = 45° erweitert): Brücke oder Überhang. "
        "Schmal = Stellen unter 0,42 mm (eine Linienbreite).\n")
    log("| Datei | Höhe | frei (Summe) | wo | schmal (Summe) |")
    log("| --- | --- | --- | --- | --- |")
    import trimesh
    for f in sorted(glob.glob("out/1[456]_karte_*.stl")):
        t = trimesh.load(f)
        m = Manifold(Mesh(vert_properties=np.asarray(t.vertices, dtype=np.float32), tri_verts=np.asarray(t.faces, dtype=np.uint32)))
        top = m.bounding_box()[5]
        prev, frei_s, schmal_s, wo = None, 0.0, 0.0, []
        for z in np.arange(0.1, top, 0.2):
            cs = m.slice(z)
            if prev is not None:
                a = (cs - prev.offset(0.2, JoinType.Round)).area()
                if a > 0.05:
                    frei_s += a
                    wo.append(f"{z - 0.1:.1f}: {a:.0f} mm²")
            sch = (cs - cs.offset(-0.21, JoinType.Round).offset(0.21, JoinType.Round)).area()
            schmal_s += sch
            prev = cs
        log(f"| {os.path.basename(f)} | {top:.2f} | {frei_s:.0f} mm² | {'; '.join(wo[:6]) or '–'} | {schmal_s:.1f} mm² |")

    with open(os.path.join("out", "PRUEFBERICHT_KARTE_SCHIEBEPLATTE.md"), "w") as fh:
        fh.write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
