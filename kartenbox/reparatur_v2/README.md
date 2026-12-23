# Reparatursatz Verschluss für die gedruckte Kartenbox v2

Stand 23.12.2026, noch nicht gedruckt. Basis, Deckel, Inlay und Scharnier bleiben. Ersetzt wird nur die abgebrochene Rastzunge. **Geschraubt und gesteckt, kein Kleber** (Jan, 23.12.).

![Verschluss](out/r_zu.png)

| Datei (`out/druck/`) | Teil |
|---|---|
| `R0_reparatursatz_komplett_eine_platte.stl` | **alles auf einer Platte**, mit je 1 Ersatz-Lasche und Ersatz-Stift, ca. 26 g |
| `R1_aussenrahmen.stl` | Platte vorn mit Lagern für die Lasche, Schürze vor der Mulde |
| `R2_innenrahmen.stl` | Gegenplatte innen, Klotz greift ins Fenster |
| `R3_rasteinsatz.stl` | sitzt in der Mulde der Basis, waagerechte Haltekante |
| `R4_klemmlasche.stl`, `R5_stift.stl` | Lasche und Stift Ø 4 |
| `R6_gegenblock.stl` | innen hinter der Mulde, nimmt die Schrauben des Einsatzes auf |
| `R0b_nur_einsatz_und_gegenblock.stl` | nur R3 + R6, falls Rahmen und Lasche schon gedruckt sind |

Dazu:

- **Rahmen:** Senkschrauben 3,0 × 12 (Kunststoff/Holz). 2 Stück reichen: erst in den mittleren Löchern, nach dem Bohren nacheinander nach außen
  umsetzen. Mit 4 Stück bleiben alle drin. Keine längeren nehmen, sie kämen vorn heraus.
- **Einsatz:** 2 Senkschrauben 3,0 × 12 (dieselben). Sie greifen innen in den gedruckten Gegenblock. Keine Muttern, kein M3.
- Bohrer 3 mm.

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
2. **Einsatz** von vorn in die Mulde drücken: Zahn nach hinten in die alte Rille, Senkungen nach vorn, bis er hinten anliegt. Rippen an den Enden
   halten ihn beim Bohren fest (zu stramm: mit dem Messer etwas abziehen). Karten herausnehmen, das Inlay bleibt drin. Durch die zwei Löcher des
   Einsatzes mit 3 mm gerade durch die Wand bohren, Späne entfernen. **Gegenblock** innen mit der Lochseite an die Wand halten und die zwei
   Schrauben von vorn hineindrehen, von Hand, bis die Köpfe bündig liegen und nichts mehr wackelt. Steht ein Kopf vor, das Loch in der Wand
   vorn mit einem größeren Bohrer von Hand leicht ansenken: Sonst streift der Außenrahmen. Das Inlay geht später erst nach Lösen des Blocks heraus.
3. **Rahmen:** Außenrahmen von vorn, Innenrahmen von innen. Zuerst nur die **zwei mittleren** Schrauben (durch das Fenster) von innen handfest
   eindrehen. Lasche zwischen die Lager halten, Stift von rechts einschieben.
4. **Einstellen:** Deckel schließen. Rastet der Haken nicht ein: Schrauben lösen, Rahmen bis 0,5 mm nach unten schieben. Klappert der Deckel:
   Rahmen etwas nach oben. Dann am Deckel ziehen, ohne die Lasche zu berühren. Er muss zu bleiben.
5. **Sichern:** Erst wenn alles passt, durch die zwei **äußeren** Löcher des Innenrahmens mit 3 mm durch die Deckelwand bohren. Klebeband am Bohrer
   **5,5 mm** hinter der Spitze als Anschlag, langsam drehen, damit das PETG nicht schmilzt. Späne entfernen, die zwei äußeren Schrauben eindrehen.
   Jetzt kann der Rahmen nicht mehr verrutschen.

Schrauben von Hand eindrehen und aufhören, wenn der Kopf anliegt: Das Gewinde sitzt im Kunststoff.

Öffnen: Griffnase unten nach vorn ziehen, Deckel anheben. Schließen: Deckel vorn andrücken.

## Skripte
`python3 check_reparatur.py`, dann `python3 export_reparatur.py`, `python3 render_reparatur.py`. Ergebnis: `out/PRUEFBERICHT.md`.
