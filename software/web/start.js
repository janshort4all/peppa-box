// Start: alles, was man im Alltag braucht, auf einer Seite.
// Karte im Fach + neue Karte, Zustand, Musik (Fernbedienung wie an der Box + Lautstärke), Schlummer-Timer,
// Box (Musik neu starten, Sparzustand, neu starten, ausschalten).
import {$, NB, S, TYPEN, abo, bedient, boxAktion, coverBild, esc, fern, karteLaden, melden, sicher, symbol, toast, zustandLaden, zustandTexte} from './kern.js';
import {dauer} from './medien.js';

const FERN = [['zurueck', 'vorheriger', 'Vorheriger Titel'], ['zurueckspulen', 'zurueckspulen', '15 Sekunden zurück'],
              ['play', 'play', 'Play / Pause'], ['vorspulen', 'vorspulen', '15 Sekunden vor'], ['vor', 'naechster', 'Nächster Titel']];

// ------------------------------------------------------------ Karte im Fach

function heroHtml(k) {
  if (!k) return '<p class="leise" style="margin:0">Verbinde mit der Box …</p>';
  if (!k.laeuft) return `<div class="hinweis fehler" style="margin:0">Die Box-Software läuft gerade nicht. Das ist kurz nach dem Einschalten normal. Bleibt es so, unten <b>Musik neu starten</b> tippen.</div>`;
  const d = k.kartendaten;
  const leser = k.leser ? `<div class="hinweis warn">${esc(k.leser)}</div>` : '';
  if (!d) {
    return `${leser}<div class="hero leerfach"><div><div class="fach">${symbol('karten')}</div>
      <div class="titel">Keine Karte im Fach</div>
      <p class="leise">Lege eine Karte auf das Kartenfach der Box, dann spielt die Musik.</p></div></div>`;
  }
  if (!d.uri) {
    return `${leser}<div class="hero leerfach"><div><div class="fach">${symbol('karten')}</div>
      <div class="titel">Diese Karte ist noch leer</div>
      <p class="leise">Auf der Karte steht noch keine Playlist. Mit „Neue Karte bespielen“ bekommt sie eine.</p></div></div>`;
  }
  const typ = TYPEN[d.typ] || 'Spotify';
  return `${leser}<div class="hero">
    <div>${coverBild(d.cover, d.cover ? '' : 'suche', d.titel || '')}</div>
    <div><div class="leise klein">Jetzt im Kartenfach</div>
      <div class="titel">${esc(d.titel || typ)}</div>
      <div style="margin-top:8px;display:flex;gap:6px;flex-wrap:wrap"><span class="marke">${esc(typ)}</span>
        ${d.link_auf_karte ? '' : '<span class="marke warn" title="Der Link steht nicht auf der Karte, sondern nur in dieser Box.">nur in dieser Box</span>'}
        ${d.offline ? '<span class="marke gut" title="Spielt Dateien von der Box, auch ohne Internet.">Von der Box, ohne Internet</span>' : ''}
        ${d.quelle && d.quelle !== 'spotify' && !d.offline ? '<span class="marke warn">Dateien noch nicht fertig</span>' : ''}</div>
      ${d.cover ? '' : '<p class="leise klein">Noch kein Cover. Unter „Karten“ kannst du ein eigenes Bild wählen.</p>'}</div></div>`;
}

// ------------------------------------------------------------ Seite

export function start(w, signal) {
  w.innerHTML = `
    <h1 class="unsichtbar">Start</h1>
    <section class="k" id="karte-im-fach"><div id="hero"></div>
      <a class="btn haupt gross" id="neuekarte" href="#/karten/neu" style="margin-top:14px">${symbol('plus')} Neue Karte bespielen</a></section>

    <a class="k statuszeile" id="status" href="#/einstellungen/zustand" aria-label="Zustand der Box ansehen">
      <div id="ampel"></div><div class="minis" id="minis"></div><span class="pfeil">${symbol('rechts')}</span></a>

    <section class="k" id="musik"><h2>Musik</h2>
      <div id="laeuft" class="versteckt"><button class="laeuft" id="laeuftknopf" aria-expanded="false" aria-controls="tliste">
        <span class="mt"><span class="leise klein" id="lnr"></span><b id="lname"></b><span class="leise klein" id="lstelle"></span></span>${symbol('rechts')}</button>
        <ol class="titelliste wahl versteckt" id="tliste" aria-label="Titel zum Auswählen"></ol></div>
      <div class="fern" role="group" aria-label="Fernbedienung">${FERN.map(([b, sym, name]) =>
        `<button class="fernknopf${b === 'play' ? ' playknopf' : ''}" data-fern="${b}" aria-label="${name}" title="${name}">${symbol(sym)}${b.endsWith('spulen') ? '<small>15 s</small>' : ''}</button>`).join('')}</div>
      <div class="fernhinweis leise klein" id="fernhinweis"></div>
      <div class="laut"><div class="zahl" id="lzahl">–</div>
        <div style="flex:1"><input type="range" id="lregler" min="0" max="100" step="1" disabled aria-label="Lautstärke"><div class="leise klein" id="ltext"></div></div></div>
      <button class="btn klein hell" data-fern="von_vorn" id="vonvorn" style="margin-top:10px">${symbol('neu')} Karte von vorn</button></section>

    <section class="k"><h2>${symbol('timer')} Schlummer-Timer</h2>
      <div id="tknoepfe" class="knoepfe">${[15, 30, 45, 60].map(m => `<button class="btn" data-min="${m}">${m}${NB}Min</button>`).join('')}</div>
      <div id="taktiv" class="versteckt"><div class="wert" id="trest"></div><button class="btn" id="tstopp" style="margin-top:10px;width:100%">Timer abbrechen</button></div>
      <p class="leise klein" style="margin-bottom:0">Nach der gewählten Zeit wird die Musik leiser und endet. 2 Minuten später geht die Box ohne Ansage ganz aus.</p></section>

    <section class="k"><h2>Box</h2>
      <div class="steuerung">
        <button class="btn" data-was="musik" id="musikneu">${symbol('musik')}<span>Musik neu starten</span></button>
        <button class="btn" data-was="sparen">${symbol('mond')}<span>Sparzustand</span></button>
        <button class="btn" data-was="neustart">${symbol('neu')}<span>Box neu starten</span></button>
        <button class="btn gefahr" data-was="aus">${symbol('aus')}<span>Ausschalten</span></button>
      </div>
      <p class="leise klein" style="margin-bottom:0">Musik hängt? Erst <b>Musik neu starten</b> (die Box bleibt an), hilft das nicht, <b>Box neu starten</b>.</p></section>`;

  // Karte im Fach: nur neu zeichnen, wenn sich etwas geändert hat (sonst flackern die Bilder)
  let zuletzt = null;
  abo(signal, 'karte', () => {
    const k = S.karte, d = k && k.kartendaten;
    const sig = JSON.stringify([!!k, k && k.laeuft, k && k.leser, d]);
    if (sig === zuletzt) return;
    zuletzt = sig; $('#hero', w).innerHTML = heroHtml(k);
    $('#neuekarte', w).innerHTML = `${symbol('plus')} ${d && !d.uri ? 'Diese Karte bespielen' : 'Neue Karte bespielen'}`;
  });

  // Fernbedienung: Play/Pause-Symbol nach der Box, gesperrt ohne Karte mit Playlist
  let gewollt = null;                                         // kurz nach dem Tippen: Symbol schon umgedreht zeigen
  const fernZeigen = () => {
    const k = S.karte, d = k && k.laeuft ? k.kartendaten : null, bereit = !!(d && d.uri);
    const spielt = gewollt && Date.now() - gewollt.zeit < 3000 ? gewollt.wert : k && k.wiedergabe === 'spielt';
    w.querySelectorAll('[data-fern]').forEach(b => { b.disabled = !bereit; });
    const p = $('[data-fern=play]', w), sym = spielt ? 'pause' : 'play';
    if (p.dataset.sym !== sym) { p.innerHTML = symbol(sym); p.dataset.sym = sym; p.setAttribute('aria-label', spielt ? 'Pause' : 'Play'); }
    $('#fernhinweis', w).textContent = !k || !k.laeuft ? '' : !d ? 'Ohne Karte im Fach gibt es nichts zu steuern.'
      : !d.uri ? 'Diese Karte hat noch keine Playlist.' : '';
  };
  abo(signal, 'karte', fernZeigen);

  // Eigene Dateien: welcher Titel läuft, und auf Tippen alle Titel zum Auswählen (Wunsch Jan 22.12.2026)
  let offen = false, liste = null, listeSig = null, holt = null;    // liste: {k, anzahl, titel}
  const titelZeichnen = l => {
    const ol = $('#tliste', w), da = liste && liste.k === l.kennung ? liste.titel : null;
    ol.classList.toggle('versteckt', !offen);
    $('#laeuftknopf', w).setAttribute('aria-expanded', offen);
    if (!offen) { listeSig = null; return; }
    const sig = JSON.stringify([l.stueck_kennung, da]);
    if (sig === listeSig) return;                               // nur bei Titelwechsel neu (Scrollstelle bleibt)
    const frisch = listeSig === null || !ol.querySelector('[data-titel]'); listeSig = sig;
    const oben = ol.scrollTop;
    ol.innerHTML = !da ? '<li class="leise">Lade …</li>' : da.map(t => { const an = t.kennung === l.stueck_kennung;
      return `<li class="${an ? 'an' : ''}"><button data-titel="${esc(t.kennung)}" ${an ? 'aria-current="true"' : ''}><b>${esc(t.name)}</b><span class="leise klein">${t.dauer_ms ? dauer(t.dauer_ms) : ''}</span></button></li>`; }).join('');
    const an = ol.querySelector('li.an');
    ol.scrollTop = frisch && an ? an.offsetTop - ol.clientHeight / 2 + an.offsetHeight / 2 : oben;
  };
  const titelHolen = async l => {
    if (holt === l.kennung) return;
    holt = l.kennung;
    try {
      const r = await fetch('/api/medien/titel?k=' + encodeURIComponent(l.kennung), {cache: 'no-store'}), d = await r.json();
      if (d.ok) liste = {k: l.kennung, titel: d.liste};
    } catch (e) { /* Aussetzer: beim nächsten Takt */ }
    holt = null;
    if (!signal.aborted) laeuftZeigen();
  };
  const laeuftZeigen = () => {
    const k = S.karte, l = k && k.laeuft && k.lokal && k.lokal.stueck ? k.lokal : null;
    $('#laeuft', w).classList.toggle('versteckt', !l);
    if (!l) { if (!k || !k.lokal) { offen = false; listeSig = null; } return; }    // zwischen zwei Titeln offen lassen
    const spielt = k.wiedergabe === 'spielt';
    $('#lnr', w).textContent = `${spielt ? 'Läuft gerade' : 'Pause'} · Titel ${l.nr} von ${l.anzahl}`;
    $('#lname', w).textContent = l.stueck;
    $('#lstelle', w).textContent = dauer(l.stelle_s * 1000) + (l.dauer_s ? ` von ${dauer(l.dauer_s * 1000)}` : '');
    titelZeichnen(l);
    if (offen && !(liste && liste.k === l.kennung)) titelHolen(l);
  };
  abo(signal, 'karte', laeuftZeigen);

  // Knöpfe: Fernbedienung, Box-Aktionen und Timer
  w.addEventListener('click', async e => {
    if (e.target.closest('#laeuftknopf')) {
      offen = !offen; if (offen) liste = null;                  // beim Öffnen immer frisch holen
      laeuftZeigen(); return;
    }
    const tw = e.target.closest('[data-titel]');
    if (tw && S.karte && S.karte.lokal) {
      await fern(`titel:${S.karte.lokal.kennung}:${tw.dataset.titel}`, true);
      setTimeout(karteLaden, 400);
      return;
    }
    const f = e.target.closest('[data-fern]');
    if (f) {
      const befehl = f.dataset.fern;
      if (befehl === 'play') { gewollt = {wert: !(S.karte && S.karte.wiedergabe === 'spielt'), zeit: Date.now()}; fernZeigen(); }
      const erg = await fern(befehl, befehl === 'play');
      if (!erg.ok) gewollt = null;
      fernZeigen(); setTimeout(karteLaden, 600);
      return;
    }
    const b = e.target.closest('[data-was]');
    if (b) { boxAktion(b.dataset.was); return; }
    const t = e.target.closest('[data-min]');
    if (t) { melden(await sicher('/api/timer/starten', {minuten: +t.dataset.min})); zustandLaden(); return; }
    if (e.target.closest('#tstopp')) { melden(await sicher('/api/timer/abbrechen', {})); zustandLaden(); }
  }, {signal});

  // Lautstärke
  const regler = $('#lregler', w);
  let benutzt = 0, gezeigt = false;                           // gezeigt: Regler hat schon den Wert der Box
  regler.addEventListener('input', e => { benutzt = Date.now(); $('#lzahl', w).textContent = e.target.value + NB + '%'; }, {signal});
  regler.addEventListener('change', async e => {
    benutzt = Date.now();
    const erg = await sicher('/api/lautstaerke', {prozent: +e.target.value});
    if (!erg.ok) { melden(erg); return; }
    e.target.value = erg.prozent; $('#lzahl', w).textContent = erg.prozent + NB + '%';
    if (erg.begrenzt) toast(`Lauter geht es nicht: Die Höchstlautstärke ist ${erg.prozent}${NB}%.`);
  }, {signal});

  abo(signal, 'zustand', () => {
    const z = S.zustand; if (!z) return;
    const l = z.lautstaerke;
    if (l.prozent == null) {
      regler.disabled = true; gezeigt = false; $('#lzahl', w).textContent = '–';
      $('#ltext', w).textContent = l.ausgaben[l.aktiv].eingerichtet ? 'Der Lautstärkeregler der Box antwortet nicht.' : 'Dieser Ausgang ist noch nicht eingerichtet.';
    } else {
      regler.disabled = false; regler.max = Math.max(l.max, 5);
      if (!gezeigt || (Date.now() - benutzt > 2500 && Date.now() - bedient.zeit > 800)) {
        regler.value = l.prozent; $('#lzahl', w).textContent = l.prozent + NB + '%'; gezeigt = true;
      }
      $('#ltext', w).textContent = `${l.name} · höchstens ${l.max}${NB}%` + (l.max < l.max_ausgang ? ' (gerade Ruhezeit)' : '');
    }

    // Timer
    const t = z.zeiten.timer;
    $('#tknoepfe', w).classList.toggle('versteckt', !!t); $('#taktiv', w).classList.toggle('versteckt', !t);
    if (t) $('#trest', w).textContent = t.rest_s > 60 ? `Die Musik endet in ${Math.ceil(t.rest_s / 60)} Min.` : 'Die Musik endet gleich.';

    // Zustand: alles gut oder was zu tun ist
    const x = zustandTexte(z), probleme = [];
    if (x.musik.art !== 'gut') probleme.push([x.musik.art, 'Musik: ' + x.musik.wert + (x.musik.klein ? ' (' + x.musik.klein + ')' : '')]);
    if (x.akku.art === 'rot') probleme.push(['rot', 'Der Akku ist fast leer. Bitte Netzteil anschließen.']);
    else if (x.akku.art === 'warn' && !x.akku.laedt && x.akku.prozent != null) probleme.push(['warn', 'Der Akku wird leer (' + x.akku.wert + ').']);
    if (x.wlan.art === 'rot') probleme.push([z.player.quelle === 'lokal' ? 'warn' : 'rot', 'Die Box hat kein WLAN. Spotify-Karten spielen erst wieder mit WLAN, '
      + 'Karten mit Dateien auf der Box spielen trotzdem.']);
    else if (x.wlan.art === 'warn') probleme.push(['warn', 'Das WLAN ist schwach. Die Box näher an den Router stellen.']);
    if (x.strom.art === 'rot') probleme.push(['rot', 'Die Stromversorgung ist zu schwach. Bitte Netzteil und Kabel prüfen.']);
    const ampel = probleme.length
      ? probleme.map(p => `<div class="ampel ${p[0] === 'rot' ? 'rot' : 'warn'}">${symbol('hilfe')}<span>${esc(p[1])}</span></div>`).join('')
      : `<div class="ampel">${symbol('haken')}<span>Alles in Ordnung</span></div>`;
    if ($('#ampel', w).dataset.sig !== ampel) { $('#ampel', w).innerHTML = ampel; $('#ampel', w).dataset.sig = ampel; }
    const mini = (name, sym, v) => `<div class="mini"><span class="leise">${symbol(sym)} ${name}</span><b><span class="punkt ${v.art}"></span>${esc(v.wert)}</b></div>`;
    $('#minis', w).innerHTML = mini('Akku', 'akku', x.akku) + mini('Musik', 'musik', x.musik) + mini('WLAN', 'wlan', x.wlan);
    // Hängt die Musik, steht "Musik neu starten" im Vordergrund
    $('#musikneu', w).classList.toggle('haupt', x.musik.art !== 'gut');
  });
}
