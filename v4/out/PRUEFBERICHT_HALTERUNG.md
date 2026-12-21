# Prüfbericht Halterung fürs Auto

Erzeugt von `v4/halterung_check.py`. Alle Maße in mm.

## 1 Netz und Bauraum
- dicht: **True**, Volumen 280.9 cm³ (PETG voll ≈ 357 g)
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
- nach unten weisende Flächen flacher als 44° gegen die Waagerechte (45°-Schrägen zählen als druckbar), nicht auf der Platte: 2203 mm²
  - Lippe (Überhang 3,3): 566 mm²
  - Fenster oben (Brücke): 246 mm²
  - Zungentasche / Nase: 6 mm²
  - Schnallen: Unterseiten der Stege (Brücken 28 mm): 1180 mm²
  - sonstige: 205.2 mm² (unterste 0,4 mm an der Abstandsleiste, Enden der Rippen)
    Lage (x, y, z) Beispiel: [[54.3, 144.1, -4.6], [54.3, 144.2, -4.6], [54.2, 144.2, -4.7]]

## 6 Festigkeit
Annahmen: Box **1,5 kg** (geschätzt aus Modell: Druckteile ≈ 580 cm³ PETG + Elektronik ≈ 1,0–1,2 kg; wiegen!), Schale 303 g, G = 17.7 N; Gurt 30° gegen die Senkrechte, **zwei Stränge** (je Ende eine eingebaute Schnalle); PETG gedruckt: in der Schicht 40 MPa, zwischen den Schichten 20 MPa, bei 60 °C (Sommer, geparkt) die Hälfte. Kerbfaktor 2 an Übergängen. Druck in Einbaulage: Schichten liegen waagerecht.

| Lastfall | Bauteil | Spannung | Richtung zur Schicht | zulässig bei 60 °C | Sicherheit |
| --- | --- | --- | --- | --- | --- |
| Stand | Schnalle: Mittelsteg (Biegung) | 0.38 MPa | in der Schicht (x) | 20 MPa | 52.2 |
| Schlagloch 3 g | Schnalle: Mittelsteg (Biegung) | 1.15 MPa | in der Schicht (x) | 20 MPa | 17.4 |
| Aufprall hinten 10 g | Schnalle: Mittelsteg (Biegung) | 6.63 MPa | in der Schicht (x) | 20 MPa | 3.0 |
| Aufprall hinten 10 g | Schnalle: oberer Steg (Biegung) | 6.90 MPa | in der Schicht (x) | 20 MPa | 2.9 |
| Stand | Boden vor den Eckumgriffen | 2.02 MPa | in der Schicht | 20 MPa | 9.9 |
| Schlagloch 3 g | Boden vor den Eckumgriffen | 6.06 MPa | in der Schicht | 20 MPa | 3.3 |
| Stand | Rückwand + Eckumgriffe | 0.92 MPa | quer (z) | 10 MPa | 10.9 |
| Schlagloch 3 g | Rückwand + Eckumgriffe | 2.76 MPa | quer (z) | 10 MPa | 3.6 |
| Aufprall hinten 10 g | Rückwand auf Höhe der Fenster (Zug) | 1.63 MPa | quer (z) | 10 MPa | 6.1 |
| Aufprall hinten 10 g | Querriegel vor der Nase | 12.65 MPa | in der Schicht | 20 MPa | 1.6 |
| Aufprall hinten 10 g | Zunge (nur Biegung aus dem Kraftpaar) | 9.91 MPa | in der Schicht | 20 MPa | 2.0 |
| Aufprall hinten 10 g | Lippe hinten | 4.21 MPa | in der Schicht | 20 MPa | 4.7 |

Selbsthemmung der Schnalle (Reibungszahl 0.25 angenommen): nach 90° um den oberen Steg und 180° um den Mittelsteg muss das lose Ende noch 0.31 · T halten; die Klemmung unter dem tragenden Strang liefert 0.71 · T → Faktor 2.3. Beides wächst mit T: hält die Schnalle bei kräftigem Zug von Hand (≥ 20 kg, mehr als 18 kg je Strang beim Aufprall), hält sie auch beim Aufprall. Ab Reibungszahl ≈ 0,17 hält sie nicht mehr.

Zunge trägt keine Längskraft (Nase liegt mit 0.5 mm Luft am Querriegel an) → kein Knicken. Pressung Box ↔ Nase 0.7 MPa, Nase ↔ Riegel 0.7 MPa.

Gurt (Stabilit PP 25 mm, 80 kg ≈ 785 N), Dicke 1.5 mm (Annahme Jan): zwei Stränge, je Strang beim Aufprall 177 N → Sicherheit 4.4; oben, wo das Band vor den Stangen umschlägt, mit halber Belastbarkeit → 2.2. Im Stand 10 N je Strang. Kein Klemmschloss nötig.

## Ergebnis: alle Prüfungen bestanden ✓
