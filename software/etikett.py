"""Etiketten für die Karten. Zwei Formate (einstellungen.py, "etikett" → "format"):

  "einschub" (Standard seit 20.12.2026, Karte mit Schiebeplatte): Cover 60 × 60 mm zum Ausschneiden, mit Schnittlinien
             und einer 50-mm-Messlinie; "papier": "a4" (Standard, 12 Cover, Druck zu Hause) oder "10x15" (2 Cover, Fotoabzug). Das Bild ist 57 mm groß und läuft bis
             60 mm aus; das Kartenfenster zeigt 55 × 55, der Rand liegt unter der Lippe (Maße: v4/karte_schiebe.py).
  "sticker"  (alte Karte): Freiform-Sticker wie unten beschrieben.

Freiform-Sticker: quadratisch, abgerundete Ecken, weißer Rand, transparenter Hintergrund.

Gedacht für den Freiform-Sticker an der Fotostation (dm/CEWE): Die Station erkennt freigestellte Motive und
schneidet an der Kontur. Standardgröße 40 × 40 mm (einstellbar in einstellungen.py, "etikett"), 300 dpi.

  etikett(bild, titel, einst)   ein Etikett als Bild (RGBA); ohne Cover entsteht ein oranges Namensschild
  png_bytes(bild)               PNG mit Auflösungsangabe (300 dpi), zum Herunterladen
  bogen(etiketten, einst)       mehrere Etiketten auf einen Bogen 90 × 140 mm (Seitenverhältnis des Freiform-Bogens)

Braucht Pillow (apt: python3-pil, steht in dienst_einrichten.sh). Fehlt es, meldet verfuegbar() False.
"""
import io
import os

try:
    from PIL import Image, ImageDraw, ImageFont, ImageOps
except ImportError:                                       # Eltern-Seite zeigt dann einen Hinweis
    Image = None

import stickerbogen

DPI = stickerbogen.DPI
ORANGE = (232, 121, 43, 255)
BEIGE = (251, 246, 239, 255)
WEISS = (255, 255, 255, 255)
LOGO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web", "logo.png")
SCHRIFTEN = ("DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
             "LiberationSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
             "Arial Bold.ttf")


def verfuegbar():
    return Image is not None


def mm_px(mm, dpi=DPI):
    return int(round(mm / 25.4 * dpi))


def _runde_maske(n, radius_px, faktor=4):
    """Weich abgerundetes Quadrat n × n als Alphamaske (vierfach gezeichnet, dann verkleinert)."""
    gross = Image.new("L", (n * faktor, n * faktor), 0)
    ImageDraw.Draw(gross).rounded_rectangle([0, 0, n * faktor - 1, n * faktor - 1],
                                            radius=max(0, radius_px) * faktor, fill=255)
    return gross.resize((n, n), Image.LANCZOS)


def _schrift(groesse):
    for name in SCHRIFTEN:
        try:
            return ImageFont.truetype(name, groesse)
        except OSError:
            pass
    try:
        return ImageFont.load_default(groesse)           # Pillow >= 10.1: eingebaute skalierbare Schrift
    except TypeError:
        return ImageFont.load_default()


def _umbrechen(zeichner, text, schrift, breite):
    zeilen, aktuell = [], ""
    for wort in text.split():
        probe = (aktuell + " " + wort).strip()
        if aktuell and zeichner.textlength(probe, font=schrift) > breite:
            zeilen.append(aktuell)
            aktuell = wort
        else:
            aktuell = probe
    if aktuell:
        zeilen.append(aktuell)
    return zeilen


def _bild_oeffnen(daten):
    if not daten or Image is None:
        return None
    try:
        b = Image.open(io.BytesIO(daten))
        b.load()
        b = ImageOps.exif_transpose(b).convert("RGB")
    except Exception:                                     # kaputte oder fremde Datei: wie "kein Cover"
        return None
    return b if min(b.size) >= 16 else None


def _quadrat(b, n):
    k = min(b.size)
    links, oben = (b.width - k) // 2, (b.height - k) // 2
    return b.crop((links, oben, links + k, oben + k)).resize((n, n), Image.LANCZOS)


def _namensschild(n, titel):
    """Ohne Cover: oranges Feld mit dem Logo und dem Titel in Beige."""
    feld = Image.new("RGBA", (n, n), ORANGE)
    z = ImageDraw.Draw(feld)
    oben = int(n * 0.10)
    try:
        logo = Image.open(LOGO).convert("RGBA")
        breite = int(n * 0.62)
        logo = logo.resize((breite, int(logo.height * breite / logo.width)), Image.LANCZOS)
        beige = Image.new("RGBA", logo.size, BEIGE)
        beige.putalpha(logo.getchannel("A"))
        feld.alpha_composite(beige, ((n - breite) // 2, oben))
        oben += logo.height + int(n * 0.06)
    except OSError:
        pass
    text = (titel or "").strip()
    if text:
        platz_h, platz_b = n - oben - int(n * 0.08), int(n * 0.84)
        for groesse in range(int(n * 0.15), int(n * 0.06), -2):
            schrift = _schrift(groesse)
            zeilen = _umbrechen(z, text, schrift, platz_b)
            if len(zeilen) * groesse * 1.2 <= platz_h and all(z.textlength(l, font=schrift) <= platz_b for l in zeilen):
                break
        zeilen = zeilen[:max(1, int(platz_h // (groesse * 1.2)))]
        y = oben + (platz_h - len(zeilen) * groesse * 1.2) / 2
        for zeile in zeilen:
            z.text((n / 2, y), zeile, font=schrift, fill=BEIGE, anchor="mt")
            y += groesse * 1.2
    return feld.convert("RGB")


# ---------------------------------------------------------------- Cover zum Einschieben
EIN_COVER_MM = 60.0          # Schnittmaß (Mulde der Schiebeplatte 61, passt von 59 bis 61)
EIN_BILD_MM = 57.0           # Bild; darum herum läuft es bis 60 aus (Fenster 55 → 1 mm Luft je Seite beim Verrutschen)
# Bögen: Seite (mm, hochkant), linke und obere Kanten der Cover (mm), Höhe der Messlinie. A4 = Druck zu Hause (Standard),
# Ränder ≥ 9 mm, damit auch Drucker mit breitem unbedrucktem Rand alles drucken; 10 × 15 = Fotoabzug am Automaten.
BOEGEN = {
    "a4": {"seite": (210.0, 297.0), "x": (9.0, 75.0, 141.0), "y": (14.0, 80.0, 146.0, 212.0), "linie_y": 286.0},
    "10x15": {"seite": (101.6, 152.4), "x": (20.8,), "y": (5.0, 73.0), "linie_y": 146.5},
}
EIN_Y_MM = BOEGEN["10x15"]["y"]
LINIE = (90, 90, 90)


def einschub(einst):
    return (einst or {}).get("format", "sticker") == "einschub"


def papier(einst):
    p = (einst or {}).get("papier", "a4")
    return p if p in BOEGEN else "a4"


def _cover_einschub(bild_bytes, titel):
    n, innen = mm_px(EIN_COVER_MM), mm_px(EIN_BILD_MM)
    quelle = _bild_oeffnen(bild_bytes)
    inhalt = (_quadrat(quelle, innen) if quelle else _namensschild(innen, titel)).convert("RGB")
    aus = inhalt.resize((n, n), Image.LANCZOS)            # Auslauf: dasselbe Bild etwas größer dahinter
    aus.paste(inhalt, ((n - innen) // 2, (n - innen) // 2))
    return aus.convert("RGBA")


def _abzug(cover, art="a4", mit_text=True):
    """Cover auf einen Bogen (A4 oder 10 × 15, hochkant), mit Schnittlinien, kurzen Schnittmarken und Messlinie."""
    b = BOEGEN[art]
    plaetze = [(x, y) for y in b["y"] for x in b["x"]]
    if len(cover) > len(plaetze):
        raise ValueError(f"{len(cover)} Cover, aber nur {len(plaetze)} passen auf einen Bogen ({art})")
    bild = Image.new("RGB", (mm_px(b["seite"][0]), mm_px(b["seite"][1])), (255, 255, 255))
    z = ImageDraw.Draw(bild)
    n, st, a, e = mm_px(EIN_COVER_MM), max(1, mm_px(0.15)), mm_px(1.0), mm_px(2.8)
    for c, (xmm, ymm) in zip(cover, plaetze):
        x0, y0 = mm_px(xmm), mm_px(ymm)
        bild.paste(c.convert("RGB"), (x0, y0))
        z.rectangle([x0, y0, x0 + n - 1, y0 + n - 1], outline=LINIE, width=st)        # Schnittlinie (liegt unter der Lippe)
        for x in (x0, x0 + n - 1):                                                     # Schnittmarken außerhalb
            z.line([(x, y0 - e), (x, y0 - a)], fill=LINIE, width=st)
            z.line([(x, y0 + n + a), (x, y0 + n + e)], fill=LINIE, width=st)
        for y in (y0, y0 + n - 1):
            z.line([(x0 - e, y), (x0 - a, y)], fill=LINIE, width=st)
            z.line([(x0 + n + a, y), (x0 + n + e, y)], fill=LINIE, width=st)
    if mit_text:
        w = b["seite"][0]
        y, xa, xb = mm_px(b["linie_y"]), mm_px((w - 50) / 2), mm_px((w + 50) / 2)
        z.line([(xa, y), (xb, y)], fill=LINIE, width=max(1, mm_px(0.3)))
        for x in (xa, xb):
            z.line([(x, y - mm_px(1.5)), (x, y + mm_px(1.5))], fill=LINIE, width=max(1, mm_px(0.3)))
        f = _schrift(mm_px(2.6))
        z.text((bild.width / 2, y - mm_px(2.5)), "Messlinie 50 mm · Cover an der Linie auf 60 × 60 mm schneiden",
               font=f, fill=LINIE, anchor="mb")
    return bild


def pdf_bytes(bild):
    """Bogen als PDF in genau der richtigen Seitengröße (300 dpi) – zum Drucken mit 100 % / tatsächlicher Größe."""
    puffer = io.BytesIO()
    bild.convert("RGB").save(puffer, "PDF", resolution=float(DPI))
    return puffer.getvalue()


def etikett(bild_bytes, titel, einst):
    """Ein Etikett (Format "einschub": das 60-mm-Cover als Vorschau; zum Drucken einzel() oder bogen())."""
    if einschub(einst):
        return _cover_einschub(bild_bytes, titel)
    return _sticker(bild_bytes, titel, einst)


def einzel(bild, einst):
    """Druckfertige Datei für ein einzelnes Etikett: beim Einschieb-Format ein 10 × 15-Abzug mit einem Cover."""
    return _abzug([bild], papier(einst)) if einschub(einst) else bild


def _sticker(bild_bytes, titel, einst):
    """Ein Freiform-Sticker. `einst` ist einstellungen['etikett']. Rückgabe: Bild RGBA (n × n Pixel, 300 dpi)."""
    n = mm_px(einst["groesse_mm"])
    weiss = mm_px(einst["weiss_mm"]) if einst["weiss_mm"] > 0 else 0
    ecke = mm_px(einst["ecke_mm"])
    innen = n - 2 * weiss
    quelle = _bild_oeffnen(bild_bytes)
    inhalt = _quadrat(quelle, innen) if quelle else _namensschild(innen, titel)
    aus = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    aussen = _runde_maske(n, ecke)
    if weiss:
        aus.paste(Image.new("RGBA", (n, n), WEISS), (0, 0), aussen)
    inhalt = inhalt.convert("RGBA")
    aus.paste(inhalt, (weiss, weiss), _runde_maske(innen, ecke - weiss))
    if not weiss:                                         # ohne Weißrand: Kontur ist das Cover selbst
        aus.putalpha(aussen)
    return aus


def png_bytes(bild):
    """PNG mit 300 dpi. Große Bögen (A4) ohne „optimize“: das dauert auf dem Pi 3A+ sonst mehr als eine Minute."""
    puffer = io.BytesIO()
    bild.save(puffer, "PNG", dpi=(DPI, DPI), optimize=bild.width * bild.height <= 4_000_000)
    return puffer.getvalue()


VORSCHAU_PX = 700


def vorschau(bild):
    """Kleines Bild für die Anzeige in der App (Bögen sind sonst 2480 × 3508 px, 14 MB)."""
    if bild.width <= VORSCHAU_PX:
        return bild
    return bild.resize((VORSCHAU_PX, round(bild.height * VORSCHAU_PX / bild.width)), Image.LANCZOS)


def plaetze(einst):
    """Wie viele Etiketten passen auf einen Bogen (Spalten, Zeilen)?"""
    if einschub(einst):
        b = BOEGEN[papier(einst)]
        return len(b["x"]), len(b["y"])
    spalten, zeilen, _ = stickerbogen.raster(einst["groesse_mm"], einst["rand_mm"], einst["abstand_mm"])
    return spalten, zeilen


def bogen(etiketten, einst):
    """Etiketten (Bilder) auf einen transparenten Bogen 90 × 140 mm legen. Wirft ValueError, wenn zu viele."""
    if einschub(einst):
        return _abzug(etiketten, papier(einst))
    bild, anzahl = stickerbogen.bogen(etiketten, einst["groesse_mm"], einst["rand_mm"], einst["abstand_mm"])
    return bild


def testbogen(einst):
    """Bogen mit Messskala, damit sich an der Station nachmessen lässt, wie groß und wie genau gedruckt wird."""
    if einschub(einst):
        sp, ze = plaetze(einst)
        return _abzug([stickerbogen.teststicker(EIN_COVER_MM, i + 1) for i in range(sp * ze)], papier(einst))
    _, _, ecken = stickerbogen.raster(einst["groesse_mm"], einst["rand_mm"], einst["abstand_mm"])
    stuecke = [stickerbogen.teststicker(einst["groesse_mm"], i + 1) for i in range(len(ecken))]
    return bogen(stuecke, einst)
