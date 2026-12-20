# Prüfbericht Karte mit Schiebeplatte (karte_schiebe_check.py)

Fenster 55.0 × 55.0 mm, Mulde 61.0 × 61.0 × 0.6 mm, Cover 60 × 60 mm.

## 1. Endlage und Spiel

| Spiel | Überschneidung | vor (Lippe) | zurück (Dach) | links | rechts | nach oben (Rastung) | nach unten (Anschlag) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0.30 | 0.000 mm³ | 0.20 | 0.36 | 0.30 | 0.30 | 0.20 | 0.00 |

Werte = Weg in mm bis zur Berührung. Erwartet: vor = 0.2 (eine Schicht), zurück = 0.25·√2 (45°-Dach), seitlich = Spiel, nach oben = 0.2 (Nase an der Haltekante), nach unten = 0 (Platte steht auf dem Anschlag).

## 2. Einschieben

- Platte ohne Nase über den ganzen Weg (0–72 mm, Schritt 0,25): größte Überschneidung 0.0000 mm³ (muss 0 sein).
- Papier (0,25 / 0,45 / 0,6 mm dick; 59.0 / 60.0 / 61.0 mm; in die Ecken verschoben) berührt beim Einschieben den Rahmen: größte Überschneidung 0.0000 mm³ (muss 0 sein).
- Abstand Papieroberseite ↔ Lippe in Endlage: 0.55 mm (0,25 mm Papier), 0.35 mm (0,45 mm). Das Papier liegt bis 0.6 mm Dicke unter dem Muldenrand: Lippen und Stege gleiten über den Rand, an keine Papierkante.
- Halt des Covers (Fenster 55 × 55, Mulde 61.0 × 61.0): Überdeckung der Lippe über dem Papierrand, mittig und im ungünstigsten Fall (Cover ganz an eine Seite gerutscht). Damit der Rand unter der Lippe herauskommt, müsste sich das Cover im Fenster nach vorn wölben (Kreisbogen gerechnet):

| Cover | Überdeckung mittig | ungünstigste Seite | nötige Wölbung zum Herausrutschen |
| --- | --- | --- | --- |
| 59.0 mm | 2.00 mm | 1.00 mm | 4.7 mm |
| 59.5 mm | 2.25 mm | 1.50 mm | 5.7 mm |
| 60.0 mm | 2.50 mm | 2.00 mm | 6.6 mm |
| 60.5 mm | 2.75 mm | 2.50 mm | 7.4 mm |
| 61.0 mm | 3.00 mm | 3.00 mm | 8.1 mm |

- Das Cover liegt 1.6 mm hinter der Vorderseite (0,25-mm-Papier): Finger und andere Karten reiben nicht darüber.

- Federweg der Nase beim Einschieben (Rahmen-Steg): 1.00 mm nach hinten.

## 3. Rastung

- Nase greift 1.00 mm in den oberen Steg; ist die Platte ganz nach hinten gedrückt (0.35 mm), noch 0.65 mm.
- Nach hinten gedrückt und nach oben gezogen: blockiert = True (muss True sein).
- Haltefläche 90° (senkrecht zur Zugrichtung): Ziehen drückt die Nase nicht weg. Blockiert bei 0,5 mm Zug: True.
- Federbalken 56 × 5.6 × 2.2 mm, beidseitig fest: Kraft für 1.00 mm ≈ 9.8 N, Spannung ≈ 15 MPa (Dehnung ≈ 0.84 %). Annahme E = 1800 MPa (PETG), nicht gemessen.
- Nase 7 mm breit, Fuß 2.1 mm lang: Fall der Karte auf die Unterkante (Platte 13 g, ca. 450 g Verzögerung ≈ 57 N, grob geschätzt) biegt den Nasenfuß mit ≈ 15 MPa – quer zu den Schichten (Haftung PETG grob 20–30 MPa, nicht gemessen).
- Steg über dem Rastfenster 3.3 × 1.0 mm, Fenster 7.8 mm breit: bei 50 N Zug ≈ 27 MPa (beidseitig eingespannt gerechnet, ungünstig; PETG ca. 50 MPa).

## 4. Steckteil, Umriss, Einbau

- y < 42.5: alte Karte minus neue 1494.00 mm³, neue minus alte 3.77 mm³.
- y < 43.0: alte Karte minus neue 1513.46 mm³, neue minus alte 3.77 mm³.
  (Unterschied = Fase 0.4 mm vorne an den Seitenkanten (6.55 mm³) , Rille 0,1 tiefer, neuer NFC-Schacht hinten und das um 0,8 mm höhere Aufkleberbett (unten wieder voll). Außen wird die Karte nirgends größer, siehe nächste Zeile.)
- Karte + Platte ragen über den alten Umriss (70 × 112 × 4, Ecken unten R 5, oben R 1,5) hinaus: -0.0000 mm³.
- Gesteckt im Kartenfach: Überschneidung neue Karte 0.0000 mm³ (alte Karte 0.0000 mm³).
- Gesteckt im Deckelschlitz: 0.0000 mm³.
- Rille und Einführfase aus model.py übernommen (RAST_ALPHA 30.0°); NFC: Schacht mit Schiebedeckel (Abschnitt 6).
- Gewicht (voll gerechnet, PETG 1,27 g/cm³): Karte 16 g, Platte 13 g.

## 6. NFC-Deckel (Schiebedeckel im Steckteil)

- Endlage: Deckel ∩ Karte 0.0000 mm³, Deckel ∩ Schiebeplatte 0.0000 mm³, Aufkleber ∩ Karte 0.0000, Aufkleber ∩ Deckel 0.0000 mm³ (alle 0).
- Einschieben durch den Plattenkanal (0–42 mm, ohne Rastnoppe gerechnet): größte Überschneidung 0.0000 mm³ (muss 0 sein).
- Rastung: Über die Noppe muss sich der Deckel 0.60 mm heben; 0.36 mm gibt das Spiel her, 0.25 mm biegt er sich (1-mm-Deckel, 28 mm breit, an den Kanten geführt → leichter Klick). Ohne Hub blockiert er nach 0.30 mm.
- Nach außen gedrückt steht der Deckel bei z 0.04 mm (0 = Rückseite, negativ hieße vorstehend); normal liegt er 0.4 mm tiefer. Nach hinten herausfallen kann er nicht (45°-Kanten greifen je 0.65 mm unter die Schachtflanken).
- Mit eingesteckter Schiebeplatte: Deckel kann 0.10 mm nach oben, dann steht er an der Plattenunterkante – das ist weniger, als er zum Verlassen der Rastmulde bräuchte; heraus kommt er nur, wenn die Platte draußen ist.
- Aufkleber liegt 1.6–2.0 mm hinter der Rückseite (bisher 0,4–0,8): 1,0 mm weiter vom Leser. Leser schaffte 3 cm durch Plexiglas (Steckbrief) → unkritisch, Lesetest an der ersten Karte.

## 5. Druckbarkeit (fertige STL in Druckausrichtung, Schichten 0,2 mm wie ein Slicer)

Frei = Fläche einer Schicht, die nicht auf der Schicht darunter steht (um 0,2 mm = 45° erweitert): Brücke oder Überhang. Schmal = Stellen unter 0,42 mm (eine Linienbreite).

| Datei | Höhe | frei (Summe) | wo | schmal (Summe) |
| --- | --- | --- | --- | --- |
| 14_karte_rahmen_orange.stl | 4.00 | 71 mm² | 0.2: 13 mm²; 0.4: 13 mm²; 0.6: 12 mm²; 0.8: 3 mm²; 1.0: 30 mm²; 2.4: 0 mm² | 1.0 mm² |
| 15_karte_schiebeplatte_orange.stl | 4.00 | 53 mm² | 0.4: 53 mm² | 0.9 mm² |
| 16_karte_nfc_deckel_orange.stl | 1.00 | 21 mm² | 0.4: 21 mm² | 0.1 mm² |
