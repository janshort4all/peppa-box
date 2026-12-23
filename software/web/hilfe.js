// Hilfe: häufige Fragen, Notfall-Knöpfe und Fehlersuche (Meldungen und Diagnose zum Kopieren).
import {$, boxAktion, esc, fehlerText, holen, kopieren, symbol, toast, ZEITLIMIT} from './kern.js';

const FAQ = [
  ['Wie bespiele ich eine neue Karte?', `<ol class="schritte"><li><span>Auf der Startseite <b>Neue Karte bespielen</b> tippen.</span></li>
    <li><span>In Spotify den Link der Playlist kopieren (Playlist öffnen → drei Punkte → Teilen → Link kopieren) und hier einfügen. Titel und Cover werden von allein gesucht.</span></li>
    <li><span>Die Karte auf das Kartenfach der Box legen. Fertig.</span></li></ol>`],
  ['Wie kommen die Etiketten auf die Karten?', `<ol class="schritte"><li><span>Unter <b>Karten</b> den Etikettenbogen (oder ein einzelnes Etikett) herunterladen.</span></li>
    <li><span>Den Bogen (PDF) zu Hause auf A4 drucken, Größe <b>100 %</b> (nicht „An Seite anpassen“), am besten auf Fotopapier. Die Messlinie unten muss 50 mm lang sein. Wer am dm-Automaten drucken will: <b>Einstellungen → Etiketten → 10 × 15-Fotoabzug</b>.</span></li>
    <li><span>Cover an der grauen Linie auf 60 × 60 mm ausschneiden, in die Schiebeplatte legen, Platte in die Karte schieben bis es klickt.</span></li>
    <li><span>Unter <b>Karten</b> „als gedruckt“ markieren. Für die alte Karte (Freiform-Sticker): <b>Einstellungen → Etiketten</b>.</span></li></ol>`],
  ['Kann ich die Box vom Handy aus steuern?', `<p>Ja. Auf der Startseite unter <b>Musik</b> gibt es dieselben Funktionen wie an der Box: Play/Pause, vorheriger und nächster Titel, 15 Sekunden zurück und vor, Karte von vorn und die Lautstärke. Spielt die Karte eigene Dateien, steht darüber, welcher Titel läuft. Tippe darauf, um alle Titel zu sehen und einen davon zu starten. Unter <b>Box</b> geht es in den Sparzustand oder ganz aus. Den Schlummer-Timer (Mond an der Box) stellst du direkt auf die gewünschte Zeit. Ist er abgelaufen, geht die Box 2 Minuten später ohne Ansage ganz aus. Wer vorher Play antippt oder eine Karte auflegt, hält sie wach. Solange diese Seite offen ist, bleibt die Box an.</p>`],
  ['Die Karte spielt nichts', `<p>Schau auf der Startseite, ob die Box die Karte sieht: Dort erscheint der Titel der Playlist. Steht dort „Diese Karte ist noch leer“, muss sie zuerst bespielt werden. Wird die Karte gar nicht erkannt, die Karte mittig auf das Kartenfach legen und kurz warten. Hilft das nicht, <b>Musik neu starten</b>.</p>`],
  ['Die Musik hängt oder bricht ab', `<p>Auf der Startseite den <b>Zustand</b> prüfen: Ohne WLAN oder mit schwachem WLAN gibt es keine Musik von Spotify. Danach hilft meist <b>Musik neu starten</b>. Die Box bleibt dabei an. Bleibt das Problem, unten unter <b>Fehlersuche</b> die Diagnose kopieren und in den Chat einfügen.</p>`],
  ['Urlaub: Wie kommt die Box ins Hotel- oder Ferien-WLAN?', `<p>Handy-Hotspot einschalten (zu Hause schon eingetragen), die Box verbindet sich damit. Das Handy ist dann selbst im Hotspot und öffnet diese Seite (peppabox.local). Unter <b>Einstellungen → WLAN</b> „WLANs in der Nähe suchen“, das Hotel-WLAN antippen, Passwort eingeben, <b>Speichern</b>. Die Box wechselt; klappt es nicht innerhalb von etwa 45 Sekunden, geht sie zurück in den Hotspot. Danach Hotspot aus und das Handy ebenfalls ins Hotel-WLAN, dann ist die Seite wieder erreichbar. Hotel-WLANs mit Anmeldeseite gehen nicht – dann bleibt der Hotspot. Das Heim-WLAN lässt sich hier nicht ändern oder löschen.</p>`],
  ['Wie schalte ich die Box an der Ein-Taste aus?', `<p>Ein-Taste gedrückt halten: Es kommen drei Spieluhr-Töne, dann ein <b>Gong</b> (nach 2 Sekunden) – jetzt loslassen, die Box sagt „Tschüss“ und geht in den <b>Sparzustand</b>. Die Ein-Taste weckt sie sofort wieder. Wer weiter hält, hört jede Sekunde ein leises Ticken; nach 10 Sekunden sagt die Box „Ich schalte mich jetzt ganz aus“ – loslassen, sie ist <b>ganz aus</b> (Einschalten dauert dann länger). Vor dem Gong losgelassen passiert nichts. Ganz kurz drücken sagt den Akkustand an. Die Töne lassen sich unter Einstellungen → Tasten &amp; Touch abschalten.</p>`],
  ['Was bedeutet „nur in dieser Box“?', `<p>Manche Karten lassen sich nicht beschreiben. Die Box merkt sich dann selbst, welche Playlist zur Karte gehört. Sie spielt wie jede andere Karte, aber nur an dieser Box.</p>`],
];

export function hilfe(w, signal) {
  w.innerHTML = `
    <h1>Hilfe</h1>
    <section class="k"><h2>Häufige Fragen</h2>${FAQ.map(([f, a]) => `<details><summary>${esc(f)}</summary><div>${a}</div></details>`).join('')}</section>
    <section class="k"><h2>Wenn etwas nicht klappt</h2>
      <div class="steuerung">
        <button class="btn haupt" data-was="musik">${symbol('musik')}<span>Musik neu starten</span></button>
        <button class="btn" data-was="neustart">${symbol('neu')}<span>Box neu starten</span></button>
      </div>
      <p class="leise klein" style="margin-bottom:0">Musik neu starten hilft, wenn Spotify hängt; die Box bleibt an. Box neu starten dauert etwa eine Minute.</p></section>
    <section class="k" id="fehlersuche"><h2>Fehlersuche</h2>
      <p class="leise klein" style="margin-top:0">Nach einem Fehler öffnen, kopieren und in den Chat einfügen.</p>
      <details id="mdetails"><summary>Letzte Meldungen der Box</summary><pre id="mtext">wird geladen …</pre>
        <button class="btn" id="mkopieren" data-quelle="mtext">${symbol('kopieren')} Meldungen kopieren</button></details>
      <details id="ddetails"><summary>Diagnose (für die Fehlersuche)</summary>
        <p class="leise klein">Zustand von Ton, Diensten und Spotify und das Protokoll, auch vom vorigen Lauf.</p><pre id="dtext">wird geladen …</pre>
        <button class="btn" id="dkopieren" data-quelle="dtext">${symbol('kopieren')} Diagnose kopieren</button></details></section>`;

  w.addEventListener('click', e => { const b = e.target.closest('[data-was]'); if (b) boxAktion(b.dataset.was); }, {signal});
  $('#mdetails', w).addEventListener('toggle', async e => {
    if (!e.target.open) return;
    try { const m = await holen('/api/meldungen'); const p = $('#mtext', w); p.textContent = m.text || '(keine Meldungen)'; p.scrollTop = p.scrollHeight; }
    catch (x) { $('#mtext', w).textContent = fehlerText(x); }
  }, {signal});
  ['#mkopieren', '#dkopieren'].forEach(id => $(id, w).addEventListener('click', async e => {
    const text = $('#' + e.currentTarget.dataset.quelle, w).textContent;
    if (!text || text === 'wird geladen …') { toast('Noch nicht geladen, bitte kurz warten.', 'fehler'); return; }
    const ok = await kopieren(text);
    toast(ok ? 'Kopiert – jetzt im Chat einfügen.' : 'Kopieren ging nicht. Text lange drücken und markieren.', ok ? 'ok' : 'fehler');
  }, {signal}));
  $('#ddetails', w).addEventListener('toggle', async e => {
    if (!e.target.open) return;
    $('#dtext', w).textContent = 'wird geladen …';
    try { const d = await holen('/api/diagnose', ZEITLIMIT.diagnose); $('#dtext', w).textContent = d.text || '(keine Angaben)'; }
    catch (x) { $('#dtext', w).textContent = fehlerText(x); }
  }, {signal});
}
