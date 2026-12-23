# Reparatursatz Verschluss für die gedruckte Kartenbox v2

Stand 23.12.2026, noch nicht gedruckt. Basis, Deckel, Inlay und Scharnier bleiben. Ersetzt wird nur die abgebrochene Rastzunge.

![Verschluss](out/r_zu.png)

| Datei (`out/druck/`) | Teil |
|---|---|
| `R0_reparatursatz_komplett_eine_platte.stl` | **alles auf einer Platte**, mit je 1 Ersatz-Lasche und Ersatz-Stift, ca. 22 g |
| `R1_aussenrahmen.stl` | Platte vorn mit Lagern für die Lasche, Schürze vor der Mulde |
| `R2_innenrahmen.stl` | Gegenplatte innen, Klotz greift ins Fenster |
| `R3_rasteinsatz.stl` | sitzt in der Mulde der Basis, waagerechte Haltekante |
| `R4_klemmlasche.stl`, `R5_stift.stl` | Lasche und Stift Ø 4 |

Dazu 2 vorhandene Senkschrauben 3,0 × 12 und etwas Sekundenkleber.

## Vor dem Druck messen
- Fensterbreite: mindestens **31,2 mm** (Modell 32)
- Fensterhöhe, Deckelunterkante bis Bruchkante: **15,5 bis 22 mm** an jeder Stelle (Modell 18)

Kleine Reste an der Bruchkante schneidet man weg. Passt es nicht: `BOSS_X`, `Z_B1`, `Z_P1` in `reparatur.py` ändern.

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

## Einbau
1. Reste der alten Zunge an der Bruchkante bündig wegschneiden.
2. **Einsatz trocken probieren:** von vorn in die Mulde, Zahn nach hinten in die alte Rille, Lippe nach unten. Noch nicht kleben.
3. **Rahmen:** Außenrahmen von vorn, Innenrahmen von innen, Schrauben **von innen** handfest eindrehen. Unterkante des Außenrahmens
   waagerecht ausrichten, sie liegt knapp über der Fuge. Stift und Lasche: Lasche zwischen die Lager, Stift von rechts einschieben.
4. Deckel schließen: Haken rastet unter dem Einsatz ein, die Schürze klemmt nicht. Falls nötig, Rahmen etwas verschieben.
5. Passt alles: Einsatz hinten mit Sekundenkleber einkleben (nichts in die Fingermulde), Außenrahmen lösen, wenige Tropfen auf seine Rückseite
   neben dem Fenster, wieder verschrauben. Deckel offen lassen, bis der Kleber fest ist.

Öffnen: Griffnase unten nach vorn ziehen, Deckel anheben. Schließen: Deckel vorn andrücken.

## Skripte
`python3 check_reparatur.py`, dann `python3 export_reparatur.py`, `python3 render_reparatur.py`. Ergebnis: `out/PRUEFBERICHT.md`.
