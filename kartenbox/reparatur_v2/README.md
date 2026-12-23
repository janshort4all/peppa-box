# Reparatursatz Verschluss für die gedruckte Kartenbox v2 (Fassung v5)

Stand 23.12.2026, noch nicht gedruckt. Basis, Deckel, Inlay und Scharnier bleiben. Nur vorhandene Schrauben, kein Kleber, keine Muttern.
**Ältere Dateien (v1 bis v4) nicht mehr verwenden, auch keine einzelnen Teile daraus.**

![Verschluss](out/r_zu.png)

| Datei (`out/druck/`) | Teil |
|---|---|
| `R0_reparatursatz_komplett_eine_platte.stl` | **alles auf einer Platte**, mit je 1 Ersatz-Lasche und Ersatz-Stift, ca. 27 g |
| `R1_aussenrahmen.stl` | Platte vorn auf dem Deckel mit Lagern für die Lasche |
| `R2_innenleiste.stl` | lange Leiste (52 mm), innen am Deckel |
| `R3_rasteinsatz.stl` | sitzt in der Mulde der Basis, waagerechte Haltekante |
| `R4_klemmlasche.stl`, `R5_stift.stl` | Lasche und Stift Ø 4 |
| `R6_gegenblock.stl` | kurzer Block (36 mm), innen an der Basis |

Dazu: **4 Senkschrauben 3,0 × 12**, Bohrer **3,5 mm**, Klebeband, ein Streifen Druckerpapier. Keine längeren Schrauben.

## Druckeinstellungen (ElegooSlicer)
Drucker „Elegoo Centauri Carbon 2 0.4 nozzle“, Prozess „0.20mm Standard @Elegoo CC2 0.4 nozzle“, „Texturierte PEI-Platte“, PETG,
Systemprofil der Rolle. In Klammern der Profilwert; alles andere bleibt. Teile **nicht drehen**.

| Reiter → Gruppe | Einstellung | Wert |
|---|---|---|
| Qualität → Schichthöhe | Schichthöhe / erste Schicht | 0,2 / 0,2 (bleibt) |
| Qualität → Präzision | Elefantenfußkompensation | 0,15 (0,1) |
| Qualität → Wandgenerator | Wandgenerator | **Arachne** (Klassisch): Feder 1,5 mm ohne Lücke in der Mitte |
| Struktur → Wände | Wandschleifen | **5** (2) |
| Struktur → Füllung | Fülldichte / Muster | **100 %** / Geradlinig (15 %) |
| Geschwindigkeit → erste Schicht | Erste Schicht | 30 mm/s (50) |
| Stützen | Stützen aktivieren | aus (bleibt) |
| Sonstiges → Umrandung | Randtyp / Breite / Lücke | **Nur Außenrand / 3 mm / 0,1 mm** |
| Sonstiges → Fuzzy Skin | Fuzzy Skin | Keine (bleibt) |
| Filament → Druckbett | Erste / andere Schichten | 80 / 75 °C (70 / 70) |

Rolle vorher trocknen (60 °C, 8 h). Rand danach sauber entfernen, vor allem an der Unterkante des Einsatzes und am Stift.

## Einbau (alles von vorn)
Vorher: Karten herausnehmen, das Inlay bleibt drin. Reste der alten Zunge bündig abschneiden.

**A – Unterteil (Deckel offen)**
1. Einsatz in die Mulde drücken: Zahn nach hinten, Senkungen nach vorn. Geht er zu stramm, die kleinen Rippen an den Enden etwas abziehen.
2. Durch seine zwei Löcher mit 3,5 mm durch die Wand bohren.
3. Kurzen Block innen mit der Lochseite an die Wand halten, zwei Schrauben von vorn eindrehen.

**B – Deckel (Deckel zu)**
1. Lasche zwischen die Lager des Außenrahmens halten, Stift von rechts einschieben, bis der Kopf anliegt.
2. Papierstreifen **einmal falten** (0,2 mm) und links und rechts vom Verschluss vorn zwischen Deckel und Box legen. Deckel schließen. Das Papier gibt
   dem Haken später genau das nötige Spiel.
3. Rahmen auf das Loch setzen, Haken unter dem Einsatz einrasten lassen, Rahmen nach oben schieben, bis der Haken anliegt. Mit Klebeband festhalten.
4. Durch die zwei Löcher des Rahmens mit 3,5 mm durch den Deckel bohren. Der Rahmen stellt sich so selbst ein, nichts ist zu messen.
5. Lasche lösen, Deckel öffnen, Papier heraus, Späne entfernen. Lange Leiste innen mit der Lochseite an die Deckelwand halten, zwei Schrauben von
   vorn eindrehen, Klebeband ab.

Langsam bohren, damit das PETG nicht schmilzt. Schrauben von Hand drehen und aufhören, wenn der Kopf anliegt.
Öffnen: Griffnase unten nach vorn ziehen, Deckel anheben. Schließen: Deckel vorn andrücken, bis es klickt.
Klappert der Deckel oder rastet er nicht: Die Löcher haben ca. 0,5 mm Luft. Rahmenschrauben lösen, Rahmen etwas verschieben, wieder anziehen.
Das Inlay lässt sich erst herausnehmen, wenn der kurze Block abgeschraubt ist.

## Skripte
`python3 check_reparatur.py`, dann `python3 export_reparatur.py`, `python3 render_reparatur.py`. Ergebnis: `out/PRUEFBERICHT.md`.
