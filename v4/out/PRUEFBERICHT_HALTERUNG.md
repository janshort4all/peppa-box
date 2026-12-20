# Prüfbericht Halterung fürs Auto

Erzeugt von `v4/halterung_check.py`. Alle Maße in mm.

## 1 Netz und Bauraum
- dicht: **True**, Volumen 320.2 cm³ (PETG voll ≈ 407 g)
- Maße 148.6 × 180.2 × 148.6 (Bauraum Centauri Carbon 2: 256 × 256 × 256)

## 2 Kollision in Endlage
- Korpus: 0.000 mm³ ✓
- Boden: 0.000 mm³ ✓
- Deckel: 0.000 mm³ ✓
- Gitter: 0.000 mm³ ✓
- Drehknopf: 0.000 mm³ ✓
- Ein-Taste: 0.000 mm³ ✓
- Karte: 0.000 mm³ ✓

## 3 Einschiebeweg (Box auf Bodenhöhe von vorn, y −200 → 0, Schritt 2 mm; Zunge federt weg)
- Kollisionen: 0 ✓
- Nase gedrückt (Spitze −6,3 mm): Oberkante z -0.3 unter der Box-Unterseite z 0 ✓
- Dehnung in der Zunge beim Drücken 0.67 % (PETG dauerfest bis ca. 1,5 %), Daumenkraft ≈ 16 N

## 4 Halt in jeder Richtung (Luft zwischen Box und Anschlag)
- nach oben: Lippe hinten 0.6 über der Oberkante, greift 2.5 über den Wandrand (Wand oben 3,0)
- nach vorn: Nase 0.8 vor der Box, senkrechte Fläche 6.0 hoch (Gitter beginnt über z 11,4)
- nach hinten: Rückwand 0.8, Rippen 0.5 → Restluft 0.3
- seitlich: Ränder 8 hoch, Eckumgriffe ab y 116, Rippen → Restluft 0.3
- Kippen nach vorn (um die vordere Unterkante): hintere Oberkante steigt → Lippe. Kippen nach hinten: Rückwand. Abheben vorne (um die Lippe): vordere Unterkante läuft nach vorn → Nase. Seitlich kippen: Eckumgriffe + Lippe.
- Drehknopf (y 67–101) bis Eckumgriff: 15 mm ✓; Klinke (z 24, Mutter ab z 20) über dem Rand (z 8) ✓
- Riemenpunkt links (y 104, z 118) bis Eckumgriff: 12 mm – **offen: Riemen montiert? Kopf-Ø/Breite?**
- Ein-Taste endet bei y 116.5, Lippe beginnt bei y 137.5 ✓; Karte endet bei y 128 ✓

## 5 Überhänge beim Druck (Boden auf der Platte)
- nach unten weisende Flächen flacher als 44° gegen die Waagerechte (45°-Schrägen zählen als druckbar), nicht auf der Platte: 1250 mm²
  - Lippe (Überhang 3,3): 566 mm²
  - Fenster oben (Brücke): 246 mm²
  - Zungentasche / Nase: 6 mm²
  - Decke der Gurtrinne (4 mm Überhang): 226 mm²
  - sonstige: 205.2 mm² (unterste 0,4 mm an der Abstandsleiste, Enden der Rippen)
    Lage (x, y, z) Beispiel: [[54.3, 144.1, -4.6], [54.3, 144.2, -4.6], [54.2, 144.2, -4.7]]

## 6 Festigkeit
Annahmen: Box **1,5 kg** (geschätzt aus Modell: Druckteile ≈ 580 cm³ PETG + Elektronik ≈ 1,0–1,2 kg; wiegen!), Schale 346 g, G = 18.1 N; Gurt 30° gegen die Senkrechte, **zweisträngig** (Schlaufe); PETG gedruckt: in der Schicht 40 MPa, zwischen den Schichten 20 MPa, bei 60 °C (Sommer, geparkt) die Hälfte. Kerbfaktor 2 an Übergängen. Druck in Einbaulage: Schichten liegen waagerecht.

| Lastfall | Bauteil | Spannung | Richtung zur Schicht | zulässig bei 60 °C | Sicherheit |
| --- | --- | --- | --- | --- | --- |
| Stand | Umlenkecke (Schub am Mittelblock) | 0.13 MPa | in der Schicht | 20 MPa | 157.2 |
| Schlagloch 3 g | Umlenkecke (Schub am Mittelblock) | 0.38 MPa | in der Schicht | 20 MPa | 52.4 |
| Aufprall hinten 10 g | Umlenkecke (Schub am Mittelblock) | 2.20 MPa | in der Schicht | 20 MPa | 9.1 |
| Aufprall hinten 10 g | Umlenkecke (Pressung durch die Bandkante) | 8.36 MPa | in der Schicht | 20 MPa | 2.4 |
| Stand | Boden vor den Eckumgriffen | 2.07 MPa | in der Schicht | 20 MPa | 9.7 |
| Schlagloch 3 g | Boden vor den Eckumgriffen | 6.20 MPa | in der Schicht | 20 MPa | 3.2 |
| Stand | Rückwand + Eckumgriffe | 0.94 MPa | quer (z) | 10 MPa | 10.6 |
| Schlagloch 3 g | Rückwand + Eckumgriffe | 2.82 MPa | quer (z) | 10 MPa | 3.5 |
| Aufprall hinten 10 g | Rückwand auf Höhe der Fenster (Zug) | 1.67 MPa | quer (z) | 10 MPa | 6.0 |
| Aufprall hinten 10 g | Querriegel vor der Nase | 12.65 MPa | in der Schicht | 20 MPa | 1.6 |
| Aufprall hinten 10 g | Zunge (nur Biegung aus dem Kraftpaar) | 9.91 MPa | in der Schicht | 20 MPa | 2.0 |
| Aufprall hinten 10 g | Lippe hinten | 4.21 MPa | in der Schicht | 20 MPa | 4.7 |

Rinne: Stränge 90 mm auseinander, Mittelblock über der Rinne 63 × 16.6 mm, Umlenkradius 15 mm.

Zunge trägt keine Längskraft (Nase liegt mit 0.5 mm Luft am Querriegel an) → kein Knicken. Pressung Box ↔ Nase 0.7 MPa, Nase ↔ Riegel 0.7 MPa.

Gurt (Stabilit PP 25 mm, 80 kg ≈ 785 N): je Strang beim Aufprall 181 N. Am diagonalen Umschlag trägt das Band ungleich über die Breite; gerechnet mit halber Belastbarkeit (≈ 392 N) → Sicherheit 2.2. Klemmschloss 60 kg ≈ 589 N an den Stangen, ein Strang → 3.3; im Stand 10 N je Strang. Oben läuft das Band waagerecht um beide Kopfstützenstangen (auch dort umgeschlagen).

## Ergebnis: alle Prüfungen bestanden ✓
