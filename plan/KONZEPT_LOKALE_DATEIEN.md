# Konzept: Eigene Audiodateien auf der Peppa Box (ohne WLAN abspielbar)

Stand 20.12.2026 · Status: **umgesetzt (Stufen 1–3), am Gerät noch nicht geprüft** · alle Entscheidungen wie vorgeschlagen (Jan, 20.12.)

## 1. Ziel in einem Satz

Eltern laden vom Handy oder PC beliebige Audiodateien über die Eltern-App auf die Box, verbinden sie mit einer Karte, und das Kind merkt beim Abspielen keinen Unterschied zu einer Spotify-Karte – nur dass es auch ohne Internet geht.

## 2. Grundidee: Eine Karte hat einen Inhalt, der Inhalt kann zwei Quellen haben

Heute gilt: Karte → Spotify-Adresse. Neu gilt: Karte → **Inhalt**, und ein Inhalt hat

- eine **Spotify-Quelle** (wie bisher), und/oder
- eine **lokale Quelle** („Auf der Box“: hochgeladene Dateien).

Daraus ergeben sich drei Arten von Karten, die in der App gleich bedient werden:

| Art | Auf der Karte steht | Spielt | Cover/Titel |
| --- | --- | --- | --- |
| Spotify (wie heute) | Spotify-Link | Spotify | Spotify |
| Spotify + auf der Box | Spotify-Link (bleibt) | Dateien von der Box | Spotify oder Datei |
| Nur auf der Box | Box-Link (siehe 5.4) | Dateien von der Box | Datei, optional Spotify-Link, eigenes Bild |

Der wichtigste Komfortgewinn steckt in der mittleren Zeile: **Eine schon bespielte Spotify-Karte bekommt ihre Dateien einfach dazu**, sie muss nicht neu beschrieben werden. Die Box erkennt am Spotify-Link, dass es dazu Dateien gibt.

**Vorschlag zum Vorrang (Entscheidung E1):** Gibt es Dateien auf der Box, spielt die Box **immer** die Dateien, nicht nur ohne Internet. Gründe: Es gibt keinen Wechsel der Quelle mitten im Hören (Titelfolge und gemerkte Stelle passen nur innerhalb einer Quelle), der Start ist schneller und zuverlässiger als bei Spotify, und unterwegs am Handy-Hotspot kostet es kein Datenvolumen. Fehlen die Dateien oder sind sie beschädigt, und die Karte hat einen Spotify-Link, spielt die Box Spotify (wenn Internet da ist).

## 3. Was das Kind erlebt (Anforderung „kein Unterschied“)

Alles, was an der Box hörbar oder bedienbar ist, läuft über dieselben Wege wie bei Spotify:

- **Gleiche Tonkette:** Die lokalen Dateien werden in dasselbe Programm gespeist, das heute den Spotify-Ton bekommt (`ausgabe.py`). Damit gelten automatisch Equalizer, Lautsprecher/Kopfhörer-Umschaltung, Höchstlautstärke, Drehknopf, Musik-Absenken bei Ansagen, Klick und Haltetöne. Nichts davon wird doppelt gebaut.
- **Gleiche Bedienung:** Play/Pause, vor/zurück, Spulen (halten), von vorn (Play 2 s), Karte weg = Pause, Karte wieder = weiter, Schlummer-Timer, Auto-Aus, Sparzustand, Ruhezeit, Fernbedienung in der App.
- **Gleiche Regeln wie Spotify:** „zurück“ in den ersten 3 s eines Titels = voriger Titel, sonst Titel von vorn; am Ende der Karte Stille und die gemerkte Stelle wird vergessen (wie „zu Ende gehört“ heute); Weiterspielen an der unterbrochenen Stelle 3 s davor (`fortschritt.py`, gleiche Datei).
- **Gleiche Lautheit:** Beim Hochladen misst die Box die Lautheit und gleicht sie an (Abschnitt 6.3), damit eine CD-Kopie nicht plötzlich lauter oder leiser ist als Spotify.
- **Schneller als Spotify:** Erwartet unter 1 s vom Auflegen bis zum Ton (Vermutung, am Gerät messen). Die Ansage „Einen Moment, die Musik kommt gleich“ fällt bei lokalen Karten praktisch weg.

## 4. Was die Eltern in der App erleben

Grundregel der App bleibt: **jede Funktion mit höchstens 2 Klicks**, keine Fachbegriffe.

### 4.1 Neue Karte bespielen (Assistent, Schritt 1 erweitert)

Oben zwei Kacheln: **„Spotify-Link“** (wie heute) und **„Eigene Dateien“**.

Bei „Eigene Dateien“:

1. Große Fläche **„Dateien auswählen“** (Handy: Dateiauswahl mit Mehrfachauswahl; PC zusätzlich **„Ordner auswählen“** und Ziehen & Ablegen). Es werden alle Audioformate angenommen, die Box prüft den Inhalt, nicht die Endung.
2. Sofort erscheint die Titelliste: Name, Dauer, Fortschrittsbalken je Datei und gesamt mit Restzeit. Reihenfolge wird automatisch erkannt (CD-Nummer, Titelnummer, sonst natürliche Sortierung „Folge 2“ vor „Folge 10“), per Ziehen änderbar.
3. **Titel und Cover** werden vorgeschlagen: Titel aus den Datei-Angaben (Album), sonst Ordnername. Cover zur Auswahl nebeneinander: **„Aus der Datei“**, **„Von Spotify“** (Feld „Spotify-Link (optional)“, nutzt die vorhandene Cover-Suche) und **„Eigenes Bild“** (vorhandener Ausschnitt-Dialog). Gibt es einen Spotify-Link, ist dessen Cover vorausgewählt, sonst das aus der Datei.
4. **„Weiter“ geht schon, während das Hochladen noch läuft.** Schritt 2 (Karte auflegen) und Schritt 3 (Fertig, Etikett) sind unverändert. Auf „Fertig“ steht, ob die Dateien schon vollständig auf der Box sind.

### 4.2 Vorhandene Karte „für unterwegs“ ergänzen

Karten → Karte antippen → **„Auf die Box laden (für unterwegs)“** → Dateien auswählen. Fertig, die Karte bleibt, wie sie ist (2 Klicks bis zur Dateiauswahl).

### 4.3 Kennzeichnung und Überblick

- In der Kartenliste ein kleines Zeichen je Karte: **Wolke** = braucht Internet, **Box** = spielt ohne Internet, beides = Spotify-Karte mit Dateien.
- Karte im Detail: Titelliste mit Dauer, umbenennen, Reihenfolge ziehen, Titel entfernen, Dateien hinzufügen, Größe.
- Startseite, wenn kein Internet: „Kein Internet – 7 Karten spielen trotzdem“ (antippen zeigt welche).
- Einstellungen → **Speicher**: freier Platz, alle Inhalte auf der Box mit Größe, Inhalte ohne Karte („nicht verwendet“) zum Löschen.

### 4.4 Löschen

Karte entfernen fragt: „Dateien auch von der Box löschen?“ (Standard: ja, wenn keine andere Karte sie benutzt). Ein Inhalt darf von mehreren Karten benutzt werden (z. B. Ersatzkarte).

## 5. Technik auf der Box

### 5.1 Bausteine

```
Eltern-App ──Hochladen in Stücken──> peppa_web.py ──> medien.py (Ablage, Prüfung, Aufbereitung)
                                                         │
Kartenleser ─> peppa_player.py ─> Weiche (neu) ─┬─> Steuerung (Spotify, unverändert)
Bedienung, Fernbedienung, Automatik ──────────>─┘└─> LokalSpieler (neu) ─> ffmpeg ─> ausgabe.py ─> Lautsprecher/Kopfhörer
```

- **`medien.py` (neu):** Ablage der Dateien und Inhalte, Hochladen in Stücken, Prüfung und Aufbereitung im Hintergrund.
- **`lokal.py` (neu), Klasse `LokalSpieler`:** dieselbe Schnittstelle wie `Steuerung` (`karte_auf`, `karte_weg`, `taste_play`, `von_vorn`, `pausieren`, `taste_springen`, `taste_spulen`, `extern_pausiert`, `wartezeit`, `status`).
- **Weiche (neu, im Player):** Alle, die heute `Steuerung` aufrufen (Kartenleser, Bedienung, Fernbedienung, Automatik), rufen die Weiche. Sie entscheidet je Karte, welche Quelle zuständig ist, und reicht weiter. So bleiben Bedienung und Automatik unverändert, und die bewährte Spotify-Steuerung wird nicht umgebaut.
- **ffmpeg (neu, Debian-Paket):** liest alle üblichen Formate, misst die Lautheit, wandelt um. Einmal installieren über `dienst_einrichten.sh`.

### 5.2 Abspielen

- Je Titel ein `ffmpeg`, das den Ton als S16_LE, 44,1 kHz, Stereo ausgibt (Lautheitsausgleich und Begrenzer gegen Übersteuern gleich mit). Ein Zuführ-Faden reicht den Ton an **eine dauerhaft offene** `ausgabe.py` weiter. Weil `ausgabe.py` zwischen den Titeln offen bleibt, gibt es **keine Lücke und kein Knacken** beim Titelwechsel.
- **Stelle exakt bekannt:** Die Box zählt die weitergereichten Bytes (176 400 je Sekunde). Keine Abfrage bei Spotify nötig, keine Unsicherheit wie bei der Web-API.
- **Pause:** ffmpeg und `ausgabe.py` beenden (wie librespot es heute macht; Pause wirkt in ca. 0,1 s). **Weiter:** neu starten an der gezählten Stelle (`ffmpeg -ss`).
- **Vor/zurück/Spulen/von vorn:** neuer Start an Titel bzw. Stelle; mehrfaches Tippen wird gesammelt wie heute.
- **Kapitel:** Hörbücher als eine lange Datei mit Kapitelmarken (z. B. `.m4b`) werden in Kapitel als Titel aufgeteilt (nur Start/Ende gemerkt, Datei bleibt ganz). Dann springt „vor“ ein Kapitel weiter.
- **Rückmeldung:** Die lokale `ausgabe.py` meldet Tonfluss wie heute über UDP, mit dem Zusatz „Quelle lokal“, damit die Spotify-Wächter diese Meldungen nicht für sich verbuchen. Automatik (Auto-Aus, Timer) zählt den Tonfluss beider Quellen.
- **Wächter:** Fließt bei laufender lokaler Karte 5 s kein Ton, startet der LokalSpieler an der Stelle neu (höchstens zweimal, wie bei Spotify). Danach Ansage „Karte leer“ bzw. Rückfall auf Spotify, wenn vorhanden.

### 5.3 Wechsel zwischen den Quellen

- **Spotify spielte, lokale Karte kommt:** Weiche pausiert Spotify, wartet bis zu 1,5 s, bis die Spotify-Tonausgabe beendet ist (wichtig für Kopfhörer: die Pi-Klinke hat keinen Mischer, nur ein Programm darf sie belegen), dann lokaler Start.
- **Lokal spielte, Spotify-Karte kommt:** lokal sofort beenden, dann Spotify wie heute.
- **Jemand startet über die Spotify-App auf der Box**, während lokal spielt: Die letzte Aktion gewinnt, lokal wird pausiert (librespot meldet „playing“ über das vorhandene Ereignis-Programm).
- Die Spotify-Steuerung bekommt bei lokalen Karten keinen Spielwunsch. Damit greifen ihre Wächter, Reparaturen und „kein Internet“-Ansagen nicht ein.

### 5.4 Was auf eine reine Box-Karte geschrieben wird

Vorschlag (Entscheidung E4): Link der Form `http://peppabox.local/k/<Kennung>`. Die Box erkennt ihn, und ein Handy, das die Karte antippt, öffnet den Inhalt in der Eltern-App. Zusätzlich wie heute die Zuordnung über die Kartennummer in `karten.json`, damit auch nicht beschreibbare Karten (MIFARE Classic) gehen. Intern heißt die Adresse `peppa:lokal:<Kennung>`.

### 5.5 Ablage

```
~/peppa-medien/                  (eigener Ordner, nicht in ~/.config)
  dateien/<sha256>.<endung>      jede Datei genau einmal (gleiche Datei zweimal hochgeladen = einmal gespeichert)
  inhalte/<kennung>.json         Titel, Spotify-Link (optional), Cover-Quelle, Titelliste mit Kapiteln, Lautheit, Zustand
  cover/<kennung>.jpg            gewähltes Cover (wie heute: quadratisch, verkleinert)
  hochladen/<auftrag>/           unfertige Hochladungen (werden nach 7 Tagen weggeräumt)
```

`karten.json` bekommt je Karte optional `"lokal": "<kennung>"`. Spotify-Karten mit Dateien behalten ihre Spotify-Adresse; die Zuordnung Spotify-Link → Inhalt steht im Inhalt. Alle Schreibvorgänge wie heute unter Dateisperre und atomar (erst `.tmp`, dann umbenennen). Ein Inhalt gilt erst als **bereit**, wenn alle Dateien geprüft und gemessen sind.

**Wichtig für später:** Das geplante Schreibschutz-Overlay würde hochgeladene Dateien beim Neustart verwerfen. Der Medienordner muss deshalb vor dem Schreibschutz auf eine eigene beschreibbare Partition (oder vom Overlay ausgenommen werden). Das gehört in den Punkt „Schreibschutz“, nicht in diese Umsetzung.

## 6. Hochladen und Aufbereiten

### 6.1 Hochladen in Stücken (robust gegen WLAN-Aussetzer)

Bekannt aus dem Betrieb: Einzelne Verbindungen zur Box brechen kurz ab (Mesh-Wechsel, Nachträge 17.11. und 05.12.). Deshalb:

- Die App schickt jede Datei in **Stücken zu 4 MB** (`POST /api/medien/stueck`), jedes Stück mit Prüfsumme (SHA-256). Die Box schreibt jedes Stück sofort auf die SD-Karte, nie die ganze Datei in den Arbeitsspeicher (der Pi 3A+ hat nur 512 MB).
- Bricht ein Stück ab, wiederholt die App es (wie heute bei Knopfdrücken, mit Kennung, ohne doppelt). Nach längerem Abbruch fragt die App die Box, welche Stücke schon da sind, und macht dort weiter.
- Bildschirm bleibt während des Hochladens an (Wake Lock im Browser), Hinweis „App offen lassen“. Wird die App doch geschlossen: Dateien erneut auswählen, die Box erkennt fertige Dateien und Stücke und überspringt sie.
- Vor dem Start prüft die Box den freien Platz (mit 2 GB Reserve für das System) und lehnt verständlich ab, wenn er nicht reicht.
- Zeitbedarf (Vermutung): WLAN 2,4 GHz am Pi 3A+ realistisch 2–5 MB/s; ein Hörbuch mit 300 MB also 1–3 Minuten.

### 6.2 Prüfen

Für jede Datei nach dem letzten Stück, im Hintergrund mit niedrigster Priorität (`nice`, `ionice`), damit laufende Musik nicht stockt:

- `ffprobe`: Ist es Ton? Format, Dauer, Angaben (Titel, Album, Interpret, Titel- und CD-Nummer), Kapitel, eingebettetes Cover.
- **Klare Meldungen statt Fehlern beim Abspielen:** „keine Audiodatei“, „Datei beschädigt“, „kopiergeschützt“ (z. B. Audible `.aax`, alte iTunes-`.m4p`; die lassen sich nicht abspielen). Heruntergeladene Spotify-Titel sind ebenfalls verschlüsselt und nicht nutzbar.
- Prüfung läuft abgeschottet (eigener Prozess mit Zeit- und Speichergrenze), weil fremde Dateien Fehler im Leseprogramm auslösen können.

### 6.3 Aufbereiten

- **Lautheit:** Messung nach EBU R128 je Inhalt (Albumwert, damit leise Zwischenstücke leise bleiben), gespeicherter Korrekturwert, angewendet beim Abspielen. Zielwert Vorschlag −14 LUFS (Bezugswert von Spotify). **Annahme, am Gerät zu prüfen:** Raspotify gleicht derzeit nicht an (Einstellung nicht gesetzt). Feinabgleich in der App („lokale Karten lauter/leiser“), Entscheidung E2.
- **Umwandeln nur, wenn nötig (Entscheidung E3):** MP3, AAC/M4A/M4B, Ogg/Opus und FLAC bleiben unverändert (kein Qualitätsverlust, sofort fertig). Alle anderen Formate (WMA, AIFF, ALAC, WAV …) wandelt die Box in Opus 128 kbit/s um. (Umsetzung: MP3 ohne Inhaltsverzeichnis wird nicht neu verpackt; ffmpeg spult dort nach der Bitrate, beim Weiterspielen kann die Stelle bei solchen Dateien um einige Sekunden abweichen.)
- **Cover:** eingebettetes Bild, sonst mitgeladene `cover.jpg`/`folder.jpg`, sonst Spotify-Link, sonst eigenes Bild, sonst ein schlichtes Titelbild. Gewähltes Cover wie heute für das Etikett (40 × 40 bzw. künftig 60 × 60).
- Dauer (Vermutung, messen): Lautheit messen ca. 1–3 min je Stunde Ton auf dem Pi 3A+; Umwandeln deutlich länger. Die App zeigt den Stand je Datei.

## 7. Szenarien und wie sie abgefangen werden

| Szenario | Verhalten |
| --- | --- |
| Box startet ohne WLAN (unterwegs) | **Heute wartet der Player beim Start auf das Netz** (`After=network-online.target`), also bis zur Höchstzeit des Netz-Wartedienstes. Muss geändert werden: Player startet sofort, die Spotify-Teile kümmern sich wie heute selbst um das Netz. Lokale Karten spielen dann Sekunden nach „bereit“. |
| Kein Internet, Spotify-Karte ohne Dateien | wie heute: „kein Internet“. App zeigt, welche Karten offline gehen. |
| Kein Internet, Raspotify startet alle 3 s neu | belastet den Pi 3A+ eventuell während lokaler Musik. Am Gerät messen; falls spürbar: ohne Netz seltener neu starten. |
| Kein Internet = keine Uhrzeit | Der Pi hat keine Uhr; ohne Netz gilt die zuletzt gespeicherte Zeit. Ruhezeit kann dann falsch greifen. Kein neues Problem, wird unterwegs aber häufiger. Hinweis in der App, wenn die Uhrzeit nicht abgeglichen ist. |
| Karte aufgelegt, Dateien laden noch | Mit Spotify-Link und Internet: Spotify spielt. Sonst Ansage „Diese Karte ist noch nicht fertig“ (neue Ansage). |
| WLAN bricht beim Hochladen ab | Stück wird wiederholt, danach wird an der richtigen Stelle weitergemacht (6.1). |
| Handy geht in den Ruhezustand / App geschlossen | Wake Lock; sonst erneut auswählen, Fertiges wird übersprungen. |
| Strom weg beim Hochladen oder Aufbereiten | Unfertiges bleibt unter `hochladen/`, Inhalt bleibt „in Arbeit“, nichts Halbes wird abgespielt; nach dem Start geht die Aufbereitung weiter. |
| Speicher voll | Ablehnung vor dem Start mit Angabe, wie viel fehlt, Link zu „Speicher“. |
| Dieselbe Datei zweimal | wird erkannt und nur einmal gespeichert. |
| Datei kaputt, kopiergeschützt, kein Ton | verständliche Meldung je Datei, die übrigen gehen weiter. |
| Kind spielt Musik, Eltern laden hoch | Aufbereitung mit niedrigster Priorität; WLAN teilt sich Spotify-Strom und Hochladen (Spotify puffert). Am Gerät prüfen, dass nichts stockt. |
| Kopfhörer stecken, Wechsel Spotify ↔ lokal | Reihenfolge nach 5.3, die Klinke ist nie doppelt belegt. |
| Lange Hörbuch-Datei ohne Kapitel | ein Titel; Spulen ±15 s wie gewohnt, Weiterspielen an der Stelle. |
| Lokale Dateien beschädigt, Spotify-Link vorhanden | Rückfall auf Spotify (wenn Internet), Meldung in der App. |
| Unterwegs Dateien hochladen | Über den Handy-Hotspot: Die Übertragung Handy → Box bleibt im Hotspot und kostet **kein** Datenvolumen. Ob `peppabox.local` am Android-Hotspot aufgelöst wird, ist nicht geprüft; Rückfall: Adresse der Box in der App merken. Ganz ohne WLAN geht Verwalten erst mit dem Notfall-WLAN der Box (offener Punkt seit 02.11., Baustein 3). Abspielen geht immer. |
| SD-Karte defekt | Dateien weg. Originale liegen ohnehin auf PC/Handy. Später optional: „Alles sichern“ als Download. |

## 8. Schnittstellen (neu in `peppa_web.py`)

| Endpunkt | Zweck |
| --- | --- |
| `POST /api/medien/neu` | Hochladen anmelden: Dateiliste (Name, Größe, Änderungszeit), optional Inhalt, an den angehängt wird. Antwort: Auftrag, schon vorhandene Stücke, freier Platz |
| `POST /api/medien/stueck` | ein Stück (roh, bis 4 MB, Kopfzeilen: Auftrag, Datei, Nummer, Prüfsumme); wird gestreamt auf die SD geschrieben |
| `GET /api/medien/stand?auftrag=` | Fortschritt je Datei: hochgeladen, geprüft, gemessen, Fehler |
| `GET /api/medien` / `GET /api/medien/<kennung>` | Inhalte mit Größe, Dauer, Titelliste, Zustand; Speicherplatz |
| `POST /api/medien/aendern` | Titel, Reihenfolge, Titel entfernen, Cover-Quelle, Spotify-Link |
| `POST /api/medien/loeschen` | Inhalt löschen (nur, wenn keine Karte ihn benutzt, sonst Rückfrage in der App) |
| Assistent | `POST /api/karten/bespielen` nimmt zusätzlich `lokal: <kennung>` an |

`ThreadingHTTPServer` bleibt; nur die Stück-Route liest den Körper in Teilen statt am Stück (heute Grenze 4096 Bytes bzw. Bildgröße).

## 9. Umsetzung in Stufen (jede für sich testbar und nutzbar)

1. **Abspielen auf der Box:** ffmpeg einrichten, `LokalSpieler`, Weiche, Player ohne Netz-Wartezeit, Kartenadresse `peppa:lokal:`, Ablage. Zum Testen Dateien per Skript ablegen. Tests mit nachgebildetem ffmpeg und echter `ausgabe.py`-Kette (wie die vorhandenen Tests), Fehlerfälle (Datei fehlt, ffmpeg stirbt, Kopfhörer, Wechsel der Quellen, Karte weg, Timer).
2. **Hochladen und Aufbereiten:** Stück-Schnittstelle, Prüfung, Lautheit, Cover aus Datei, Speicher. Tests: Abbrüche, Wiederholung, doppelte Stücke, Strom weg, voller Speicher, kaputte und kopiergeschützte Dateien.
3. **App:** Assistent „Eigene Dateien“, „Auf die Box laden“ an der Karte, Kennzeichnung, Speicher-Seite, Offline-Hinweis. Browser-Tests mit echtem Chrome (Handy-Breite, hell/dunkel), Abbruch mitten im Hochladen, ≤ 2 Klicks.
4. **Am Gerät messen:** Startzeit lokal, CPU beim Abspielen und Aufbereiten, Hochladegeschwindigkeit, Lautheit lokal gegen Spotify, Box ohne WLAN einschalten.

Update: Stufe 1 braucht einmal `dienst_einrichten.sh` (ffmpeg, geänderter Player-Dienst). Stufen 2–3 voraussichtlich nur Update über die App. Keine neue Hardware, nichts am Gehäuse.

## 10. Entscheidungen von Jan (20.12.2026: alle wie vorgeschlagen)

| Nr. | Frage | Vorschlag |
| --- | --- | --- |
| E1 | Spotify-Karte mit Dateien: Dateien immer oder nur ohne Internet? | **immer** (2.) |
| E2 | Lautheit lokaler Dateien angleichen? Auch Spotify angleichen (Raspotify-Einstellung)? | lokal ja, Ziel −14 LUFS; Spotify erst nach Hörvergleich |
| E3 | Formate umwandeln nur wenn nötig oder alles einheitlich? | nur wenn nötig |
| E4 | Was steht auf reinen Box-Karten? | `http://peppabox.local/k/<Kennung>` + Kartennummer |
| E5 | Notfall-WLAN der Box (Verwalten ganz ohne WLAN) jetzt mit dazu? | später, eigener Punkt |

## 11. Kosten und Sparhinweise

- **Keine Anschaffung nötig.** Die vorhandene SD-Karte (128 GB) reicht: MP3 mit 128 kbit/s braucht ca. 58 MB je Stunde, also grob 1 500 Stunden je 100 GB frei. Den tatsächlich freien Platz zeigt die App.
- **Spart Datenvolumen:** Am Handy-Hotspot kostet Spotify ca. 70 MB je Stunde (160 kbit/s). Eine Spotify-Karte mit Dateien auf der Box kostet unterwegs nichts.
- Dateien nur aus eigenen, nicht kopiergeschützten Quellen (z. B. eigene CDs, gekaufte Downloads ohne Kopierschutz).
