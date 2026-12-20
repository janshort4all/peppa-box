"""Etiketten für die Karten. Zwei Formate (einstellungen.py, "etikett" → "format"):

  "einschub" (Standard seit 20.12.2026, Karte mit Schiebeplatte): Cover 60 × 60 mm zum Ausschneiden, zwei auf einem
             normalen 10 × 15-Fotoabzug, mit Schnittlinien und einer 50-mm-Messlinie. Das Bild ist 57 mm groß und läuft bis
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


# ---------------------------------------------------------------- Cover zum Einschieben (10 × 15-Abzug)
EIN_COVER_MM = 60.0          # Schnittmaß (Mulde der Schiebeplatte 61, passt von 59 bis 61)
EIN_BILD_MM = 57.0           # Bild; darum herum läuft es bis 60 aus (Fenster 55 → 1 mm Luft je Seite beim Verrutschen)
ABZUG_MM = (101.6, 152.4)    # 4 × 6 Zoll = „10 × 15“, hochkant
EIN_Y_MM = (5.0, 73.0)       # Oberkanten der beiden Cover (Schnittmarken bis 137, darunter Messlinie)
LINIE = (90, 90, 90)


def einschub(einst):
    return (einst or {}).get("format", "sticker") == "einschub"


def _cover_einschub(bild_bytes, titel):
    n, innen = mm_px(EIN_COVER_MM), mm_px(EIN_BILD_MM)
    quelle = _bild_oeffnen(bild_bytes)
    inhalt = (_quadrat(quelle, innen) if quelle else _namensschild(innen, titel)).convert("RGB")
    aus = inhalt.resize((n, n), Image.LANCZOS)            # Auslauf: dasselbe Bild etwas größer dahinter
    aus.paste(inhalt, ((n - innen) // 2, (n - innen) // 2))
    return aus.convert("RGBA")


def _abzug(cover, mit_text=True):
    """Bis zu zwei Cover auf einen 10 × 15-Abzug (hochkant), mit Schnittlinien, Schnittmarken und Messlinie."""
    if len(cover) > len(EIN_Y_MM):
        raise ValueError(f"{len(cover)} Cover, aber nur {len(EIN_Y_MM)} passen auf einen 10 × 15-Abzug")
    bild = Image.new("RGB", (mm_px(ABZUG_MM[0]), mm_px(ABZUG_MM[1])), (255, 255, 255))
    z = ImageDraw.Draw(bild)
    n, x0 = mm_px(EIN_COVER_MM), mm_px((ABZUG_MM[0] - EIN_COVER_MM) / 2)
    st, mark = max(1, mm_px(0.15)), mm_px(4)
    for c, ymm in zip(cover, EIN_Y_MM):
        y0 = mm_px(ymm)
        bild.paste(c.convert("RGB"), (x0, y0))
        z.rectangle([x0, y0, x0 + n - 1, y0 + n - 1], outline=LINIE, width=st)        # Schnittlinie (liegt unter der Lippe)
        for x in (x0, x0 + n - 1):                                                     # Schnittmarken außerhalb
            z.line([(x, y0 - mark), (x, y0 - mm_px(1))], fill=LINIE, width=st)
            z.line([(x, y0 + n + mm_px(1)), (x, y0 + n + mark)], fill=LINIE, width=st)
        for y in (y0, y0 + n - 1):
            z.line([(x0 - mark, y), (x0 - mm_px(1), y)], fill=LINIE, width=st)
            z.line([(x0 + n + mm_px(1), y), (x0 + n + mark, y)], fill=LINIE, width=st)
    if mit_text:
        y, xa, xb = mm_px(146.5), mm_px((ABZUG_MM[0] - 50) / 2), mm_px((ABZUG_MM[0] + 50) / 2)
        z.line([(xa, y), (xb, y)], fill=LINIE, width=max(1, mm_px(0.3)))
        for x in (xa, xb):
            z.line([(x, y - mm_px(1.5)), (x, y + mm_px(1.5))], fill=LINIE, width=max(1, mm_px(0.3)))
        f = _schrift(mm_px(2.6))
        z.text((bild.width / 2, y - mm_px(2.5)), "Messlinie 50 mm · Cover an der Linie auf 60 × 60 mm schneiden",
               font=f, fill=LINIE, anchor="mb")
    return bild


def etikett(bild_bytes, titel, einst):
    """Ein Etikett (Format "einschub": das 60-mm-Cover als Vorschau; zum Drucken einzel() oder bogen())."""
    if einschub(einst):
        return _cover_einschub(bild_bytes, titel)
    return _sticker(bild_bytes, titel, einst)


def einzel(bild, einst):
    """Druckfertige Datei für ein einzelnes Etikett: beim Einschieb-Format ein 10 × 15-Abzug mit einem Cover."""
    return _abzug([bild]) if einschub(einst) else bild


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
    puffer = io.BytesIO()
    bild.save(puffer, "PNG", dpi=(DPI, DPI), optimize=True)
    return puffer.getvalue()


def plaetze(einst):
    """Wie viele Etiketten passen auf einen Bogen (Spalten, Zeilen)?"""
    if einschub(einst):
        return 1, len(EIN_Y_MM)
    spalten, zeilen, _ = stickerbogen.raster(einst["groesse_mm"], einst["rand_mm"], einst["abstand_mm"])
    return spalten, zeilen


def bogen(etiketten, einst):
    """Etiketten (Bilder) auf einen transparenten Bogen 90 × 140 mm legen. Wirft ValueError, wenn zu viele."""
    if einschub(einst):
        return _abzug(etiketten)
    bild, anzahl = stickerbogen.bogen(etiketten, einst["groesse_mm"], einst["rand_mm"], einst["abstand_mm"])
    return bild


def testbogen(einst):
    """Bogen mit Messskala, damit sich an der Station nachmessen lässt, wie groß und wie genau gedruckt wird."""
    if einschub(einst):
        return _abzug([stickerbogen.teststicker(EIN_COVER_MM, i + 1) for i in range(len(EIN_Y_MM))])
    _, _, ecken = stickerbogen.raster(einst["groesse_mm"], einst["rand_mm"], einst["abstand_mm"])
    stuecke = [stickerbogen.teststicker(einst["groesse_mm"], i + 1) for i in range(len(ecken))]
    return bogen(stuecke, einst)
