# Halterung fürs Auto (Stand 21.12.2026)

Die Box hängt im Fond hinten an der Lehne des Vordersitzes, das Gitter zeigt zum Kind. Eine Schale aus PETG in einem Teil,
einfarbig beige, ohne Schrauben. **An der Box wird nichts befestigt.** Hinten an der Schale sind zwei Spannschnallen eingebaut, 9 cm auseinander.
In jeder steckt ein Ende des Gurtbands. Oben läuft das Band einmal vor den Kopfstützenstangen entlang. Eingestellt wird an der Schale, eine gekaufte Schnalle ist nicht nötig. Gilt für beide Autos (Peugeot 508 SW II, Mercedes GLC 400 elektrisch); nur die Länge der Schlaufe ist je Auto anders.

Bilder: `halterung_ansicht.png`, `halterung_schnalle_schnitt.png` (Weg des Bandes in der Schnalle) · Prüfbericht mit allen Rechnungen: `PRUEFBERICHT_HALTERUNG.md` · Modell: `v4/halterung.py`

## Dateien

| Datei | Zweck |
| --- | --- |
| `17_halterung_auto_PETG.stl` | Druckteil. Lage = Einbaulage, **Boden auf der Platte, nicht drehen** |
| `17f_modifier_halterung_FUZZY_aussenhaut.stl` | Modifier „Fuzzy Skin: Kontur“, nur die Sichtflächen außen (wie beim Korpus). Gleiche Koordinaten wie das Druckteil |

## So hält die Box (nur über die Form)

- **Unten:** Boden 5 mm. **Hinten und an den hinteren Ecken:** Rückwand und Eckumgriffe in voller Höhe.
- **Seitlich:** Ränder 8 mm hoch, dazu die Eckumgriffe. Drehknopf und Klinke bleiben frei.
- **Oben hinten:** Eine Lippe greift 2,5 mm über die hintere Oberkante der Box. Deckel, Ein-Taste und Kartenschlitz bleiben frei.
- **Vorne:** Eine Federzunge mit Nase steht 6 mm hoch vor der Box, also unter dem Gitter. Drückt die Box nach vorn, liegt die Nase an einem
  festen Querriegel an. Die Zunge federt nur und trägt keine Kraft.
- Kippen nach vorn geht nicht, weil dafür die hintere Oberkante steigen müsste und die Lippe das verhindert. Abheben vorn geht nicht,
  weil dafür die vordere Unterkante nach vorn wandern müsste und die Nase im Weg ist. Kleine Rippen innen nehmen das Klappern.

## Einkauf

| Teil | Anzahl | Link |
| --- | --- | --- |
| Stabilit Gurtband Meterware 25 mm, Polypropylen, blau, 80 kg (vorhanden) | Länge je Auto, siehe unten | [BAUHAUS 10197267](https://www.bauhaus.info/gurtbaender/stabilit-gurtband-meterware/p/10197267) |

Sonst nichts: Die Schnallen sind in die Schale eingebaut. Ein Klemmschloss ist nicht mehr nötig.

## Vor dem Druck an der Box messen

Die Lippe hat laut Modell 0,6 mm Luft über der Box (Box-Höhe 140,0). **Mit dem Messschieber die Höhe der Box hinten links und
hinten rechts messen**, von der Standfläche bis zur Oberkante des Korpus. Liegen beide Werte zwischen 139,6 und 140,4, passt die Datei.
Sonst den Wert melden, dann wird `SP_OBEN` angepasst.

## Druckeinstellungen (PETG, Centauri Carbon 2)

Ausgangspunkt: Drucker „Elegoo Centauri Carbon 2 0.4 nozzle“, Filament „Elegoo PETG @ECC2“, Prozess „0.20mm Standard @Elegoo CC2 0.4 nozzle“,
Druckbetttyp „Texturierte PEI-Platte“. Im Prozess-Bereich die erweiterten Einstellungen einschalten. In Klammern steht der Profilwert vorher, soweit bekannt.
Alle Abweichungen vom Profil stehen in dieser Tabelle, Bezüge auf andere Teile gibt es nicht.

**Laden:** `17_halterung_auto_PETG.stl` öffnen, nicht drehen. Rechtsklick → Teil hinzufügen → Modifizierer laden → `17f_…` (setzt sich deckungsgleich).

| Reiter → Gruppe | Einstellung | Wert |
| --- | --- | --- |
| Qualität → Schichthöhe | Schichthöhe / Höhe der ersten Schicht | 0,2 / 0,2 (bleibt) |
| Qualität → Naht | Nahtposition | **Hinten** (Ausgerichtet). Die Rückseite liegt an der Lehne und ist nicht zu sehen |
| | Schrägnaht (Beta) | Keine |
| | Wischbewegung nach innen | an (aus) |
| Qualität → Präzision | Elefantenfußkompensation | 0,15 (0,1) |
| Qualität → Wandgenerator | Wandgenerator | Klassisch (bleibt) |
| Qualität → Brücken | Dicke externe Brücken | an (aus). Die Fenster hinten haben oben 10 mm Brücke |
| Struktur → Wände | Wandschleifen | **8** (2). Wände 3,5 mm werden dadurch massiv, so wie gerechnet |
| Struktur → Obere/Untere Schichten | Obere / untere Schichten | **8 / 8**. Der Boden (5 mm) ist dann außen auf 1,6 mm massiv |
| Struktur → Füllung | Fülldichte / Füllmuster | **50 % / Gyroid** (15 % / Geradlinig). Füllt Band, Leiste und Bodenmitte |
| Stützen | Stützen aktivieren | **aus**. Nichts ist flacher als 45°, außer der Lippe (3,3 mm frei überhängend), den Fensterbrücken und den unteren Enden der Rippen (1,5 mm) |
| Geschwindigkeit → erste Schicht | Erste Schicht | 30 mm/s (50) |
| Geschwindigkeit → restliche Schichten | Außenwand / Innere Wand | 60 (160) / 120 (200) mm/s |
| Geschwindigkeit → Beschleunigung | Außenwand | 2000 (5000) mm/s² |
| Geschwindigkeit → Überhang-Geschwindigkeit | Verlangsamen bei Überhängen | **aus** (an). Sonst springt die Fuzzy-Außenwand im Tempo |
| Sonstiges → Umrandung | Randtyp / Randbreite / Lücke | **Nur Außenrand / 6 mm / 0**. Großer flacher Boden, gegen Abheben der Ecken |
| Sonstiges → Fuzzy Skin | Fuzzy Skin | Nur lackiert |
| | Generierungsmodus / Rauschtyp | Verschiebung / Klassisch |
| | Punktabstand / Stärke | 0,30 / 0,20 |
| | Fuzzy Skin auf die erste Schicht anwenden | aus |
| Modifizierer `17f` → Sonstiges | Fuzzy Skin | **Kontur**. Nur außen; Innenflächen, Lippe, Fensterkanten, Zunge und Gurtkanal bleiben glatt |
| Filament → Kühlung | Lüftergeschwindigkeit (beide Zeilen) | 20 % / 20 % (10 / 40) |
| | Kühlung für Überhänge und Brücken erzwingen | an (bleibt) |
| | Überhänge und externe Brücken Lüftergeschwindigkeit | 50 % (90) |
| | Überhänge Kühlung Aktivierungsschwelle | 95 % (10 %). Die Lippe ist ein voller Überhang und bekommt die 50 % trotzdem |
| Filament → Kühlung, Zeile „Minimale Lüftergeschwindigkeit“ | Schichtdauer | 100 s (30) |
| Filament → Kühlung, Zeile „Schwellenwert für die maximale Lüftergeschwindigkeit“ | Schichtdauer | 70 s (12). Gleichmäßige Schichtdauer, keine Querlinien außen |
| | Verlangsamen Sie den Druck für eine bessere Schichtkühlung | an (bleibt) |
| | Äußere Wände nicht verlangsamen | an (aus) |
| Filament → Druckbett (Texturierte PEI) | Erste Schicht / Andere Schichten | 80 / 75 °C (70 / 70) |
| Drucker → Extruder | Z-Hub-Höhe | 0,4 (bleibt) |

Vor dem Start die Vorschau prüfen. Die beiden 1,5 mm breiten Schlitze neben der Zunge und der 0,5-mm-Spalt zwischen Nase und Querriegel
müssen in **jeder** Schicht offen sein. Ein durchgehender Strich dort heißt: Der Slicer hat den Spalt geschlossen, dann nicht drucken und melden.
Platte vorher mit Spülmittel reinigen, Haube während des Drucks zu, nach dem Druck auf der Platte abkühlen lassen.

**Nach dem Druck:** Rand entfernen. Die Nase mit dem Daumen etwa 7 mm nach unten drücken, sie muss frei federn und von selbst zurückgehen.
An den Schlitzen darf kein Faden hängen bleiben.

## Gurtband und Länge

- **Prinzip:** Jedes Ende des Bandes steckt in einer eingebauten Spannschnalle hinten oben an der Schale. Das Band liegt dort
  immer **mit der Fläche** an den Stegen an. Oben läuft es einmal **vor den Kopfstützenstangen** entlang, auf der Seite zum Vordersitz,
  und liegt dabei auf der Oberkante der Lehne auf. Die Stangen halten es nach hinten.
  Bild: `halterung_schnalle_schnitt.png`.
- **Einfädeln (je Seite, Schale noch nicht im Auto):**
  1. Bandende von der Lehnenseite her in den **oberen Schlitz** schieben, unter dem oberen Steg.
  2. Weiter schieben, bis es **unten hinter dem Mittelsteg** herauskommt. Dort ist die Schnalle nach unten offen.
  3. Ende greifen, außen am Mittelsteg **nach oben** führen und **unter den tragenden Strang** legen, also zwischen Strang und Schale.
- **Aufhängen und Spannen:** Band vor den Stangen entlanglegen, die Schale hängen lassen und an **beiden losen Enden nach oben ziehen**,
  bis die **Oberkante der Box unter der Kinnhöhe des Kindes** liegt und die Box gerade hängt. Das lose Ende kann oben mit hinter die
  Lehne laufen oder abgeschnitten werden. Dann etwa 10 cm stehen lassen.
- **Lösen:** Schale anheben, damit das Band entlastet ist, und den Strang am oberen Schlitz zurückschieben. Unter Last lässt sich die
  Schnalle nicht lösen. Anders als bei einer gekauften Spannschnalle gibt es keine Lasche zum Kippen.
- **Funktionsprüfung, einmal nach dem Einfädeln:** die Schale am Band aufhängen, zum Beispiel an einer Türklinke, und mit **beiden Händen
  kräftig nach unten ziehen**, etwa 20 kg. Das ist mehr, als ein Strang beim Aufprall tragen muss (18 kg). Die Klemmung wächst mit dem Zug:
  Rutscht dabei nichts durch, hält die Schnalle auch beim Aufprall.
- **Länge je Auto:** 2 × Abstand Oberkante Lehne bis Oberkante Schale + Weg vor den Stangen + 2 × 15 cm für die losen Enden.
  Am einfachsten im Auto mit einer Schnur abmessen.
- **Enden versiegeln:** Die Schnittenden kurz mit dem Feuerzeug anschmelzen, dann franst das PP-Band nicht aus. Eine etwas steife,
  angeschmolzene Spitze lässt sich auch leichter durch den Schlitz schieben.

## Einsetzen und Herausnehmen (Schale hängt im Auto)

- **Einsetzen:** Box auf Bodenhöhe von vorn einschieben. Sie drückt die Nase über die Rampe nach unten. Weiter schieben, bis sie hinten
  anliegt und unter der Lippe sitzt. Die Nase schnappt vor der Box hoch.
- **Herausnehmen:** Nase vorn mit dem Daumen ganz nach unten drücken und die Box nach vorn herausziehen.
- Auf dem Tisch geht das nur, wenn die Schale vorne über die Tischkante ragt, weil die Zunge nach unten federt.
- **Laden im Auto:** Das Fenster hinten gibt USB-C frei. Wegen der Lehne nur mit **gewinkeltem** USB-C-Stecker.

## Festigkeit (Kurzfassung, Einzelheiten im Prüfbericht)

Gerechnet mit 1,5 kg Box (noch nicht gewogen), bei 60 °C (geparktes Auto im Sommer, PETG hat dann etwa die halbe Festigkeit) und Kerbfaktor 2.
Banddicke 1,5 mm (Annahme). Lastfälle: Stand, Schlagloch 3 g, Aufprall von hinten 10 g. Kleinste Sicherheit: 1,6 am Querriegel, 2,0 an der Zunge,
2,9 am oberen und 3,0 am mittleren Steg der Schnallen, alle nur beim Aufprall. Gurt: zwei Stränge, je Strang beim Aufprall 177 N, also 4,4-fach.
Mit halber Belastbarkeit dort, wo das Band oben vor den Stangen umschlägt, sind es 2,2. Die Schnalle hält nur über Reibung. Gerechnet mit
Reibungszahl 0,25 hat sie Faktor 2,3, ab etwa 0,17 hält sie nicht mehr. Deshalb die Funktionsprüfung oben.

**Grenzen:** Ein selbst gedrucktes Teil ist nicht crashgeprüft. Die Einheit hängt nur oben am Gurt. Bei einem Aufprall von hinten kann
sie unten zum Kind hin ausschwingen, die Box bleibt dabei in der Schale. Im Hochsommer die Box nicht im geparkten Auto lassen, das gilt
für PETG und für die Akkuzellen.

## Offen

- Box wiegen (Rechnung mit 1,5 kg angenommen) und die Höhe hinten messen (siehe oben).
- Riemen links an der Box (Punkt y 104, z 118): Ist er montiert? Der Eckumgriff beginnt 12 mm dahinter (`Y_WRAP`).
- Neigung der Lehnen: Die Schale liegt parallel zur Lehne an, die Box ist also so geneigt wie die Lehne. Für die Sicherheit
  ist das egal. Ein Keil zum Geraderichten kann später dazukommen.
