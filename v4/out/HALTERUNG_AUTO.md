# Halterung fürs Auto (Stand 21.12.2026)

Die Box hängt im Fond hinten an der Lehne des Vordersitzes, das Gitter zeigt zum Kind. Eine Schale aus PETG in einem Teil,
einfarbig beige, ohne Schrauben. **An der Box wird nichts befestigt.** Hinten oben an der Schale sind zwei Gurttaschen, 9 cm auseinander.
In jede wird ein Ende des Gurtbands von oben eingeschoben und mit zwei Schrauben quer verschraubt. Oben läuft das Band einmal vor den Kopfstützenstangen entlang. Gilt für beide Autos (Peugeot 508 SW II, Mercedes GLC 400 elektrisch); nur die Länge der Schlaufe ist je Auto anders.

Bilder: `halterung_ansicht.png` · Prüfbericht mit allen Rechnungen: `PRUEFBERICHT_HALTERUNG.md` · Modell: `v4/halterung.py`

## Dateien

| Datei | Zweck |
| --- | --- |
| `17_halterung_auto_PETG.stl` | Druckteil. Lage = Einbaulage, **Boden auf der Platte, nicht drehen** |
| `17f_modifier_halterung_FUZZY_aussenhaut.stl` | Modifier „Fuzzy Skin: Kontur“, nur die Sichtflächen außen (wie beim Korpus). Gleiche Koordinaten wie das Druckteil |
| `halterung_rastung_schnitt.png` | Schnitt durch Nase, Spitze und Zunge in der Mitte |
| `halterung_usb_schnitt.png` | Schnitt durch die USB-C-Buchse mit gestecktem Ladekabel und Lehne |

## So hält die Box (nur über die Form)

- **Unten:** Boden 5 mm. **Hinten und an den hinteren Ecken:** Rückwand und Eckumgriffe in voller Höhe.
- **Seitlich:** Ränder 8 mm hoch, dazu die Eckumgriffe. Drehknopf und Klinke bleiben frei.
- **Oben hinten:** Eine Lippe greift 2,5 mm über die hintere Oberkante der Box. Deckel, Ein-Taste und Kartenschlitz bleiben frei.
- **Vorne:** Eine Federzunge mit Nase steht 6 mm hoch vor der Box, also unter dem Gitter. Innen an der Nase sitzt eine kleine
  45°-Spitze. Sie greift in die Fuge vorn unten an der Box, also in die Fase an der Oberkante des Bodens unter der waagerechten
  Korpus-Unterkante. Drückt die Box nach vorn, schiebt diese Fase die Spitze nach oben. Die Nase kann deshalb unter Last nicht nach
  unten wegfedern; dafür müsste sie die Box zurückschieben. Ohne die Spitze würde die Zunge schon ab etwa 6 g so weit nachgeben, dass
  die Box über die Nase rutscht (Einzelheiten im Prüfbericht). Die Zunge ist 50 mm breit und direkt hinter der Nase auf 4,5 mm verstärkt.
  Sie trägt die Kraft auf Zug. Der Querriegel vorn ist nur noch die Kante der Bodenplatte und trägt nicht.
- Kippen nach vorn geht nicht, weil dafür die hintere Oberkante steigen müsste und die Lippe das verhindert. Abheben vorn geht nicht,
  weil dafür die vordere Unterkante nach vorn wandern müsste und die Nase im Weg ist. Kleine Rippen innen nehmen das Klappern.

## Einkauf

| Teil | Anzahl | Link |
| --- | --- | --- |
| Stabilit Gurtband Meterware 25 mm, Polypropylen, blau, 80 kg (vorhanden) | Länge je Auto, siehe unten | [BAUHAUS 10197267](https://www.bauhaus.info/gurtbaender/stabilit-gurtband-meterware/p/10197267) |
| Spanplattenschraube 3 × 16, brüniert (schwarz), Senkkopf, Pozidriv PZ 1, 20 Stück | 4 (2 je Seite) | [BAUHAUS 10800499](https://www.bauhaus.info/holzschrauben-spanplattenschrauben/spanplattenschraube/p/10800499) |

Ein Klemmschloss ist nicht nötig. Die Schraubenköpfe liegen versenkt auf der Seite zur Lehne. Senkung Ø 6,2 / 90°, ausgelegt auf einen Kopf mit Ø 6 mm wie bei Ihren Senkschrauben 3 × 12.

## Vor dem Druck an der Box messen

Die Lippe hat laut Modell 0,6 mm Luft über der Box (Box-Höhe 140,0). **Mit dem Messschieber die Höhe der Box hinten links und
hinten rechts messen**, von der Standfläche bis zur Oberkante des Korpus. Liegen beide Werte zwischen 139,6 und 140,4, passt die Datei.
Sonst den Wert melden, dann wird `SP_OBEN` angepasst.

**Ladekabel messen:** die Kabeldicke direkt hinter dem Knickschutz und die Länge des Kunststoffgehäuses von der Stirnfläche (da, wo
das Metall herauskommt) bis dahin, wo das Kabel frei ist. Gerechnet ist mit 4,0 und 20 mm. Der Abstand zur Lehne ist etwa
14 + 4,5 × Kabeldicke, wenn das Gehäuse 20 mm lang ist; jeder Millimeter mehr Gehäuse macht ihn 1 mm größer. Andere Werte melden, dann
wird `STECKER` angepasst und die Datei neu gebaut.

**An beiden Lehnen prüfen:** ein Lineal senkrecht an die Rückseite der Lehne halten, etwa von Kopfstützenhöhe 15 cm nach unten.
Wölbt sich die Lehne in der Mitte mehr als 2 mm vor, reicht die Luft am Kabelbogen nicht.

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
| Struktur → Füllung | Fülldichte / Füllmuster | **50 % / Gyroid** (15 % / Geradlinig). Füllt Band, Abstandsstück oben, Leiste und Bodenmitte |
| Stützen | Stützen aktivieren | **aus**. Nichts ist flacher als 45°, außer der Lippe (3,3 mm frei überhängend), den Fensterbrücken, den waagerechten Schraubenlöchern (Ø 2,5–6,2) und den unteren Enden der Rippen (1,5 mm) |
| Geschwindigkeit → erste Schicht | Erste Schicht | 30 mm/s (50) |
| Geschwindigkeit → restliche Schichten | Außenwand / Innere Wand | 60 (160) / 120 (200) mm/s |
| Geschwindigkeit → Beschleunigung | Außenwand | 2000 (5000) mm/s² |
| Geschwindigkeit → Überhang-Geschwindigkeit | Verlangsamen bei Überhängen | **aus** (an). Sonst springt die Fuzzy-Außenwand im Tempo |
| Sonstiges → Umrandung | Randtyp / Randbreite / Lücke | **Nur Außenrand / 6 mm / 0**. Großer flacher Boden, gegen Abheben der Ecken |
| Sonstiges → Fuzzy Skin | Fuzzy Skin | Nur lackiert |
| | Generierungsmodus / Rauschtyp | Verschiebung / Klassisch |
| | Punktabstand / Stärke | 0,30 / 0,20 |
| | Fuzzy Skin auf die erste Schicht anwenden | aus |
| Modifizierer `17f` → Sonstiges | Fuzzy Skin | **Kontur**. Nur außen; Innenflächen, Lippe, Fensterkanten, Zunge und Gurttaschen bleiben glatt |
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

**Nach dem Druck:** Rand entfernen. Die Nase mit dem Daumen etwa 7 mm nach unten drücken (etwa 20 N), sie muss frei federn und von
selbst zurückgehen. An den Schlitzen darf kein Faden hängen bleiben. Die kleine Spitze innen an der Nase nicht abfeilen oder entgraten,
sie ist Teil der Rastung.

## Gurtband und Länge

- **Prinzip:** Jedes Bandende wird **doppelt umgeschlagen** von oben in eine Gurttasche geschoben, einen Schlitz 28 × 3,8 mm, 30 mm tief.
  Zwei Senkschrauben gehen quer von der Lehnenseite durch die Außenwand, durch **beide Bandlagen** und dahinter in den Kunststoff. Jede Schraube
  ist also vor und hinter dem Band gehalten und wird nur auf Abscheren belastet. Das Ende sieht man nicht. Oben läuft das Band einmal
  **vor den Kopfstützenstangen** entlang, auf der Seite zum Vordersitz, und liegt auf der Oberkante der Lehne auf. Die Stangen halten es nach hinten.
- **Länge je Auto:** Im Auto mit einer Schnur abmessen: von der linken Gurttasche hoch, vor den Stangen entlang, rechts herunter. Dabei
  die Schale so halten, dass die **Oberkante der Box unter der Kinnhöhe des Kindes** liegt. Dazu kommen 2 × 6 cm für die umgeschlagenen Enden.
  Schnittenden kurz mit dem Feuerzeug anschmelzen.
- **Einbau (je Seite, Schale liegt auf dem Tisch):**
  1. Ende 3 cm umschlagen. Die Falz zeigt nach unten.
  2. Mit der Falz voran ganz in die Gurttasche schieben, bis zum Boden. Der lange Strang liegt außen, also zur Lehne hin.
  3. Die beiden Schrauben von der Lehnenseite eindrehen, von Hand oder mit wenig Drehmoment, bis der Kopf bündig in der Senkung sitzt.
     Die Spitze drückt sich durch beide Bandlagen. Nicht nachbohren.
- **Funktionsprüfung, einmal nach dem Einbau:** die Schale am Band aufhängen, zum Beispiel an einer Türklinke, und mit **beiden Händen
  kräftig nach unten ziehen**, etwa 20 kg. Das ist mehr, als ein Strang beim Aufprall tragen muss (18 kg). Wie viel das Gewebe an einem
  Schraubenloch trägt, gibt kein Hersteller an. Diese Prüfung ist der Nachweis.
- **Länge ändern oder anderes Auto:** eine Seite abschrauben, Band kürzen oder ein neues Stück nehmen (1,35 €/m) und wieder einschrauben.
  Die Gewinde im Kunststoff werden wiederverwendet. Ein Band mit vielen alten Löchern lieber ersetzen.

## Einsetzen und Herausnehmen (Schale hängt im Auto)

- **Einsetzen:** Box auf Bodenhöhe von vorn einschieben, **bis sie hinten anliegt** und unter der Lippe sitzt. Sie drückt die Nase über
  die Rampe nach unten, die Nase schnappt vor der Box hoch. Danach rutscht die Box bei geneigter Lehne von selbst 1 mm nach vorn an die
  Spitze, das ist gewollt.
- **Herausnehmen:** Mit den Fingern die Box an der Vorderseite 1 mm nach hinten drücken, dann die Nase mit dem Daumen ganz nach unten
  drücken (etwa 20 N) und die Box nach vorn herausziehen. Ohne das Zurückdrücken klemmt die Spitze in der Fuge, dann braucht der Daumen
  etwa 40 N. Das ist Absicht: Unter Zug nach vorn bleibt die Box eingerastet.
- Auf dem Tisch geht das nur, wenn die Schale vorne über die Tischkante ragt, weil die Zunge nach unten federt.
- **Ladekabel:** erst einstecken, wenn die Box in der Schale sitzt, und **vor dem Herausnehmen abziehen** (siehe unten).

## Laden während der Fahrt

Die Schale steht **32,5 mm** von der Lehne ab (früher 14), damit Ihr gerades Ladekabel Platz hat. Das Kunststoffgehäuse des Steckers
ragt durch das Fenster hinten (von hinten gesehen das linke). Dahinter biegt das Kabel in einem Bogen mit 16 mm Radius nach unten,
bis zur Lehne bleiben 2 mm Luft. Unten läuft es neben der Abstandsleiste vorbei, die mittig sitzt und 8 mm vor dem Kabel endet.
Oben liegt ein Abstandsstück zwischen den Gurttaschen an der Lehne, unten die Leiste. So steht die Schale parallel zur Lehne.

- **Einstecken:** Die Box sitzt in der Schale. Die Schale hängt am Gurt, unten etwas von der Lehne wegziehen und den Stecker von hinten
  durch das Fenster einstecken. Das Kabel nach unten führen, nicht zur Seite knicken.
- **Abziehen, bevor die Box herauskommt.** Sonst zieht das Kabel den Stecker durch das Fenster und belastet die Buchse in der Box.
- Gerechnet ist mit **20 mm Gehäuse und 4 mm Kabel** (vorläufig, siehe „Vor dem Druck messen“). Ein Winkelstecker würde mit
  14 mm Abstand auskommen, müsste aber 2,9 mm tief in die Öffnung 10,8 × 7 der Box passen.

## Festigkeit (Kurzfassung, Einzelheiten im Prüfbericht)

Gerechnet mit 1,5 kg Box (noch nicht gewogen), bei 60 °C (geparktes Auto im Sommer, PETG hat dann etwa die halbe Festigkeit) und Kerbfaktor 2.
Banddicke 1,5 mm (Annahme). Lastfälle: Stand, Schlagloch 3 g, Aufprall von hinten 10 g. Kleinste Sicherheit: 1,6 an der Zunge direkt
hinter der Nase und 1,7 an der Lochleibung in der Außenwand der Gurttasche, beide nur beim Aufprall. Die Zunge ist dabei so gerechnet,
als drücke die ganze Kraft oben an der Spitze; tatsächlich geht der größte Teil tiefer über die ebene Fläche der Nase. Gurt: zwei Stränge, je Strang beim Aufprall 178 N. Das ungelochte Band
hat damit 4,4-fache Reserve, mit halber Belastbarkeit am Umschlag oben 2,2. An den Schraubenlöchern ist das Band nicht berechenbar, dafür die
Zugprobe oben. Im Stand trägt jeder Strang nur 10 N.

**Grenzen:** Ein selbst gedrucktes Teil ist nicht crashgeprüft. Die Einheit hängt nur oben am Gurt. Bei einem Aufprall von hinten kann
sie unten zum Kind hin ausschwingen, die Box bleibt dabei in der Schale. Im Hochsommer die Box nicht im geparkten Auto lassen, das gilt
für PETG und für die Akkuzellen.

## Offen

- Box wiegen (Rechnung mit 1,5 kg angenommen) und die Höhe hinten messen (siehe oben).
- Ladekabel messen (Dicke, Gehäuselänge) und Lehnen mit dem Lineal prüfen (siehe oben).
- Riemen links an der Box (Punkt y 104, z 118): Ist er montiert? Der Eckumgriff beginnt 12 mm dahinter (`Y_WRAP`).
- Neigung der Lehnen: Die Schale liegt parallel zur Lehne an, die Box ist also so geneigt wie die Lehne. Für die Sicherheit
  ist das egal. Ein Keil zum Geraderichten kann später dazukommen.
