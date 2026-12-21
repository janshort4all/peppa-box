# Prüfbericht Halterung fürs Auto

Erzeugt von `v4/halterung_check.py`. Alle Maße in mm.

## 1 Netz und Bauraum
- dicht: **True**, Volumen 321.9 cm³ (PETG voll ≈ 409 g)
- Maße 148.6 × 198.7 × 148.6 (Bauraum Centauri Carbon 2: 256 × 256 × 256)

## 2 Kollision in Endlage
- Korpus: 0.000 mm³ ✓
- Boden: 0.000 mm³ ✓
- Deckel: 0.000 mm³ ✓
- Gitter: 0.000 mm³ ✓
- Drehknopf: 0.000 mm³ ✓
- Ein-Taste: 0.000 mm³ ✓
- Karte: 0.000 mm³ ✓

## 2a Ladekabel beim Fahren (gerader Stecker, Gehäuse 20 mm, Kabel Ø 4.0, Bogen R 16 = 4 × Ø; Werte vorläufig)
- Stecker und Kabel gegen die Schale: 0.000 mm³ ✓ (Gehäuse durchs rechte Fenster, Kabel hinter der Rückwand)
- Steckergehäuse gegen die Box (steckt 2.9 mm in der Öffnung 10,8 × 7): 0.000 mm³ ✓
- Abstand Rückwand ↔ Lehne 32.5 mm (bisher 14); Kabelbogen bis zur Lehne 2.1 mm ✓
- Kabel läuft bei x 112 nach unten, Leiste endet bei x 104: 6.0 mm Luft ✓

## 3 Einschiebeweg (Box auf Bodenhöhe von vorn, y −200 → 0, Schritt 2 mm; Zunge federt weg)
- Kollisionen: 0 ✓
- Nase gedrückt (Spitze −6,3 mm): Oberkante z -0.3 unter der Box-Unterseite z 0 ✓
- Dehnung in der Zunge beim Drücken 0.69 % (PETG dauerfest bis ca. 1,5 %), Daumenkraft ≈ 20 N (bei 60 °C ≈ 10 N)
- Spitze gedrückt: Oberseite z -2.7 unter der Box-Unterseite ✓

## 4 Halt in jeder Richtung (Luft zwischen Box und Anschlag)
- nach oben: Lippe hinten 0.6 über der Oberkante, greift 2.5 über den Wandrand (Wand oben 3,0)
- nach vorn: Nase 0.8 vor der Box, senkrechte Fläche 6.0 hoch (Gitter beginnt über z 11,4); 45°-Spitze innen, Box liegt nach 0.6 mm an ihr an
  - Box 0.58 vor: 0.000 mm³ (frei) ✓; 0.65 vor: 1.06 mm³ (Spitze sitzt in der Fase) ✓; ganz hinten an den Rippen: 0.000 mm³ ✓
- nach hinten: Rückwand 0.8, Rippen 0.5 → Restluft 0.3
- seitlich: Ränder 8 hoch, Eckumgriffe ab y 116, Rippen → Restluft 0.3
- Kippen nach vorn (um die vordere Unterkante): hintere Oberkante steigt → Lippe. Kippen nach hinten: Rückwand. Abheben vorne (um die Lippe): vordere Unterkante läuft nach vorn → Nase. Seitlich kippen: Eckumgriffe + Lippe.
- Lösen: Bei geneigter Lehne (25°) rutscht die Box im Stand nach vorn und liegt an der Spitze. Wer dann nur auf die Nase drückt, muss über die Fase die Box zurückschieben: ≈ 20 + 23 = 43 N mit dem Daumen. Wer die Box vorher mit den Fingern 1 mm nach hinten drückt (≈ 11 N), braucht nur ≈ 20 N. Spiel vorn–hinten 0.9 mm.
- Drehknopf (y 67–101) bis Eckumgriff: 15 mm ✓; Klinke (z 24, Mutter ab z 20) über dem Rand (z 8) ✓
- Riemenpunkt links (y 104, z 118) bis Eckumgriff: 12 mm – **offen: Riemen montiert? Kopf-Ø/Breite?**
- Ein-Taste endet bei y 116.5, Lippe beginnt bei y 137.5 ✓; Karte endet bei y 128 ✓

## 5 Überhänge beim Druck (Boden auf der Platte)
- nach unten weisende Flächen flacher als 44° gegen die Waagerechte (45°-Schrägen zählen als druckbar), nicht auf der Platte: 1033 mm²
  - Lippe (Überhang 3,3): 566 mm²
  - Fenster oben (Brücke): 246 mm²
  - Zungentasche / Nase: 8 mm²
  - Schraubenlöcher waagerecht (Ø 2,5–6,2): 76 mm²
  - sonstige: 137.1 mm² (unterste 0,4 mm an der Abstandsleiste, Enden der Rippen)
    Lage (x, y, z) Beispiel: [[59.5, 144.4, -4.8], [59.5, 144.5, -4.8], [59.4, 144.7, -4.9]]

## 6 Festigkeit
Annahmen: Box **1,5 kg** (geschätzt aus Modell: Druckteile ≈ 580 cm³ PETG + Elektronik ≈ 1,0–1,2 kg; wiegen!), Schale 347 g, G = 18.1 N; Gurt 30° gegen die Senkrechte, **zwei Stränge** (je Ende in einer Gurttasche verschraubt); PETG gedruckt: in der Schicht 40 MPa, zwischen den Schichten 20 MPa, bei 60 °C (Sommer, geparkt) die Hälfte. Kerbfaktor 2 an Übergängen. Druck in Einbaulage: Schichten liegen waagerecht.

| Lastfall | Bauteil | Spannung | Richtung zur Schicht | zulässig bei 60 °C | Sicherheit |
| --- | --- | --- | --- | --- | --- |
| Stand | Lochleibung Außenwand (je Schraube) | 0.35 MPa | quer (z) | 10 MPa | 28.7 |
| Schlagloch 3 g | Lochleibung Außenwand (je Schraube) | 1.05 MPa | quer (z) | 10 MPa | 9.6 |
| Aufprall hinten 10 g | Lochleibung Außenwand (je Schraube) | 6.04 MPa | quer (z) | 10 MPa | 1.7 |
| Aufprall hinten 10 g | Lochleibung hinter dem Gurt | 4.20 MPa | quer (z) | 10 MPa | 2.4 |
| Aufprall hinten 10 g | Ausreißen Außenwand nach oben (oberste Schraube) | 2.45 MPa | in der Schicht | 20 MPa | 8.2 |
| Stand | Boden vor den Eckumgriffen | 2.07 MPa | in der Schicht | 20 MPa | 9.7 |
| Schlagloch 3 g | Boden vor den Eckumgriffen | 6.21 MPa | in der Schicht | 20 MPa | 3.2 |
| Stand | Rückwand + Eckumgriffe | 0.94 MPa | quer (z) | 10 MPa | 10.6 |
| Schlagloch 3 g | Rückwand + Eckumgriffe | 2.82 MPa | quer (z) | 10 MPa | 3.5 |
| Aufprall hinten 10 g | Rückwand auf Höhe der Fenster (Zug) | 1.67 MPa | quer (z) | 10 MPa | 6.0 |
| Aufprall hinten 10 g | Zunge direkt hinter der Nase (Zug + Biegung, Kerbfaktor 2) | 12.38 MPa | in der Schicht | 20 MPa | 1.6 |
| Aufprall hinten 10 g | Zunge am Ende des verstärkten Halses (Kerbfaktor 2) | 9.39 MPa | in der Schicht | 20 MPa | 2.1 |
| Aufprall hinten 10 g | Zunge an der Wurzel (Kerbfaktor 2) | 10.02 MPa | in der Schicht | 20 MPa | 2.0 |
| Aufprall hinten 10 g | Spitze: Abscheren am Ansatz (50 × 0.6) | 4.91 MPa | in der Schicht (Schub) | 10 MPa | 2.0 |
| Aufprall hinten 10 g | Spitze ↔ Fase der Box: Pressung (ohne Reibung) | 7.36 MPa | Druck | 25 MPa | 3.4 |
| Aufprall hinten 10 g | Lippe hinten | 4.21 MPa | in der Schicht | 20 MPa | 4.7 |

Gurt: beide Enden doppelt umgeschlagen in je einer Gurttasche (28 × 3.8 × 30 mm), je 2 Senkschrauben 3 × 16 quer (zweischnittig: vor dem Gurt in der Außenwand, dahinter 7.2 mm Gewinde), Spitze 1.5 mm vor der Innenseite der Rückwand. Lagen im Schlitz von außen: tragender Strang bis zur Falz, dann das umgeschlagene Ende; beide Lagen durchbohrt.

Wie viel das PP-Gewebe an einem Schraubenloch trägt, gibt kein Hersteller an. Je Schraube und Lage beim Aufprall 45 N. Nachweis am fertigen Teil: Schale am Band aufhängen und kräftig ziehen, etwa 20 kg (mehr als 18 kg je Strang beim Aufprall).

**Rastung unter Last (Aufprall hinten, Box drückt nach vorn).** Die Zunge wird gezogen (ihre Wurzel liegt hinter der Nase). Die Box drückt aber 6.2 mm über der Zungenachse; dieses Moment biegt die Zunge nach unten wie ein Daumen. Ohne Gegenmaßnahme läge die Nase erst nach 10° Drehung am Querriegel an und wäre dann um 7.4 mm abgesunken – bei 60 °C schon ab 88 N (6.0 g), bei 23 °C ab 176 N. Der Querriegel kann das nicht verhindern, und Reibung (nötig μ ≥ 0.14) ist kein verlässlicher Halt. **Deshalb die 45°-Spitze:** Ihre Unterseite liegt parallel zur Fase der Boden-Oberkante. Drückt die Box nach vorn, liegt sie nach 0.6 mm an der Spitze an (an der ebenen Nasenfläche erst nach 0.8 mm). Um abzusinken, müsste die Nase die Box über die Fase zurückschieben – gegen die Last. Das ist Formschluss, unabhängig von der Reibung (gilt bis μ = 0,75 auf der Fase). Die Fase schiebt die Spitze dabei um bis zu 0,2 mm hoch, dann liegt die Box auch an der ebenen Fläche an; die Hauptlast geht dann tiefer (z ≈ 2) über die ebene Fläche, die Spitze hält die Nase nur oben. Gerechnet wird trotzdem so, als säße die ganze Kraft oben an der Spitze (z 3.6). Bis zur Korpus-Unterkante bleiben 0,2 mm, also Spiel für Toleranzen. Der Querriegel trägt nicht mehr: Die Nase kippt unter Last vom Riegel weg.

Gurt (Stabilit PP 25 mm, 80 kg ≈ 785 N), Dicke 1.5 mm (Annahme Jan): zwei Stränge, je Strang beim Aufprall 181 N → 4.3-fach am ungelochten Band; oben, wo das Band vor den Stangen umschlägt, mit halber Belastbarkeit → 2.2. An den Schraubenlöchern: siehe oben (Nachweis durch Zugprobe). Im Stand 10 N je Strang.

## Ergebnis: alle Prüfungen bestanden ✓
