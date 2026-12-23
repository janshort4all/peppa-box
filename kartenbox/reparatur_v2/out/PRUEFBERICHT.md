# Prüfbericht Reparatursatz Verschluss (check_reparatur.py)

## 1. Bestehende Box: Original-Druckdateien v2
OK    01_basis_orange.stl (so gedruckt) ↔ Rechenmodell: Abweichung 1 von 190281 mm³
OK    02_deckel_orange_kopfueber.stl (so gedruckt) ↔ Rechenmodell: Abweichung 3 von 122777 mm³
OK    03_inlay_beige.stl (so gedruckt) ↔ Rechenmodell: Abweichung 73 von 156990 mm³

## 2. Neue Teile
OK    Außenrahmen: wasserdicht, ein Körper, 6.5 g
OK    Innenleiste: wasserdicht, ein Körper, 5.2 g
OK    Gegenblock: wasserdicht, ein Körper, 4.1 g
OK    Rasteinsatz: wasserdicht, ein Körper, 0.9 g
OK    Lasche: wasserdicht, ein Körper, 4.7 g
OK    Stift: wasserdicht, ein Körper, 0.5 g

## 3. Zusammengebaut und geschlossen (Überschneidung mm³)
OK    Basis ↔ Einsatz: 0.95 (gewollt: Pressung, Gewinde oder Anlage)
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
OK    Einsatz von vorn einschiebbar (nur Klemmrippen liegen an): 0.000

## 5. Öffnen und Schließen (0–96°, 1°-Schritte)
OK    Rahmen, Innenleiste und Schrauben laufen frei: 0.000
OK    Karten werden nicht berührt: 0.000
OK    Lasche berührt nur mit dem Haken: 0.000
OK    Haken weicht beim Schließen 1.13 mm aus
OK    Deckel anheben ohne Lasche: Haken stößt voll an den Einsatz (Eingriff 1.2 mm tief, 16 mm breit)

## 6. Ungünstige Toleranzen
OK    Deckel 0,3 mm nach hinten: Rahmen bleibt frei
OK    0,5 mm nach vorn: Rahmen bleibt frei
OK    0,5 mm nach rechts: Rahmen bleibt frei
OK    0,5 mm nach links: Rahmen bleibt frei
OK    Rahmen sitzt beim Bohren -0.6 mm höher als im Modell: alles frei
OK    Rahmen sitzt beim Bohren +0.6 mm höher als im Modell: alles frei
OK    Rahmen sitzt beim Bohren +1.0 mm höher als im Modell: alles frei
Kopf 3 mm hoch mit flachem Kegel: stünde er bis 0,6 mm vor, ist vor den Einsatzschrauben Platz
OK    Vorstehende Köpfe streifen weder Rahmen noch Lasche: 0.027
Fenster im Deckel: wird bis 35 mm Breite und 23 mm Höhe sicher abgedeckt, nichts greift hinein. Messen ist nicht nötig.

## 7. Kräfte (gerechnet, ANNAHMEN: E = 1800 MPa, Reibung 0,3, 15 MPa Lochleibung)
OK    Öffnen ca. 3.8 N, Dehnung der Feder 0.96 %
OK    Schließen ca. 6 N
OK    Lasche überall ≥ 1,4 mm dick
Last kopfüber mit 30 Karten: ca. 4 N am Verschluss
OK    Einsatz an 2 Schrauben: ca. 171 N; Rahmen an 2 Schrauben durch die Deckelwand: ca. 141–225 N

## 8. Ergebnis
Alle Prüfungen bestanden.

## 9. Schichtprüfung der fertigen STL (0,2 mm, wie im Slicer)
- **R1_aussenrahmen.stl** (57 Schichten): frei 13 mm², größte Schicht 9.8 mm² [(9.1, 9.8), (10.5, 3.6)]; schmal 0 mm²
- **R2_innenleiste.stl** (45 Schichten): frei 7 mm², größte Schicht 6.9 mm² [(7.9, 6.9)]; schmal 0 mm²
- **R3_rasteinsatz.stl** (55 Schichten): frei 1 mm², größte Schicht 1.2 mm² [(8.7, 1.2)]; schmal 0 mm²
- **R4_klemmlasche.stl** (90 Schichten): frei 2 mm², größte Schicht 2.4 mm² [(1.1, 2.4)]; schmal 0 mm²
- **R5_stift.stl** (25 Schichten): frei 2 mm², größte Schicht 1.8 mm² [(0.3, 1.8)]; schmal 0 mm²
- **R6_gegenblock.stl** (46 Schichten): frei 7 mm², größte Schicht 6.9 mm² [(7.9, 6.9)]; schmal 0 mm²
