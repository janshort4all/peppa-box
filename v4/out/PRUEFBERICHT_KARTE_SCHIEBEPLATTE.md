# Prüfbericht Karte mit Schiebeplatte (karte_schiebe_check.py)

Fenster 57.0 × 57.0 mm, Mulde 60.6 × 60.6 × 0.6 mm, Cover 60 × 60 mm.

## 1. Endlage und Spiel (je Probedruck-Spiel)

| Spiel | Überschneidung | vor (Lippe) | zurück (Dach) | links | rechts | nach oben (Rastung) | nach unten (Anschlag) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0.15 | 0.000 mm³ | 0.20 | 0.21 | 0.15 | 0.15 | 0.20 | 0.00 |
| 0.25 | 0.000 mm³ | 0.20 | 0.36 | 0.25 | 0.25 | 0.20 | 0.00 |
| 0.35 | 0.000 mm³ | 0.20 | 0.50 | 0.25 | 0.25 | 0.20 | 0.00 |

Werte = Weg in mm bis zur Berührung. Erwartet: vor = 0.2 (eine Schicht), zurück = Spiel·√2 (45°-Dach), seitlich = Spiel, nach oben = 0.2 (Nase an der Haltekante), nach unten = 0 (Platte steht auf dem Anschlag).

## 2. Einschieben

- Platte ohne Nase über den ganzen Weg (0–72 mm, Schritt 0,25): größte Überschneidung 0.0000 mm³ (muss 0 sein).
- Papier (0,25 / 0,45 / 0,6 mm dick; 58.8 / 60.0 / 60.6 mm; in die Ecken verschoben) berührt beim Einschieben den Rahmen: größte Überschneidung 0.0000 mm³ (muss 0 sein).
- Abstand Papieroberseite ↔ Lippe in Endlage: 0.55 mm (0,25 mm Papier), 0.35 mm (0,45 mm). Das Papier liegt bis 0.6 mm Dicke unter dem Muldenrand: Lippen und Stege gleiten über den Rand, an keine Papierkante.
- Fenster bleibt ganz bedeckt, wenn das Cover 58.8 bis 60.6 mm groß ist (Sollmaß 60), auch ganz verschoben.

- Federweg der Nase beim Einschieben (Rahmen-Steg): 0.80 mm nach hinten.

## 3. Rastung

- Nase greift 0.80 mm in den oberen Steg; ist die Platte ganz nach hinten gedrückt (0.35 mm), noch 0.45 mm.
- Nach hinten gedrückt und nach oben gezogen: blockiert = True (muss True sein).
- Haltefläche 90° (senkrecht zur Zugrichtung): Ziehen drückt die Nase nicht weg. Blockiert bei 0,5 mm Zug: True.
- Federbalken 56 × 5.6 × 2.2 mm, beidseitig fest: Kraft für 0.80 mm ≈ 7.8 N, Spannung ≈ 12 MPa (Dehnung ≈ 0.67 %). Annahme E = 1800 MPa (PETG), nicht gemessen.
- Nase 7 mm breit, Fuß 2.1 mm lang: Fall der Karte auf die Unterkante (Platte 13 g, ca. 450 g Verzögerung ≈ 57 N, grob geschätzt) biegt den Nasenfuß mit ≈ 14 MPa – quer zu den Schichten (Haftung PETG grob 20–30 MPa, nicht gemessen).
- Steg über dem Rastfenster 3.3 × 1.0 mm, Fenster 7.5 mm breit: bei 50 N Zug ≈ 26 MPa (beidseitig eingespannt gerechnet, ungünstig; PETG ca. 50 MPa).

## 4. Steckteil, Umriss, Einbau

- y < 42.5: alte Karte minus neue 6.55 mm³, neue minus alte 0.00 mm³.
- y < 43.0: alte Karte minus neue 6.63 mm³, neue minus alte 0.00 mm³.
  (Davon Fase 0.4 mm vorne an den Seitenkanten: 6.55 mm³ – nimmt nur weg, die Karte wird nirgends größer.)
- Karte + Platte ragen über den alten Umriss (70 × 112 × 4, Ecken unten R 5, oben R 1,5) hinaus: -0.0000 mm³.
- Gesteckt im Kartenfach: Überschneidung neue Karte 0.0000 mm³ (alte Karte 0.0000 mm³).
- Gesteckt im Deckelschlitz: 0.0000 mm³.
- Rille, Einführfase, NFC-Tasche: aus model.py übernommen (RAST_ALPHA 30.0°).
- Gewicht (voll gerechnet, PETG 1,27 g/cm³): Karte 18 g, Platte 13 g.

## 5. Druckbarkeit (fertige STL in Druckausrichtung, Schichten 0,2 mm wie ein Slicer)

Frei = Fläche einer Schicht, die nicht auf der Schicht darunter steht (um 0,2 mm = 45° erweitert): Brücke oder Überhang. Schmal = Stellen unter 0,42 mm (eine Linienbreite).

| Datei | Höhe | frei (Summe) | wo | schmal (Summe) |
| --- | --- | --- | --- | --- |
| 14_karte_rahmen_orange.stl | 4.00 | 79 mm² | 0.2: 13 mm²; 0.4: 13 mm²; 0.6: 12 mm²; 0.8: 40 mm²; 2.4: 0 mm² | 0.9 mm² |
| 15_karte_schiebeplatte_orange.stl | 3.80 | 53 mm² | 0.4: 53 mm² | 0.9 mm² |
| coupon_C17_platte_spiel_0-15.stl | 3.80 | 53 mm² | 0.4: 53 mm² | 1.2 mm² |
| coupon_C17_platte_spiel_0-25.stl | 3.80 | 53 mm² | 0.4: 53 mm² | 1.4 mm² |
| coupon_C17_platte_spiel_0-35.stl | 3.80 | 53 mm² | 0.4: 53 mm² | 1.6 mm² |
| coupon_C17_rahmen.stl | 4.00 | 1 mm² | 0.2: 1 mm²; 0.4: 1 mm²; 2.4: 0 mm² | 1.3 mm² |
