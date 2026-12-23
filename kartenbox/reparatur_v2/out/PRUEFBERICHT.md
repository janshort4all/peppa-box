# Prüfbericht Reparatursatz Verschluss (check_reparatur.py)

## 1. Bestehende Box: Original-Druckdateien v2
OK    01_basis_orange.stl (so gedruckt) ↔ Rechenmodell: Abweichung 1 von 190281 mm³
OK    02_deckel_orange_kopfueber.stl (so gedruckt) ↔ Rechenmodell: Abweichung 3 von 122777 mm³
OK    03_inlay_beige.stl (so gedruckt) ↔ Rechenmodell: Abweichung 73 von 156990 mm³

## 2. Neue Teile
OK    Außenrahmen: wasserdicht, ein Körper, 6.5 g
OK    Innenleiste: wasserdicht, ein Körper, 5.2 g
OK    Gegenblock: wasserdicht, ein Körper, 4.1 g
OK    Rasteinsatz: wasserdicht, ein Körper, 2.0 g
OK    Lasche: wasserdicht, ein Körper, 4.8 g
OK    Stift: wasserdicht, ein Körper, 0.5 g

## 3. Zusammengebaut und geschlossen (Überschneidung mm³)
OK    Deckel ↔ Außenrahmen: 0.00 (gewollt: Pressung, Gewinde oder Anlage)
OK    Deckel ↔ Innenleiste: 0.00 (gewollt: Pressung, Gewinde oder Anlage)
OK    Außenrahmen ↔ Stift: 2.40 (gewollt: Pressung, Gewinde oder Anlage)
OK    Innenleiste ↔ Rahmenschrauben: 27.10 (gewollt: Pressung, Gewinde oder Anlage)
OK    Gegenblock ↔ Einsatzschrauben: 27.27 (gewollt: Pressung, Gewinde oder Anlage)
60 Paarungen geprüft, sonst nirgends eine Überschneidung
OK    Schrauben Rahmen: 7.0 mm Gewinde, Spitze verdeckt, dahinter 1.3 mm Material
OK    Schrauben Einsatz: 7.0 mm Gewinde, Spitze verdeckt, dahinter 1.4 mm Material
OK    Innenleiste: Wand um das Kernloch ≥ 2 mm
OK    Gegenblock: Wand um das Kernloch ≥ 2 mm

## 4. Montage: alles von vorn erreichbar?
OK    Rahmenschrauben: Weg für Bohrer und Schraubendreher bis Ø 6,2 frei bei geschlossenem Deckel und montierter Lasche: 0.000
OK    Einsatzschrauben bei offenem Deckel von vorn frei: 0.000
OK    Bohrer trifft hinter der Deckelwand 20 mm weit weder Basis noch Inlay: 0.000
OK    Bohrer trifft hinter der Muldenwand 20 mm weit kein Inlay: 0.000
OK    Gegenblock bei eingesetztem Inlay von oben einführbar: 0.000
OK    Stift von rechts einschiebbar: 0.000
OK    Einsatz von vorn einschiebbar : 0.000

## 5. Öffnen und Schließen (0–96°, 1°-Schritte)
OK    Rahmen, Innenleiste und Schrauben laufen frei: 0.000
OK    Karten werden nicht berührt: 0.000
OK    Lasche berührt beim Schwenken nur die Fangleiste: 0.000
Haken muss beim Schließen bis 4.3 mm ausweichen
OK    Deckel anheben ohne Lasche: Haken stößt voll an

## 6. Ungünstige Toleranzen
OK    Deckel 0,3 mm nach hinten: Rahmen bleibt frei
OK    0,5 mm nach vorn: Rahmen bleibt frei
OK    0,5 mm nach rechts: Rahmen bleibt frei
OK    0,5 mm nach links: Rahmen bleibt frei
OK    Rahmen sitzt -0.6 mm anders in der Höhe: frei
OK    Rahmen sitzt +0.6 mm anders in der Höhe: frei
Haken greift 4.5 mm unter die Fangleiste (vorher 1,2 mm). Eingriff bei Verzug (nach vorn / nach oben):
- 1 mm / 0 mm: 4.5 mm
- 1.5 mm / 0 mm: 4.5 mm
- 2 mm / 0 mm: 4.0 mm
- 3 mm / 0 mm: 3.0 mm
- 0 mm / 0.3 mm: 4.0 mm
- 0 mm / 0.5 mm: 2.1 mm
- 2 mm / 0.3 mm: 4.0 mm
OK    auch bei 3 mm Verzug nach vorn oder 2 mm nach vorn + 0,5 mm nach oben noch mindestens 2 mm Eingriff
OK    Deckel 0,45 mm nach hinten: Haken berührt die Box nicht
Kopf 3 mm hoch mit flachem Kegel: stünde er bis 0,6 mm vor, ist vor den Einsatzschrauben Platz
OK    Vorstehende Köpfe streifen weder Rahmen noch Lasche: 0.000
Fenster im Deckel: wird bis 35 mm Breite und 23 mm Höhe sicher abgedeckt, nichts greift hinein. Messen ist nicht nötig.

## 7. Kräfte (gerechnet, ANNAHMEN: E = 1800 MPa, Reibung 0,3, 15 MPa Lochleibung)
OK    Öffnen ca. 4.3 N, Dehnung der Feder dabei 1.53 % (PETG gibt erst bei etwa 4 % bleibend nach)
OK    Schließen höchstens ca. 9 N; Andruck geschlossen ca. 2.2 N
OK    Lasche überall ≥ 1,25 mm dick, Haken 2,4 mm hoch
OK    Hakenneigung 6° selbsthemmend: rutscht unter Zug nicht heraus
Last kopfüber mit 30 Karten: ca. 4 N am Verschluss
OK    Einsatz an 2 Schrauben: ca. 171 N; Rahmen an 2 Schrauben durch die Deckelwand: ca. 141–225 N

## 8. Ergebnis
Alle Prüfungen bestanden.

## 9. Schichtprüfung der fertigen STL (0,2 mm, wie im Slicer)
- **R1_aussenrahmen.stl** (57 Schichten): frei 13 mm², größte Schicht 9.8 mm² [(9.1, 9.8), (10.5, 3.6)]; schmal 0 mm²
- **R2_innenleiste.stl** (45 Schichten): frei 7 mm², größte Schicht 6.9 mm² [(7.9, 6.9)]; schmal 0 mm²
- **R3_fangplatte.stl** (154 Schichten): frei 1 mm², größte Schicht 0.6 mm² [(5.5, 0.6), (29.1, 0.6)]; schmal 0 mm²
- **R4a_klemmlasche.stl** (90 Schichten): frei 0 mm², größte Schicht 0.0 mm² []; schmal 0 mm²
- **R4b_klemmlasche_mehr_hoehenluft_KERBE.stl** (90 Schichten): frei 3 mm², größte Schicht 2.9 mm² [(10.5, 2.9)]; schmal 0 mm²
- **R5_stift.stl** (25 Schichten): frei 2 mm², größte Schicht 1.8 mm² [(0.3, 1.8)]; schmal 0 mm²
- **R6_gegenblock.stl** (46 Schichten): frei 7 mm², größte Schicht 6.9 mm² [(7.9, 6.9)]; schmal 0 mm²
