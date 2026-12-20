// Einstellungen: Menü und Unterseiten (Zeiten, Lautstärke & Klang, Tasten & Touch, Etiketten, Software-Update, Zustand).
import {$, NB, S, abo, boxAktion, datum, einstLaden, einstSpeichern, esc, fehlerText, fern, frage, holen, ZEITLIMIT, kartenLaden, melden, sicher, symbol, toast, zustandLaden, zustandTexte} from './kern.js';
import {equalizer} from './klang.js';

const QUELLE = {aufnahme: 'Aufnahme', sprache: 'Sprachausgabe', ton: 'nur Töne'};
const AUSGAENGE = [['kopfhoerer', 'Kopfhörer (Klinke)'], ['lautsprecher', 'Lautsprecher']];
const proz = v => v + NB + '%';
/** Wert rechts neben einem Regler mitführen. */
function regler(w, id, text = v => v) { const r = $('#' + id, w), a = $('#' + id + 'w', w); const f = () => { a.textContent = text(r.value); }; r.addEventListener('input', f); f(); return f; }

// ------------------------------------------------------------ Menü

const MENUE = [
  ['zeiten', 'zeiten', 'Zeiten', 'Ruhezeit, Sparzustand und Auto-Aus'],
  ['ton', 'ton', 'Lautstärke & Klang', 'Höchst- und Startlautstärke, Equalizer, Ansagen'],
  ['tasten', 'bedienung', 'Tasten & Touch', 'Touch-Felder, Drehknopf, Ein-Taste, Kopfhörer'],
  ['etiketten', 'etikett', 'Etiketten', 'Größe und Ränder, Testbogen'],
  ['speicher', 'musik', 'Speicher', 'Eigene Dateien auf der Box, freier Platz'],
  ['wlan', 'wlan', 'WLAN', 'Gespeicherte WLANs, Hotel- oder Ferien-WLAN eintragen'],
  ['software', 'neu', 'Software-Update', 'Neue Fassung einspielen oder zurück'],
  ['zustand', 'akku', 'Zustand der Box', 'Akku, WLAN, Temperatur, Speicher'],
];

export function menue(w, signal) {
  w.innerHTML = `<h1>Einstellungen</h1>
    <nav class="k menue" aria-label="Einstellungen">${MENUE.map(([pfad, sym, name, text]) =>
      `<a href="#/einstellungen/${pfad}">${symbol(sym)}<span class="mt"><b>${esc(name)}</b><span class="leise klein" id="m-${pfad}">${esc(text)}</span></span>${symbol('rechts', 'pfeil')}</a>`).join('')}</nav>`;
  einstLaden(); zustandLaden();
  const setze = (pfad, text) => { const e = $('#m-' + pfad, w); if (e && text) e.textContent = text; };
  abo(signal, 'zustand', () => {                                                // aktueller Stand gleich im Menü
    const z = S.zustand; if (!z) return;
    const r = z.zeiten.ruhezeit, a = z.zeiten.auto_aus;
    setze('zeiten', `Ruhezeit ${r.an ? r.von + '–' + r.bis : 'aus'} · Auto-Sparen ${a.an ? 'nach ' + a.minuten + ' Min' : 'aus'}`);
    const l = z.lautstaerke;
    if (l && l.max != null) setze('ton', `${l.name}: höchstens ${l.max}${NB}%`);
    if (z.version && z.version.datum) setze('software', 'Stand ' + datum(z.version.datum));
    const t = zustandTexte(z);
    setze('zustand', `Akku ${t.akku.wert} · WLAN ${t.wlan.wert} · Musik ${t.musik.wert}`);
    if (z.wlan && z.wlan.name) setze('wlan', 'Verbunden mit ' + z.wlan.name);
  });
  abo(signal, 'einst', () => {
    const e = S.einst && S.einst.etikett;
    if (e) setze('etiketten', e.format === 'einschub' ? `Cover 60 × 60 mm zum Einschieben (${e.papier === '10x15' ? '10 × 15-Abzug' : 'A4, zu Hause'})`
      : `Sticker ${String(e.groesse_mm).replace('.', ',')} × ${String(e.groesse_mm).replace('.', ',')} mm, Ecken ${String(e.ecke_mm).replace('.', ',')} mm`);
  });
}

// ------------------------------------------------------------ Zeiten: Ruhezeit, Sparzustand

export function zeiten(w, signal) {
  w.innerHTML = `
    <h1>Zeiten</h1>
    <p class="leise">Ruhezeit und Sparzustand. Änderungen gelten sofort. Den Schlummer-Timer gibt es auf der Startseite.</p>
    <section class="k"><label class="zeile"><span><span class="wert">Ruhezeit</span><br><span class="leise klein" id="rtext">–</span></span>
        <input type="checkbox" class="schalter" id="ran" aria-label="Ruhezeit"></label>
      <p class="leise klein" style="margin-top:0">Zum Beispiel nachts: Dann spielt die Box leiser oder gar nicht.</p>
      <div id="raktiv" class="versteckt"><div class="hinweis" id="rhinweis"></div><button class="btn" id="rknopf"></button></div>
      <div id="rdetails" class="trenner"><b>Ruhezeit einstellen</b>
        <label class="zeile"><span>Von</span><input type="time" id="rvon" style="width:auto"></label>
        <label class="zeile"><span>Bis</span><input type="time" id="rbis" style="width:auto"></label>
        <label class="zeile"><span>Dann</span><select id="rmodus"><option value="leiser">leiser spielen</option><option value="aus">keine Musik</option></select></label>
        <div id="rleisewahl" class="grenze"><div class="kopfzeile"><span>Höchstens</span><b id="rleisew"></b></div>
          <input type="range" id="rleise" min="5" max="100" step="5" aria-label="Höchstlautstärke in der Ruhezeit"></div>
        <p class="leise klein" id="ruhr"></p>
        <button class="btn haupt" id="rspeichern">Speichern</button></div></section>
    <section class="k"><label class="zeile"><span><span class="wert">Automatisch in den Sparzustand</span><br><span class="leise klein" id="atext">–</span></span>
        <input type="checkbox" class="schalter" id="aan" aria-label="Automatisch in den Sparzustand"></label>
      <label class="zeile"><span>Sparzustand nach</span><select id="amin"><option value="10">10 Min</option><option value="20">20 Min</option>
        <option value="30">30 Min</option><option value="60">60 Min</option><option value="120">2 Std</option></select></label>
      <label class="zeile"><span>Im Sparzustand ganz aus nach</span><select id="smin"><option value="2">2 Std</option><option value="6">6 Std</option>
        <option value="12">12 Std</option><option value="24">24 Std</option></select></label>
      <p class="leise klein" style="margin-bottom:0">Wenn so lange keine Musik läuft, geht die Box in den Sparzustand: WLAN aus, diese Seite nicht erreichbar, nur die Ein-Taste wacht und weckt sofort (mit Startton). Dasselbe passiert, wenn man die Ein-Taste 2 Sekunden hält. Nach der unteren Zeit schaltet sie sich dort ganz aus; 10 Sekunden halten schaltet sofort ganz aus. Solange diese Seite geöffnet ist, bleibt sie an.</p></section>`;
  einstLaden();

  let geaendert = false;                                       // im Formular verstellt, noch nicht gespeichert: nicht überschreiben
  $('#rdetails', w).addEventListener('input', () => { geaendert = true; }, {signal, capture: true});
  const modus = () => $('#rleisewahl', w).classList.toggle('versteckt', $('#rmodus', w).value !== 'leiser');
  $('#rmodus', w).addEventListener('change', modus, {signal});
  $('#rleise', w).addEventListener('input', e => { $('#rleisew', w).textContent = e.target.value + NB + '%'; }, {signal});
  const speichern = async (teil, ziel) => { const e = await einstSpeichern(teil); if (!e.ok) melden(e); else if (ziel) toast('Gespeichert.'); zustandLaden(); return e; };
  $('#ran', w).addEventListener('change', e => speichern({ruhezeit: {an: e.target.checked}}), {signal});
  $('#aan', w).addEventListener('change', e => speichern({auto_aus: {an: e.target.checked}}), {signal});
  $('#amin', w).addEventListener('change', e => speichern({auto_aus: {minuten: +e.target.value}}), {signal});
  $('#smin', w).addEventListener('change', e => speichern({sparzustand: {aus_nach_h: +e.target.value}}), {signal});
  $('#rspeichern', w).addEventListener('click', async () => {
    const e = await speichern({ruhezeit: {von: $('#rvon', w).value, bis: $('#rbis', w).value, modus: $('#rmodus', w).value, leise_max: +$('#rleise', w).value}}, true);
    if (e.ok) geaendert = false;                              // bei Fehler: Eingaben stehen lassen
  }, {signal});
  $('#rknopf', w).addEventListener('click', async e => {
    melden(await sicher('/api/ruhezeit/' + (e.currentTarget.dataset.aktion === 'aussetzen' ? 'aussetzen' : 'wieder'), {})); zustandLaden();
  }, {signal});

  abo(signal, 'einst', () => {
    const r = S.einst && S.einst.ruhezeit; if (!r || geaendert) return;
    $('#rvon', w).value = r.von; $('#rbis', w).value = r.bis; $('#rmodus', w).value = r.modus;
    $('#rleise', w).value = r.leise_max; $('#rleisew', w).textContent = r.leise_max + NB + '%'; modus();
  });
  abo(signal, 'zustand', () => {
    const t = S.zustand && S.zustand.zeiten; if (!t) return;
    const r = t.ruhezeit, a = t.auto_aus, sp = t.sparzustand || {aus_nach_h: 6}, aktiv = document.activeElement;
    if (aktiv !== $('#ran', w)) $('#ran', w).checked = r.an;
    $('#rtext', w).textContent = !r.an ? 'aus' : `${r.von} bis ${r.bis} Uhr · ` + (r.modus === 'leiser' ? `leiser, höchstens ${r.leise_max}${NB}%` : 'keine Musik');
    $('#raktiv', w).classList.toggle('versteckt', !(r.aktiv || r.ausgesetzt));
    if (r.aktiv) { $('#rhinweis', w).textContent = `Jetzt ist Ruhezeit (bis ${r.bis} Uhr).`; $('#rknopf', w).textContent = 'Für heute aussetzen'; }
    else if (r.ausgesetzt) { $('#rhinweis', w).textContent = `Die Ruhezeit ist bis ${r.bis} Uhr ausgesetzt.`; $('#rknopf', w).textContent = 'Ruhezeit wieder einschalten'; }
    $('#rknopf', w).dataset.aktion = r.aktiv ? 'aussetzen' : 'wieder';
    $('#ruhr', w).textContent = `Uhrzeit der Box: ${t.box.uhrzeit} (${t.box.zone})`;
    if (aktiv !== $('#aan', w)) $('#aan', w).checked = a.an;
    if (aktiv !== $('#amin', w)) {
      if (![...$('#amin', w).options].some(o => +o.value === a.minuten)) $('#amin', w).add(new Option(a.minuten + ' Min', a.minuten));
      $('#amin', w).value = a.minuten;
    }
    if (aktiv !== $('#smin', w)) {
      if (![...$('#smin', w).options].some(o => +o.value === sp.aus_nach_h)) $('#smin', w).add(new Option(sp.aus_nach_h + ' Std', sp.aus_nach_h));
      $('#smin', w).value = sp.aus_nach_h;
    }
    $('#atext', w).textContent = a.an ? `Sparzustand nach ${a.minuten} Min ohne Musik, ganz aus nach ${sp.aus_nach_h} Std` : 'aus (die Ein-Taste geht trotzdem)';
  });
}

// ------------------------------------------------------------ Lautstärke & Klang: Grenzen, Equalizer, Ansagen

export function ton(w, signal) {
  w.innerHTML = `
    <h1>Lautstärke &amp; Klang</h1><p class="leise">Höchst- und Startlautstärke, Klang und die Ansagen der Box.</p>
    <section class="k"><h2>Lautstärke-Grenzen</h2>
      <p class="leise klein" style="margin-top:0">Die Höchstlautstärke schützt die Ohren. Die Startlautstärke gilt beim Einschalten und ist nie höher als die Höchstlautstärke.</p>
      ${AUSGAENGE.map(([a, name]) => `<div class="trenner"><b>${name}</b>
        <div class="leise klein versteckt" id="g-${a}-hinweis">Noch nicht angeschlossen. Die Werte gelten, sobald er läuft.</div>
        <div class="grenze"><div class="kopfzeile"><span>Höchstlautstärke</span><b id="g-${a}-maxw"></b></div><input type="range" id="g-${a}-max" min="5" max="100" step="5"></div>
        <div class="grenze"><div class="kopfzeile"><span>Beim Einschalten</span><b id="g-${a}-startw"></b></div><input type="range" id="g-${a}-start" min="5" max="100" step="5"></div></div>`).join('')}
      <button class="btn haupt" id="gspeichern" style="margin-top:14px;width:100%">Speichern</button></section>
    <section class="k"><h2>Klang (Equalizer)</h2><div id="klang"></div></section>
    <section class="k"><h2>Ansagen anhören</h2>
      <p class="leise klein" style="margin-top:0">Aufnahme = eigene Datei in software/ansagen, Sprachausgabe = vom Pi gesprochen (Ersatz, bis es eine Aufnahme gibt).</p>
      <div id="aliste">wird geladen …</div></section>`;
  einstLaden();
  equalizer($('#klang', w), signal);

  let geaendert = false;
  const anzeigen = a => {
    const max = $(`#g-${a}-max`, w), start = $(`#g-${a}-start`, w);
    if (+start.value > +max.value) start.value = max.value;                      // Start nie über dem Maximum
    $(`#g-${a}-maxw`, w).textContent = proz(max.value); $(`#g-${a}-startw`, w).textContent = proz(start.value);
  };
  AUSGAENGE.forEach(([a]) => ['max', 'start'].forEach(x => $(`#g-${a}-${x}`, w).addEventListener('input', () => { geaendert = true; anzeigen(a); }, {signal})));
  abo(signal, 'einst', () => {
    if (!S.einst) return;
    AUSGAENGE.forEach(([a]) => {
      $(`#g-${a}-hinweis`, w).classList.toggle('versteckt', !!S.ausgaenge[a]);
      if (geaendert) return;
      $(`#g-${a}-max`, w).value = S.einst.lautstaerke[a].max; $(`#g-${a}-start`, w).value = S.einst.lautstaerke[a].start; anzeigen(a);
    });
  });
  $('#gspeichern', w).addEventListener('click', async () => {
    const l = {}; AUSGAENGE.forEach(([a]) => { l[a] = {max: +$(`#g-${a}-max`, w).value, start: +$(`#g-${a}-start`, w).value}; });
    const erg = await einstSpeichern({lautstaerke: l});
    if (erg.ok) geaendert = false;
    melden(erg, 'Gespeichert.'); if (erg.ok) zustandLaden();
  }, {signal});

  holen('/api/ansagen').then(a => {
    $('#aliste', w).innerHTML = a.ansagen.map(x => `<div class="ansage"><button class="btn" data-name="${esc(x.name)}" aria-label="Anhören: ${esc(x.text)}">▶</button>
      <span>${esc(x.text)}<br><span class="q">${QUELLE[x.quelle] || x.quelle} · ${esc(x.name)}</span></span></div>`).join('');
  }).catch(x => { $('#aliste', w).textContent = fehlerText(x); });
  $('#aliste', w).addEventListener('click', async e => { const b = e.target.closest('[data-name]'); if (b) melden(await sicher('/api/ansage', {name: b.dataset.name})); }, {signal});
}

// ------------------------------------------------------------ Tasten & Touch: live ansehen, prüfen, einstellen

const FELDER = [['zurueck', '⏮', 'zurück'], ['play', '⏯', 'Play'], ['vor', '⏭', 'vor'], ['schlaf', '☾', 'Mond']];

export function tasten(w, signal) {
  w.innerHTML = `
    <h1>Tasten &amp; Touch</h1><p class="leise">Touch-Felder, Drehknopf, Ein-Taste und Kopfhörer-Erkennung: live ansehen und einstellen. Alles, was die Tasten können, geht auch auf der Startseite unter „Musik“ und „Box“.</p>
    <section class="k"><h2>Live</h2>
      <div class="felder">${FELDER.map(([f, s, n]) => `<div class="feld" id="f-${f}"><div class="s">${s}</div><div class="nr" id="fn-${f}">${n}</div></div>`).join('')}</div>
      <div class="raster">
        <div><div class="leise klein">Drehknopf</div><div class="wert" id="bdreh">–</div></div>
        <div><div class="leise klein">Ein-Taste</div><div class="wert" id="btaste">–</div></div>
        <div><div class="leise klein">Kopfhörer</div><div class="wert" id="bklinke">–</div></div>
        <div><div class="leise klein">Touch-Chip</div><div class="wert" id="btouch">–</div></div></div>
      <div id="bhinweis"></div></section>
    <section class="k"><details id="belegdetails" style="margin-top:0"><summary>Was die Tasten können</summary>
      <p class="leise klein">Orange = nur durch Halten erreichbar (Doppelbelegung). Die Zeiten kommen direkt von der Box.</p>
      <div id="belegliste">wird geladen …</div><div id="beleghinweise" class="leise klein" style="margin-top:8px"></div></details></section>
    <section class="k" id="bdetails"><h2>Prüfen und einstellen</h2>
      <p class="leise klein">Abstand zur Grundlinie je Feld (Strich = Schwelle). Berühren muss deutlich über den Strich gehen, ohne Berührung deutlich darunter bleiben.</p>
      <div id="bdeltas">${FELDER.map(([f, s, n]) => `<div class="delta"><span>${s} ${n}</span><div class="spur"><div id="d-${f}"></div><i id="s-${f}"></i></div><b id="dw-${f}">–</b></div>`).join('')}</div>
      <div class="grenze"><div class="kopfzeile"><span>Touch-Schwelle <small class="leise">(kleiner = empfindlicher)</small></span><b id="bschwellew"></b></div><input type="range" id="bschwelle" min="2" max="30" step="1"></div>
      <div class="trenner"><b>Drehknopf</b>
        <div class="grenze"><div class="kopfzeile"><span>Je Raste</span><b id="bschrittw"></b></div><input type="range" id="bschritt" min="1" max="10" step="1"></div>
        <label class="zeile"><span>Drehrichtung umkehren<br><span class="leise klein">falls rechts herum leiser wird</span></span><input type="checkbox" class="schalter" id="bumkehren"></label></div>
      <div class="trenner"><b>Klick</b> <span class="leise klein">(zurück, Play, vor – nicht Mond, nicht Ein-Taste)</span>
        <div class="grenze"><div class="kopfzeile"><span>Lautstärke <small class="leise">(0 = aus)</small></span><b id="bklickw"></b></div><input type="range" id="bklick" min="0" max="60" step="1"></div></div>
      <div class="trenner"><b>Ein-Taste</b>
        <label class="zeile"><span>Töne beim Halten<br><span class="leise klein">drei Spieluhr-Töne, bei 2 s ein Gong (loslassen = Sparzustand), danach Ticken bis „ganz aus“ bei 10 s</span></span><input type="checkbox" class="schalter" id="bhaltetoene"></label></div>
      <div class="trenner"><b>Kopfhörer</b>
        <label class="zeile"><span>Kopfhörer erkennen<br><span class="leise klein">aus: immer Lautsprecher</span></span><input type="checkbox" class="schalter" id="bkerkennung"></label>
        <label class="zeile"><span>Stecker steckt bei Pegel<br><span class="leise klein" id="bpegel">P26: –</span></span><select id="bkpolung"><option value="hoch">hoch</option><option value="tief">tief</option></select></label></div>
      <div class="trenner"><b>Felder</b> <span class="leise klein">(welche Elektrode des Touch-Chips)</span>
        <div id="bzuordnung">${FELDER.map(([f, s, n]) => `<label class="zeile"><span>${s} ${n}</span><select id="z-${f}">${[0, 1, 2, 3].map(i => `<option value="${i}">E${i}</option>`).join('')}</select></label>`).join('')}</div></div>
      <button class="btn haupt" id="bspeichern" style="margin-top:14px;width:100%">Speichern</button></section>`;
  einstLaden();
  const setze = (id, html, klasse) => { $('#' + id, w).innerHTML = (klasse ? `<span class="punkt ${klasse}"></span>` : '') + html; };
  const form = $('#bdetails', w);
  let geaendert = false;
  regler(w, 'bschwelle'); regler(w, 'bschritt', proz); regler(w, 'bklick', proz);

  function anzeigen(b) {
    if (!b || !b.laeuft) {
      FELDER.forEach(([f]) => { $('#f-' + f, w).className = 'feld aus'; });
      ['bdreh', 'btaste', 'bklinke', 'btouch'].forEach(id => setze(id, '–'));
      $('#bhinweis', w).innerHTML = '<div class="hinweis">Keine Angaben vom Player (läuft er?).</div>';
      return;
    }
    const t = b.touch, zu = S.einst && S.einst.bedienung ? S.einst.bedienung.felder : null;
    FELDER.forEach(([f]) => {
      $('#f-' + f, w).className = 'feld' + (!t.ok ? ' aus' : t.beruehrt.includes(f) ? ' an' : '');
      if (zu) $('#fn-' + f, w).textContent = 'E' + zu[f];
    });
    setze('btouch', t.ok ? 'bereit' + (t.zu_kurz ? `<br><small>${t.zu_kurz}× Rauschen ignoriert</small>` : '') : 'Fehler', t.ok ? 'gut' : 'rot');
    const d = b.drehknopf;
    if (!d.art) setze('bdreh', 'nicht gefunden', 'rot');
    else setze('bdreh', `${d.schritte} <small>Rasten<br>${d.letzter ? 'zuletzt ' + (d.letzter > 0 ? '+1' : '−1') : ''}${d.art === 'kernel' ? '' : ' · ohne Kernel-Treiber'}</small>`, d.art === 'kernel' ? 'gut' : 'warn');
    if (!b.taste.bekannt) setze('btaste', 'unbekannt', 'warn');
    else setze('btaste', b.taste.gedrueckt ? 'gedrückt' : 'los', b.taste.gedrueckt ? 'an' : 'gut');
    const k = b.klinke;
    setze('bklinke', (k.eingesteckt ? 'eingesteckt' : 'nein') + (k.umstellung ? '<br><small>schaltet um …</small>'
      : `<br><small>${k.ausgang === 'kopfhoerer' ? 'Ton über Kopfhörer' : k.ausgang === 'lautsprecher' ? 'Ton über Lautsprecher' : ''}</small>`), k.fehler ? 'warn' : k.eingesteckt ? 'an' : 'gut');
    $('#bpegel', w).textContent = 'P26 gerade: ' + (k.pegel == null ? '–' : k.pegel ? 'hoch' : 'tief');
    const h = [];
    if (!t.ok && t.fehler) h.push('Touch-Chip: ' + t.fehler);
    if (k.fehler) h.push('Kopfhörer: ' + k.fehler);
    if (!b.gpio) h.push('GPIO nicht lesbar: Ein-Taste und Kopfhörer-Erkennung aus.');
    $('#bhinweis', w).innerHTML = h.map(x => `<div class="hinweis fehler">${esc(x)}</div>`).join('');
    if (t.roh) {
      const schwelle = S.einst ? S.einst.bedienung.touch_schwelle : 8, skala = Math.max(40, schwelle * 3);
      FELDER.forEach(([f], i) => {
        const e = zu ? zu[f] : i, r = t.roh[e]; if (!r) return;
        const delta = Math.max(0, r[2]);
        $('#d-' + f, w).style.width = Math.min(100, delta / skala * 100) + '%';
        $('#d-' + f, w).style.background = delta >= schwelle ? 'var(--orange)' : 'var(--gut)';
        $('#s-' + f, w).style.left = Math.min(100, schwelle / skala * 100) + '%';
        $('#dw-' + f, w).textContent = r[2];
      });
    }
  }
  // Seite offen: Werte schnell und mit Rohwerten (der Player liest den Touch-Chip dann genauer)
  let laeuftLive = false;
  async function live() {
    if (laeuftLive) return;
    laeuftLive = true;
    try {
      while (!signal.aborted && document.visibilityState === 'visible') {
        try { anzeigen(await holen('/api/bedienung', ZEITLIMIT.karte)); } catch (e) { /* weiter */ }
        await new Promise(r => setTimeout(r, 300));
      }
    } finally { laeuftLive = false; }
  }
  live();
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') live(); }, {signal});
  form.addEventListener('input', () => { geaendert = true; }, {signal, capture: true});
  form.addEventListener('change', () => { geaendert = true; }, {signal, capture: true});
  abo(signal, 'einst', () => {
    if (!S.einst || geaendert) return;
    const b = S.einst.bedienung;
    $('#bschwelle', w).value = b.touch_schwelle; $('#bschritt', w).value = b.drehknopf_schritt;
    $('#bumkehren', w).checked = b.drehknopf_umkehren; $('#bkerkennung', w).checked = b.kopfhoerer_erkennung; $('#bkpolung', w).value = b.klinke_eingesteckt_bei;
    $('#bklick', w).value = b.klick === undefined ? 30 : b.klick;
    $('#bhaltetoene', w).checked = b.haltetoene !== false;
    FELDER.forEach(([f]) => { $('#z-' + f, w).value = b.felder[f]; });
    ['bschwelle', 'bschritt', 'bklick'].forEach(id => $('#' + id, w).dispatchEvent(new Event('input')));
    geaendert = false;                                                           // das Füllen selbst zählt nicht als Änderung
  });
  $('#bspeichern', w).addEventListener('click', async () => {
    const felder = {}; FELDER.forEach(([f]) => { felder[f] = +$('#z-' + f, w).value; });
    const s = +$('#bschwelle', w).value;
    const erg = await einstSpeichern({bedienung: {touch_schwelle: s, touch_loslassen: Math.max(1, Math.floor(s / 2)), drehknopf_schritt: +$('#bschritt', w).value,
      drehknopf_umkehren: $('#bumkehren', w).checked, kopfhoerer_erkennung: $('#bkerkennung', w).checked, klinke_eingesteckt_bei: $('#bkpolung', w).value, felder, klick: +$('#bklick', w).value,
      haltetoene: $('#bhaltetoene', w).checked}});
    if (erg.ok) geaendert = false;
    melden(erg, 'Gespeichert.');
  }, {signal});

  $('#belegdetails', w).addEventListener('toggle', async e => {
    if (!e.target.open) return;
    try {
      const b = await holen('/api/belegung');
      $('#belegliste', w).innerHTML = b.elemente.map(el => {
        const n = el.gesten.filter(x => x.doppelt).length;
        return `<div class="beleg"><div class="bk"><span class="s">${el.symbol}</span><b>${esc(el.name)}</b>${n ? `<span class="marke">${el.gesten.length} Funktionen</span>` : ''}</div>
          <div class="ort">${esc(el.ort)}${el.klick ? ' · klickt' : ''}</div>
          ${el.gesten.map(x => `<div class="geste${x.doppelt ? ' doppelt' : ''}"><span class="wie">${esc(x.wie)}</span><span>${esc(x.was)}</span></div>`).join('')}</div>`;
      }).join('');
      $('#beleghinweise', w).innerHTML = '<b>Schutz gegen Fehlbedienung</b><br>' + b.hinweise.map(esc).join('<br>');
    } catch (x) { $('#belegliste', w).textContent = fehlerText(x); }
  }, {signal});
}

// ------------------------------------------------------------ Etiketten

const E_FELDER = [['groesse_mm', 'Größe des Etiketts', 20, 80, 1, 'mm'], ['weiss_mm', 'Weißer Rand ums Cover', 0, 3, 0.5, 'mm'],
                  ['ecke_mm', 'Rundung der Ecken', 0, 12, 0.5, 'mm'], ['rand_mm', 'Abstand zum Bogenrand', 0, 20, 1, 'mm'], ['abstand_mm', 'Abstand zwischen Etiketten', 0, 20, 1, 'mm']];
const mm = v => String(v).replace('.', ',') + NB + 'mm';

export function etiketten(w, signal) {
  w.innerHTML = `
    <h1>Etiketten</h1><p class="leise">Wie die Cover für die Karten gedruckt werden.</p>
    <section class="k"><h2>Format</h2><div id="bildhinweis"></div>
      <label class="wahl"><input type="radio" name="eformat" value="einschub"> <span><b>Cover zum Einschieben</b> – Karte mit Schiebeplatte. 60 × 60 mm, ausschneiden.</span></label>
      <div id="papierwahl" style="margin-left:30px"><label class="wahl"><input type="radio" name="epapier" value="a4"> <span>A4-Blatt, Druck zu Hause (12 Cover, PDF)</span></label>
        <label class="wahl"><input type="radio" name="epapier" value="10x15"> <span>10 × 15-Fotoabzug am Automaten (2 Cover)</span></label></div>
      <label class="wahl"><input type="radio" name="eformat" value="sticker"> <span><b>Freiform-Sticker</b> – alte Karte zum Bekleben. Bogen 90 × 140 mm, Layout unten.</span></label></section>
    <section class="k" id="stickerlayout"><h2>Layout der Sticker</h2>
      ${E_FELDER.map(([k, name, lo, hi, st]) => `<div class="grenze"><div class="kopfzeile"><span>${name}</span><b id="e-${k}w"></b></div><input type="range" id="e-${k}" min="${lo}" max="${hi}" step="${st}"></div>`).join('')}
      <p class="leise klein" id="eplaetze"></p>
      <div class="reihe"><button class="btn haupt" id="espeichern">Speichern</button><button class="btn" id="estandard">Auf Standard (40 × 40 mm)</button></div></section>
    <section class="k"><h2>Testbogen</h2>
      <p class="leise klein" style="margin-top:0">Ein Bogen mit Messskala im eingestellten Format. Nur nötig, wenn du nachmessen willst, wie genau der Foto-Automat druckt.</p>
      <a class="btn haupt" id="tlink" href="/etikett/testbogen.png?laden=1" download>${symbol('laden')} Testbogen laden</a>
      <details><summary>Vorschau</summary><img id="testbild" alt="Testbogen" style="max-width:100%;max-height:420px;display:block;margin:8px auto" hidden></details></section>`;
  einstLaden(); kartenLaden();
  let geaendert = false;
  E_FELDER.forEach(([k, , , , , ]) => $('#e-' + k, w).addEventListener('input', () => { geaendert = true; zeigen(); }, {signal}));
  const format = () => (w.querySelector('input[name=eformat]:checked') || {}).value || 'einschub';
  const werte = () => Object.assign(Object.fromEntries(E_FELDER.map(([k]) => [k, +$('#e-' + k, w).value])), {format: format()});
  const papier = () => (w.querySelector('input[name=epapier]:checked') || {}).value || 'a4';
  w.querySelectorAll('input[name=epapier]').forEach(r => r.addEventListener('change', async () => {
    const erg = await einstSpeichern({etikett: {papier: papier()}});
    if (erg.ok) kartenLaden();
    melden(erg, papier() === 'a4' ? 'A4-Bogen eingestellt.' : '10 × 15-Abzug eingestellt.');
  }, {signal}));
  w.querySelectorAll('input[name=eformat]').forEach(r => r.addEventListener('change', async () => {
    $('#stickerlayout', w).hidden = format() !== 'sticker';
    $('#papierwahl', w).hidden = format() !== 'einschub';
    const erg = await einstSpeichern({etikett: {format: format()}});
    if (erg.ok) kartenLaden();
    melden(erg, format() === 'einschub' ? 'Cover zum Einschieben eingestellt.' : 'Freiform-Sticker eingestellt.');
  }, {signal}));
  function zeigen() {
    E_FELDER.forEach(([k]) => { $('#e-' + k + 'w', w).textContent = mm($('#e-' + k, w).value); });
    const e = werte(), b = 90, h = 140;
    const sp = Math.floor((b - 2 * e.rand_mm + e.abstand_mm + 1e-9) / (e.groesse_mm + e.abstand_mm)), ze = Math.floor((h - 2 * e.rand_mm + e.abstand_mm + 1e-9) / (e.groesse_mm + e.abstand_mm));
    $('#eplaetze', w).innerHTML = sp >= 1 && ze >= 1 ? `Auf einen Bogen passen <b>${sp * ze} Etiketten</b> (${sp} × ${ze}).` : '<span style="color:var(--rot)">So groß passt kein Etikett auf den Bogen.</span>';
  }
  abo(signal, 'einst', () => {
    if (!S.einst || geaendert) return;
    E_FELDER.forEach(([k]) => { $('#e-' + k, w).value = S.einst.etikett[k]; }); zeigen();
    const f = S.einst.etikett.format || 'sticker';
    w.querySelectorAll('input[name=eformat]').forEach(r => { r.checked = r.value === f; });
    $('#stickerlayout', w).hidden = f !== 'sticker';
    $('#papierwahl', w).hidden = f !== 'einschub';
    const p = S.einst.etikett.papier || 'a4';
    w.querySelectorAll('input[name=epapier]').forEach(r => { r.checked = r.value === p; });
    $('#tlink', w).href = '/etikett/testbogen.' + (f === 'einschub' ? 'pdf' : 'png') + '?laden=1';
  });
  abo(signal, 'karten', () => {
    const e = S.karten && S.karten.etikett;
    $('#bildhinweis', w).innerHTML = e && !e.verfuegbar ? '<div class="hinweis warn">Auf der Box fehlt das Bildprogramm (Pillow). Einmal am Pi <b>sh ~/peppa-box/software/dienst_einrichten.sh</b> ausführen.</div>' : '';
  }, false);
  $('#espeichern', w).addEventListener('click', async () => {
    const erg = await einstSpeichern({etikett: werte()});
    if (erg.ok) { geaendert = false; kartenLaden(); }
    melden(erg, 'Gespeichert.');
  }, {signal});
  $('#estandard', w).addEventListener('click', async () => {
    const erg = await einstSpeichern({etikett: {format: 'sticker', groesse_mm: 40, rand_mm: 3, abstand_mm: 4, weiss_mm: 0.5, ecke_mm: 3}});
    if (erg.ok) { geaendert = false; kartenLaden(); }
    melden(erg, 'Auf Standard gesetzt.');
  }, {signal});
  w.addEventListener('toggle', e => {
    const b = $('#testbild', w);
    if (e.target.tagName === 'DETAILS' && e.target.open && !b.src) { b.hidden = false; b.src = '/etikett/testbogen.png?vorschau=1&t=' + Date.now(); b.onerror = () => { b.hidden = true; }; }
  }, {signal, capture: true});
}

// ------------------------------------------------------------ Software-Update

export function software(w, signal) {
  w.innerHTML = `
    <h1>Software-Update</h1><p class="leise">Neue Fassungen der Box-Software einspielen oder zur vorherigen zurück.</p>
    <section class="k"><div class="leise klein">Installiert</div><div class="wert" id="vtext">–</div><div class="leise klein" id="vdatum"></div><div id="uergebnis"></div>
      <div class="stapel" style="margin-top:12px"><button class="btn haupt" id="bpruefen">Nach Updates suchen</button>
        <button class="btn haupt versteckt" id="bupdate">Jetzt aktualisieren</button><button class="btn versteckt" id="bzurueck">Zurück zur vorherigen Version</button></div>
      <div class="leise klein" id="probelauf" style="margin-top:10px"></div></section>`;
  zustandLaden();
  abo(signal, 'zustand', () => {
    const z = S.zustand; if (!z) return;
    const v = z.version;
    if (v.fehler) { $('#vtext', w).textContent = 'Version unbekannt'; $('#vdatum', w).textContent = v.fehler; }
    else { $('#vtext', w).textContent = v.text; $('#vdatum', w).textContent = `Stand ${datum(v.datum)} · ${v.kurz}`; }
    $('#bzurueck', w).classList.toggle('versteckt', !v.vorherige);
    $('#probelauf', w).textContent = z.probelauf ? 'Probelauf: Befehle werden nicht ausgeführt.' : '';
  });
  $('#bpruefen', w).addEventListener('click', async e => {
    const b = e.currentTarget, erg = $('#uergebnis', w);
    b.disabled = true; b.textContent = 'Suche …';
    const r = await sicher('/api/update/pruefen');
    erg.innerHTML = '';
    if (!r.ok) erg.innerHTML = `<div class="hinweis fehler">${esc(r.meldung)}</div>`;
    else if (!r.neu.length) erg.innerHTML = '<div class="hinweis gut">Die Box ist auf dem neuesten Stand.</div>';
    else erg.innerHTML = `<div class="hinweis">${r.neu.length === 1 ? '1 neue Änderung:' : r.neu.length + ' neue Änderungen:'}<ul class="neu">${r.neu.map(n => `<li>${esc(n.text)}</li>`).join('')}</ul></div>`;
    const neu = r.ok && r.neu.length > 0;
    $('#bupdate', w).classList.toggle('versteckt', !neu);
    b.classList.toggle('versteckt', neu);                                         // nur ein Hauptknopf
    b.disabled = false; b.textContent = 'Nach Updates suchen';
  }, {signal});
  $('#bupdate', w).addEventListener('click', async () => {
    const e = await boxAktion('update');
    if (e && e.ok) { $('#bupdate', w).classList.add('versteckt'); $('#bpruefen', w).classList.remove('versteckt'); }
  }, {signal});
  $('#bzurueck', w).addEventListener('click', () => boxAktion('zurueck'), {signal});
}

// ------------------------------------------------------------ Zustand der Box

export function zustand(w, signal) {
  w.innerHTML = `
    <h1>Zustand der Box</h1><p class="leise">Akku, Musik, WLAN und Technik im Einzelnen.</p>
    <section class="k"><h2>Akku</h2>
      <div class="kopfzeile" style="margin-bottom:12px"><div class="wert" id="aproz">–</div><div style="flex:1"><div class="balken"><div id="abalken" style="width:0"></div></div></div></div>
      <div class="leise klein" id="atext"></div>
      <button class="btn klein hell" id="aansagen" style="margin-top:12px">${symbol('ton')} An der Box ansagen</button></section>
    <section class="k"><h2>Alles im Überblick</h2><div class="raster" id="werte"></div></section>`;
  zustandLaden();
  abo(signal, 'zustand', () => {
    const z = S.zustand; if (!z) return;
    const t = zustandTexte(z), a = t.akku;
    $('#aproz', w).textContent = a.wert; $('#abalken', w).style.width = (a.prozent != null ? a.prozent : a.laedt ? 100 : 0) + '%';
    $('#abalken', w).style.background = a.art === 'rot' ? 'var(--rot)' : a.art === 'warn' ? '#d9981f' : 'var(--gut)';
    $('#atext', w).textContent = a.klein;
    const z1 = (name, x) => `<div><div class="leise klein">${name}</div><div class="wert">${x.art ? `<span class="punkt ${x.art}"></span>` : ''}${esc(x.wert)}${x.klein ? ` <small>${esc(x.klein)}</small>` : ''}</div></div>`;
    $('#werte', w).innerHTML = z1('Musik', t.musik) + z1('WLAN', t.wlan) + z1('Temperatur', t.temp || {wert: '–'}) + z1('Speicher frei', t.platte) + z1('Stromversorgung', t.strom) + z1('Läuft seit', t.laufzeit);
  });
  $('#aansagen', w).addEventListener('click', () => fern('akku'), {signal});
}

// ------------------------------------------------------------ WLAN: gespeicherte WLANs, neues eintragen, wechseln

const WECHSEL = {laeuft: 'wechselt gerade', ok: 'Wechsel geklappt', zurueck: 'ging nicht, zurück ins vorige WLAN', fehler: 'ging nicht'};
const balken = s => `<span style="opacity:${s >= 70 ? 1 : s >= 45 ? .75 : s >= 20 ? .5 : .3}">${symbol('wlan')}</span>`;

export function wlan(w, signal) {
  w.innerHTML = `
    <h1>WLAN</h1>
    <p class="leise">Mit welchen WLANs sich die Box verbinden darf. Unterwegs: Handy-Hotspot an, Box verbindet sich, dann hier das Hotel- oder Ferien-WLAN eintragen.</p>
    <section class="k"><h2>Gespeicherte WLANs</h2><div id="wliste" class="wlanliste"><p class="leise">Lädt …</p></div>
      <div id="wwechsel"></div></section>
    <section class="k"><h2>Neues WLAN eintragen</h2>
      <button class="btn hell" id="wsuchen">${symbol('wlan')} WLANs in der Nähe suchen</button>
      <div id="wnetze" class="wlanliste" style="margin-top:8px"></div>
      <label class="leise klein" for="wssid" style="display:block;margin-top:12px">Name des WLANs (genau so geschrieben)</label>
      <input type="text" id="wssid" maxlength="32" autocomplete="off" autocapitalize="off" spellcheck="false">
      <label class="leise klein" for="wpw" style="display:block;margin-top:10px">Passwort (leer lassen bei einem offenen WLAN)</label>
      <div style="display:flex;gap:8px;align-items:center"><input type="password" id="wpw" maxlength="63" autocomplete="off" autocapitalize="off" spellcheck="false" style="flex:1;min-width:0">
        <button class="btn klein" id="wzeigen" type="button" style="flex:none">Zeigen</button></div>
      <label class="zeile" style="margin-top:10px"><span>Gleich damit verbinden</span><input type="checkbox" class="schalter" id="wjetzt" checked></label>
      <button class="btn haupt" id="wspeichern" style="margin-top:8px">Speichern</button>
      <p class="leise klein">Klappt die Verbindung nicht innerhalb von etwa 45 Sekunden, geht die Box von selbst ins vorige WLAN zurück.
        WLANs mit Anmeldeseite (oft in Hotels: Zimmernummer, Name, „Akzeptieren“) gehen nicht, dafür bleibt der Handy-Hotspot.</p></section>`;
  let daten = null;
  const zeigeWechsel = x => {
    const e = $('#wwechsel', w);
    if (!x) { e.innerHTML = ''; return; }
    const art = x.zustand === 'ok' ? 'gut' : x.zustand === 'laeuft' ? '' : 'fehler';
    e.innerHTML = `<div class="hinweis ${art}" style="margin-top:10px">Letzter Wechsel zu „${esc(x.ssid)}“: ${esc(WECHSEL[x.zustand] || x.zustand)}.</div>`;
  };
  const zeichnen = () => {
    const l = $('#wliste', w);
    if (!daten.ok) { l.innerHTML = `<div class="hinweis fehler">${esc(daten.meldung)}</div>`; return; }
    const zeilen = daten.wlans.map(e => {
      const marken = [e.verbunden ? '<span class="marke gut">verbunden</span>' : '',
        e.heim ? '<span class="marke">Heim-WLAN</span>' : e.prioritaet === 5 ? '<span class="marke">Hotspot</span>' : '',
        e.offen ? '<span class="marke warn">offen</span>' : ''].join(' ');
      return `<div class="wlanzeile"><span class="mt"><b>${esc(e.ssid)}</b><span>${marken}</span></span><span class="reihe">
        ${e.verbunden ? '' : `<button class="btn klein" data-verbinden="${esc(e.kennung)}">Verbinden</button>`}
        ${e.heim || e.verbunden ? '' : `<button class="btn klein gefahr" data-loeschen="${esc(e.kennung)}" aria-label="${esc(e.ssid)} löschen">Löschen</button>`}</span></div>`;
    });
    if (daten.fremd_verbunden) zeilen.unshift(`<div class="wlanzeile"><span class="mt"><b>${esc(daten.fremd_verbunden)}</b><span><span class="marke gut">verbunden</span> <span class="leise klein">(von früher, hier nicht änderbar)</span></span></span></div>`);
    l.innerHTML = zeilen.join('') || '<p class="leise">Noch keine WLANs gespeichert.</p>';
    zeigeWechsel(daten.wechsel);
  };
  const laden = async () => {
    try { daten = await holen('/api/wlan'); } catch (e) { daten = {ok: false, meldung: fehlerText(e)}; }
    if (!signal.aborted) zeichnen();
  };
  const nachWechsel = r => {
    if (!r.ok || !r.wechsel) { melden(r); laden(); return; }
    laden().then(() => zeigeWechsel({zustand: 'laeuft', ssid: r.ssid}));
    frage({titel: `Die Box wechselt zu „${r.ssid}“`, ok: 'Verstanden', abbrechen: 'Schließen',
      text: `Das dauert bis zu ${r.frist_s} Sekunden. Klappt es nicht, geht sie ins vorige WLAN zurück. Diese Seite erreichst du danach nur, `
        + `wenn das Handy im selben WLAN ist wie die Box: also jetzt mit dem Handy ebenfalls in „${r.ssid}“ gehen und die Seite neu öffnen `
        + '(peppabox.local). Manche Hotel-WLANs lassen Geräte untereinander nicht sprechen; die Musik läuft dann trotzdem.'});
    let n = 0;                                                                   // so lange nachsehen, bis die Box wieder antwortet
    const nachsehen = async () => {
      if (signal.aborted || n++ > 30) return;
      try { const d = await holen('/api/wlan', 4000); daten = d; zeichnen(); if (d.wechsel && d.wechsel.zustand !== 'laeuft') return; } catch (e) { /* noch im Wechsel */ }
      setTimeout(nachsehen, 5000);
    };
    setTimeout(nachsehen, 5000);
  };
  $('#wliste', w).addEventListener('click', async e => {
    const b = e.target.closest('button'); if (!b) return;
    const eintrag = daten.wlans.find(x => x.kennung === (b.dataset.verbinden || b.dataset.loeschen)); if (!eintrag) return;
    if (b.dataset.loeschen) {
      if (!await frage({titel: `„${eintrag.ssid}“ löschen?`, text: 'Die Box verbindet sich dann nicht mehr von selbst mit diesem WLAN.', ok: 'Löschen', art: 'gefahr'})) return;
      b.disabled = true; const r = await sicher('/api/wlan/entfernen', {kennung: eintrag.kennung}); melden(r); laden();
    } else {
      if (!await frage({titel: `Mit „${eintrag.ssid}“ verbinden?`, text: 'Die Box verlässt dafür das jetzige WLAN. Klappt es nicht, kommt sie zurück.', ok: 'Verbinden'})) return;
      b.disabled = true; nachWechsel(await sicher('/api/wlan/verbinden', {kennung: eintrag.kennung}));
    }
  }, {signal});
  $('#wsuchen', w).addEventListener('click', async e => {
    const b = e.currentTarget, ziel = $('#wnetze', w);
    b.disabled = true; ziel.innerHTML = '<p class="leise">Suche … (dauert ein paar Sekunden)</p>';
    const r = await sicher('/api/wlan/suchen');
    b.disabled = false;
    if (!r.ok) { ziel.innerHTML = `<div class="hinweis fehler">${esc(r.meldung)}</div>`; return; }
    const bekannt = new Set((daten && daten.wlans || []).map(x => x.ssid));
    ziel.innerHTML = r.netze.length ? r.netze.map(n => `<button class="netz" type="button" data-ssid="${esc(n.ssid)}"><span aria-hidden="true">${balken(n.signal)}</span>
        <span class="mt">${esc(n.ssid)}${bekannt.has(n.ssid) ? ' <span class="marke gut">gespeichert</span>' : ''}${n.offen ? ' <span class="marke warn">offen</span>' : ''}${n.wpa3 ? ' <span class="leise klein">(nur WPA3, klappt evtl. nicht)</span>' : ''}</span>
        <span class="leise klein">${n.signal}${NB}%</span></button>`).join('')
      : '<p class="leise">Keine WLANs gefunden.</p>';
  }, {signal});
  $('#wnetze', w).addEventListener('click', e => {
    const b = e.target.closest('button.netz'); if (!b) return;
    $('#wssid', w).value = b.dataset.ssid; $('#wpw', w).value = ''; $('#wpw', w).focus();
  }, {signal});
  $('#wzeigen', w).addEventListener('click', e => {
    const f = $('#wpw', w), an = f.type === 'password'; f.type = an ? 'text' : 'password'; e.currentTarget.textContent = an ? 'Verbergen' : 'Zeigen';
  }, {signal});
  $('#wspeichern', w).addEventListener('click', async e => {
    const ssid = $('#wssid', w).value, pw = $('#wpw', w).value;
    if (!ssid.trim()) { toast('Bitte den Namen des WLANs eingeben.', 'fehler'); return; }
    if (pw && pw.length < 8) { toast('Das Passwort muss mindestens 8 Zeichen haben.', 'fehler'); return; }
    if (!pw && !await frage({titel: 'Offenes WLAN ohne Passwort?', text: 'Ohne Passwort speichern. Hat das WLAN doch eins, klappt die Verbindung nicht.', ok: 'Ohne Passwort speichern'})) return;
    const b = e.currentTarget; b.disabled = true;
    const r = await sicher('/api/wlan/hinzufuegen', {ssid, passwort: pw, verbinden: $('#wjetzt', w).checked});
    b.disabled = false;
    if (r.ok) { $('#wpw', w).value = ''; $('#wssid', w).value = ''; $('#wnetze', w).innerHTML = ''; }
    if (r.ok && r.wechsel) nachWechsel(r); else { melden(r); laden(); }
  }, {signal});
  laden();
}
