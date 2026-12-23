# Reparatursatz Verschluss für die gedruckte Kartenbox v2 (Fassung v6)

Stand 23.12.2026 abends. v5 ist gedruckt und montiert, der Haken griff aber nicht (Fotos Jan). **v6 tauscht nur Fangplatte und Lasche.**
Rahmen, Innenleiste, Gegenblock, Stift, Schrauben und alle Bohrungen aus v5 bleiben.

## Umbau von v5 auf v6
Druckdatei: `out/druck/R0c_TAUSCH_fangplatte_und_2_laschen.stl` (ca. 12 g).
1. Stift herausdrücken: von links mit einer Schraube oder einem Nagel (Ø unter 4 mm) gegen das Stiftende. Alte Lasche herausnehmen.
2. Alte Platte unten abschrauben (2 Schrauben), Gegenblock innen dabei festhalten. Neue Fangplatte einsetzen, Leiste nach unten, dieselben
   Schrauben in dieselben Löcher. Kein Bohren.
3. Neue Lasche **ohne Kerbe** einsetzen, Stift von rechts einschieben. Deckel zudrücken, bis es klickt.
4. Rastet sie nicht ein, die Lasche **mit Kerbe** an der Griffnase nehmen. Ihr Haken sitzt 0,6 mm tiefer.

![Verschluss](out/r_zu.png)

| Datei (`out/druck/`) | Teil |
|---|---|
| `R0_reparatursatz_komplett_eine_platte.stl` | **alles auf einer Platte**, mit je 1 Ersatz-Lasche und Ersatz-Stift, ca. 29 g |
| `R1_aussenrahmen.stl` | Platte vorn auf dem Deckel mit Lagern für die Lasche |
| `R2_innenleiste.stl` | lange Leiste (52 mm), innen am Deckel |
| `R0c_TAUSCH_fangplatte_und_2_laschen.stl` | nur die Tauschteile für v5 |
| `R3_fangplatte.stl` | sitzt in der Mulde der Basis, Fangleiste steht 5 mm vor |
| `R4a_…`, `R4b_…KERBE.stl`, `R5_stift.stl` | Lasche normal, Lasche mit 0,6 mm mehr Höhenluft, Stift Ø 4 |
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
| Sonstiges → Umrandung | Randtyp / Breite / Lücke | **Nur Außenrand / 5 mm / 0,1 mm** (Fangplatte steht hochkant) |
| Sonstiges → Fuzzy Skin | Fuzzy Skin | Keine (bleibt) |
| Filament → Druckbett | Erste / andere Schichten | 80 / 75 °C (70 / 70) |

Rolle vorher trocknen (60 °C, 8 h). Rand danach sauber entfernen, vor allem an der Unterkante des Einsatzes und am Stift.

## Neueinbau des kompletten Satzes (alles von vorn)
Vorher: Karten herausnehmen, das Inlay bleibt drin. Reste der alten Zunge bündig abschneiden.

**A – Unterteil (Deckel offen)**
1. Fangplatte in die Mulde drücken: Zahn nach hinten, Senkungen nach vorn. 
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
