// Karten: Liste mit Covern, Etiketten (Cover 60 × 60 zum Einschieben oder Sticker) zum Herunterladen und der Assistent "Karte bespielen".
import {$, S, TYPEN, abo, bus, coverBild, esc, frage, hochladen, karteLaden, kartenLaden, melden, sicher, symbol, toast} from './kern.js';
import * as M from './medien.js';

const schl = uri => uri.split(':').slice(1).join('_');           // spotify:playlist:ABC -> playlist_ABC
const typName = t => TYPEN[t] || 'Spotify';
const NBS = '\u00a0';
let vorbelegt = null;                                              // Link, mit dem der Assistent beginnt ("Karte neu bespielen")

/** Bild für das Cover vor dem Hochladen verkleinern (Handyfotos sind groß; die Box nimmt höchstens 8 MB). */
async function verkleinern(datei) {
  try {
    const bmp = await createImageBitmap(datei);
    const f = Math.min(1, 1200 / Math.max(bmp.width, bmp.height));
    const c = document.createElement('canvas');
    c.width = Math.round(bmp.width * f); c.height = Math.round(bmp.height * f);
    c.getContext('2d').drawImage(bmp, 0, 0, c.width, c.height);
    return await new Promise(r => c.toBlob(b => r(b || datei), 'image/jpeg', 0.9));
  } catch (e) { return datei; }
}
/** Dialog: Quadrat über das Bild schieben (Screenshots und Fotos sind selten quadratisch). Gibt ein JPEG-Blob zurück
 *  oder null bei Abbrechen. Ist das Bild schon (fast) quadratisch, wird es ohne Dialog übernommen. */
async function ausschnittWaehlen(datei) {
  let bmp;
  try { bmp = await createImageBitmap(datei); } catch (e) { return datei; }       // nicht lesbar: die Box meldet es verständlich
  const bw = bmp.width, bh = bmp.height;
  if (Math.abs(bw - bh) / Math.max(bw, bh) < 0.03) return datei;
  return new Promise(fertig => {
    const d = document.createElement('dialog');
    d.className = 'blatt';
    d.innerHTML = `<h3>Ausschnitt wählen</h3>
      <p class="leise klein" style="margin-top:0">Schiebe das Quadrat über das Cover. Mit dem Regler wird es größer oder kleiner.</p>
      <div class="zuschnitt"><canvas></canvas><div class="rahmen" role="img" aria-label="Ausschnitt"></div></div>
      <label class="klein leise" for="zs-g">Größe</label><input type="range" id="zs-g" min="8" max="100" value="100">
      <div class="reihe" style="margin-top:12px"><button class="btn" value="nein">Abbrechen</button><button class="btn haupt" value="ja">Übernehmen</button></div>`;
    const cv = d.querySelector('canvas'), box = d.querySelector('.zuschnitt'), rahmen = d.querySelector('.rahmen'), regler = d.querySelector('#zs-g');
    const f0 = Math.min(1, 900 / Math.max(bw, bh));
    cv.width = Math.round(bw * f0); cv.height = Math.round(bh * f0);
    cv.getContext('2d').drawImage(bmp, 0, 0, cv.width, cv.height);
    let s = Math.min(bw, bh), x = (bw - s) / 2, y = (bh - s) / 2;                    // Quadrat in Bildpunkten
    const klemmen = () => { s = Math.max(16, Math.min(s, bw, bh)); x = Math.max(0, Math.min(x, bw - s)); y = Math.max(0, Math.min(y, bh - s)); };
    const zeichnen = () => {
      klemmen();
      Object.assign(rahmen.style, {left: x / bw * 100 + '%', top: y / bh * 100 + '%', width: s / bw * 100 + '%', height: s / bh * 100 + '%'});
    };
    let griff = null;
    const px = () => box.getBoundingClientRect().width / bw;                          // Bildschirmpixel je Bildpunkt
    rahmen.addEventListener('pointerdown', e => { griff = {px: e.clientX, py: e.clientY, x, y}; rahmen.setPointerCapture(e.pointerId); e.preventDefault(); });
    rahmen.addEventListener('pointermove', e => { if (!griff) return; x = griff.x + (e.clientX - griff.px) / px(); y = griff.y + (e.clientY - griff.py) / px(); zeichnen(); });
    rahmen.addEventListener('pointerup', () => { griff = null; });
    rahmen.addEventListener('pointercancel', () => { griff = null; });
    box.addEventListener('pointerdown', e => {                                        // Tippen neben das Quadrat: dorthin setzen
      if (e.target !== cv) return;
      const r = box.getBoundingClientRect();
      x = (e.clientX - r.left) / px() - s / 2; y = (e.clientY - r.top) / px() - s / 2; zeichnen();
    });
    regler.addEventListener('input', () => {
      const mx = x + s / 2, my = y + s / 2;
      s = Math.min(bw, bh) * regler.value / 100; x = mx - s / 2; y = my - s / 2; zeichnen();
    });
    let antwort = false;
    d.addEventListener('click', e => { const b = e.target.closest('button'); if (b) { antwort = b.value === 'ja'; d.close(); } });
    d.addEventListener('close', async () => {
      let ergebnis = null;
      if (antwort) {
        const g = Math.min(1200, Math.round(s)), c = document.createElement('canvas');
        c.width = c.height = g;
        c.getContext('2d').drawImage(bmp, x, y, s, s, 0, 0, g, g);
        ergebnis = await new Promise(r => c.toBlob(r, 'image/jpeg', 0.92));
      }
      d.remove(); fertig(ergebnis);
    });
    document.body.appendChild(d);
    d.showModal();
    zeichnen();
  });
}
export async function coverHochladen(datei, schluessel) { return bildHochladen(datei, schluessel); }
async function bildHochladen(datei, schluessel) {
  const ausschnitt = await ausschnittWaehlen(datei);
  if (!ausschnitt) return {ok: null, abgebrochen: true};
  const klein = await verkleinern(ausschnitt);
  if (klein.size > 8_000_000) return {ok: false, meldung: 'Das Bild ist zu groß (höchstens 8 MB).'};
  return hochladen('/api/cover/hochladen?s=' + encodeURIComponent(schluessel), klein);
}

// ------------------------------------------------------------ Liste

function kachel(k, imFach) {
  const marken = [
    imFach ? '<span class="marke">Im Fach</span>' : '',
    k.vorrat ? '<span class="marke vorrat" title="Etikett ohne Karte. Die Karte dazu bespielst du später.">Vorrat, noch keine Karte</span>' : '',
    k.gedruckt ? '<span class="marke gut">Etikett gedruckt</span>' : '<span class="marke warn">Etikett offen</span>',
    k.auf_karte === false ? '<span class="marke" title="Der Link steht nicht auf der Karte, sondern nur in dieser Box.">nur in dieser Box</span>' : '',
    boxMarke(k),
  ].join('');
  return `<button class="kachel ${imFach ? 'imfach' : ''} ${k.vorrat ? 'vorrat' : ''}" data-uid="${esc(k.uid)}">${coverBild(k.cover, '', k.titel)}
    <div class="t">${esc(k.titel)}</div><div class="marken">${marken}</div></button>`;
}

/** Kennzeichnung: spielt die Karte ohne Internet (Dateien auf der Box)? */
function boxMarke(k) {
  if (k.vorrat || k.quelle === 'spotify' || !k.quelle) return '';
  const z = k.box ? k.box.zustand : 'leer';
  if (z === 'bereit') return `<span class="marke gut" title="Spielt Dateien von der Box, auch ohne Internet.">${k.quelle === 'beides' ? 'Spotify + Box' : 'Auf der Box'}</span>`;
  if (z === 'in_arbeit') return '<span class="marke warn">Dateien in Arbeit</span>';
  return `<span class="marke warn">${k.quelle === 'box' ? 'Dateien fehlen' : 'Dateien unbrauchbar'}</span>`;
}

function etikettbox(e, liste) {
  if (!e) return '';
  if (!e.verfuegbar) {
    return `<h2>Etiketten (${e.groesse_mm} × ${e.groesse_mm} mm)</h2><div class="hinweis warn">Für die Etiketten fehlt auf der Box das Bildprogramm.
      Einmal am Pi eingeben: <b>sh ~/peppa-box/software/dienst_einrichten.sh</b></div>`;
  }
  if (!liste.length) return `<h2>Etiketten (${e.groesse_mm} × ${e.groesse_mm} mm)</h2><p class="leise" style="margin:0">Sobald du eine Karte bespielt hast, kannst du hier das Etikett dazu herunterladen.</p>`;
  const n = e.plaetze || 1, boegen = Math.max(1, Math.ceil(e.offen / n));
  const rest = e.offen % n;                                                       // Etiketten auf dem letzten Bogen
  const nachUid = new Map(liste.map(k => [k.uid, k]));
  const alle = (e.offene || e.naechster_bogen || []).map(u => nachUid.get(u)).filter(Boolean);
  const slides = Array.from({length: boegen}, (_, i) => alle.slice(i * n, (i + 1) * n)).filter(b => b.length).map((b, i, arr) => {
    const url = '/etikett/bogen.' + (e.format === 'einschub' ? 'pdf' : 'png') + '?laden=1&s=' + b.map(k => k.schluessel).join(',');
    const uids = liste.filter(k => b.some(x => x.uri === k.uri)).map(k => k.uid);   // alle Karten dieser Playlisten
    return `<div class="bogenseite" data-nr="${i}" data-s="${b.map(k => k.schluessel).join(',')}">
      <div class="bogenkopf"><b>${arr.length > 1 ? `Bogen ${i + 1} von ${arr.length}` : 'Bogen'}</b> <span class="leise klein">${b.length} ${b.length === 1 ? 'Etikett' : 'Etiketten'}</span></div>
      <div class="bogenbild"><img class="etikettvorschau" alt="" data-quelle="${esc(url.replace('?laden=1&', '?vorschau=1&').replace('/bogen.pdf', '/bogen.png'))}" style="width:auto;max-height:200px;background:none"></div>
      <div class="reihe"><a class="btn haupt" href="${esc(url)}" download>${symbol('laden')} Bogen laden</a>
        <button class="btn gedruckt" data-uids="${uids.join(',')}">${symbol('haken')} Bogen als gedruckt markieren</button></div></div>`;
  });
  const wischen = slides.length > 1
    ? `<div class="bogenpunkte">${slides.map((_, i) => `<button class="punkt" data-nr="${i}" aria-label="Bogen ${i + 1}"></button>`).join('')}</div>
       <p class="leise klein" style="text-align:center;margin:2px 0 8px">Nach links und rechts wischen, um die Bögen durchzusehen. Gedruckt markieren musst du nur, was du wirklich geklebt hast.</p>` : '';
  const tipp = rest > 0
    ? `<p class="leise klein"><b>Spartipp:</b> Auf einen Bogen passen ${e.plaetze} Etiketten. Mit ${e.plaetze - rest} weiteren Karten ${boegen > 1 ? 'ist auch der letzte Bogen' : 'ist er'} voll, dann lohnt sich der Druck am meisten.</p>` : '';
  return `<h2>Etiketten (${e.groesse_mm} × ${e.groesse_mm} mm)</h2>
    <p style="margin-top:0">${e.offen === 0 ? 'Alle Etiketten sind gedruckt.' : e.offen === 1 ? '<b>1 Etikett</b> ist noch nicht gedruckt.' : `<b>${e.offen} Etiketten</b> sind noch nicht gedruckt${boegen > 1 ? ` (${boegen} Bögen)` : ''}.`}</p>
    ${slides.length ? `<div class="bogenband">${slides.join('')}</div>${wischen}${tipp}` : ''}
    <details id="druckhilfe"><summary>So kommen die ${e.format === 'einschub' ? 'Cover in die Karten' : 'Etiketten auf die Karten'}</summary>
      ${e.format === 'einschub' && e.papier !== '10x15' ? `<ol class="schritte"><li><span><b>Bogen laden</b> (PDF, ein A4-Blatt mit bis zu 12 Covern).</span></li>
        <li><span>Zu Hause auf <b>A4</b> drucken, Größe <b>100 %</b> bzw. „Tatsächliche Größe“ – nicht „An Seite anpassen“. Am besten Fotopapier ab etwa 200 g/m², dünnes Papier liegt in der Karte wellig. Zur Kontrolle: Die Messlinie unten muss 50 mm lang sein.</span></li>`
      : e.format === 'einschub' ? `<ol class="schritte"><li><span><b>Bogen laden</b> und das Bild aufs Handy oder auf einen Stick legen. Ein Bogen ist ein normaler <b>10 × 15-Abzug</b> mit zwei Covern.</span></li>
        <li><span>Am Foto-Automaten im dm als <b>Abzug 10 × 15</b> drucken, ohne Ausschnitt oder Zoom zu ändern. Zur Kontrolle: Die Messlinie unten muss 50 mm lang sein.</span></li>` : ''}${e.format === 'einschub' ? `
        <li><span>Jedes Cover an der grauen Linie auf <b>60 × 60 mm</b> ausschneiden (59 bis 61 mm passt), in die Mulde der Schiebeplatte legen, Platte einschieben bis es klickt.</span></li>
        <li><span>Hier <b>Bogen als gedruckt markieren</b> tippen. Bleiben Cover übrig, erscheint danach der nächste Bogen.</span></li></ol>`
      : `<ol class="schritte"><li><span><b>Bogen laden</b> und das Bild aufs Handy oder auf einen Stick legen.</span></li>
        <li><span>Am Foto-Automaten im dm als <b>Freiform-Sticker</b> drucken. Die Etiketten sind schon freigestellt (runde Ecken, durchsichtiger Hintergrund), der Automat schneidet an der Kontur.</span></li>
        <li><span>Etiketten aufkleben und hier <b>Bogen als gedruckt markieren</b> tippen. Bleiben Etiketten übrig, erscheint danach der nächste Bogen.</span></li></ol>
      <p class="leise klein">Hinweis: Wie genau der Automat druckt und schneidet, hängt vom Gerät ab. Vor dem ersten großen Druck lohnt ein Testbogen (<a href="#/einstellungen/etiketten">Einstellungen → Etiketten</a>).</p>`}
      <img class="etikettvorschau" id="bogenbild" alt="" style="width:auto;max-height:260px;background:none" hidden></details>`;
}

let kFilter = 'alle';                                                             // Karten-Liste: alle | karten | vorrat
let bogenNr = 0;                                                                  // gemerkter Bogen, damit das Neuzeichnen nicht zurückspringt
function bandStart(w, signal) {
  const band = $('.bogenband', w); if (!band) return;
  const seiten = [...band.querySelectorAll('.bogenseite')];
  bogenNr = Math.min(bogenNr, seiten.length - 1);
  const punkte = () => w.querySelectorAll('.punkt').forEach((p, i) => p.classList.toggle('an', i === bogenNr));
  const laden = i => { const b = seiten[i] && seiten[i].querySelector('img[data-quelle]'); if (b && !b.src) { b.src = b.dataset.quelle + '&t=' + Date.now(); b.onerror = () => { b.hidden = true; }; } };
  band.scrollLeft = band.clientWidth * bogenNr;
  punkte(); laden(bogenNr); laden(bogenNr + 1);                                    // Pi rechnet: nur sichtbaren und nächsten Bogen laden
  let t; band.addEventListener('scroll', () => { clearTimeout(t); t = setTimeout(() => {
    bogenNr = Math.max(0, Math.min(seiten.length - 1, Math.round(band.scrollLeft / Math.max(1, band.clientWidth))));
    punkte(); laden(bogenNr); laden(bogenNr + 1); }, 80); }, {signal});
}

export function liste(w, signal) {
  w.innerHTML = `
    <h1>Karten</h1>
    <p class="leise">Alle Karten, die die Box kennt. Tippe eine Karte an für Etikett, Name und mehr.</p>
    <a class="btn haupt gross" href="#/karten/neu" style="margin-bottom:14px">${symbol('plus')} Neue Karte bespielen</a>
    <p class="leise klein" id="offlinezahl" style="margin:-6px 0 12px"></p>
    <section class="k" id="etikettbox"></section>
    <div id="raster"></div>
    <a class="k zeilenlink" href="#/einstellungen/etiketten">${symbol('etikett')}<span class="mt"><b>Etiketten einstellen</b><span class="leise klein">Größe, Ränder, Testbogen</span></span>${symbol('rechts', 'pfeil')}</a>`;
  kartenLaden();
  const takt = setInterval(() => { if (document.visibilityState === 'visible') kartenLaden(); }, 4000);
  signal.addEventListener('abort', () => clearInterval(takt));

  let zuletzt = null;
  const zeichnen = () => {
    const d = S.karten; if (!d) return;
    const kd = S.karte && S.karte.laeuft ? S.karte.kartendaten : null;
    const uid = kd ? kd.uid : null;
    const sig = JSON.stringify([d, uid, kFilter]);
    if (sig === zuletzt) return;
    zuletzt = sig;
    const offen = $('#druckhilfe', w) && $('#druckhilfe', w).open;
    $('#etikettbox', w).innerHTML = etikettbox(d.etikett, d.karten);
    bandStart(w, signal);
    if (offen && $('#druckhilfe', w)) $('#druckhilfe', w).open = true;
    const nOffline = d.karten.filter(k => k.offline).length;
    $('#offlinezahl', w).innerHTML = nOffline ? `${nOffline} ${nOffline === 1 ? 'Karte spielt' : 'Karten spielen'} auch ohne Internet (Dateien auf der Box). <a href="#/einstellungen/speicher">Speicher</a>` : '';
    const nVorrat = d.karten.filter(k => k.vorrat).length, nKarten = d.karten.length - nVorrat;
    if (!nVorrat) kFilter = 'alle';
    const sichtbar = d.karten.filter(k => kFilter === 'alle' || (kFilter === 'vorrat') === !!k.vorrat);
    const filter = nVorrat ? `<div class="filterzeile" role="group" aria-label="Anzeigen">${[['alle', 'Alle', d.karten.length], ['karten', 'Mit Karte', nKarten], ['vorrat', 'Vorrat', nVorrat]]
      .map(([f, t, n]) => `<button class="filter ${kFilter === f ? 'an' : ''}" data-filter="${f}" aria-pressed="${kFilter === f}">${t} (${n})</button>`).join('')}</div>` : '';
    $('#raster', w).innerHTML = d.karten.length
      ? `${filter}<div class="kachelraster">${sichtbar.map(k => kachel(k, k.uid === uid)).join('')}</div>`
      : `<div class="k leerzustand"><div class="fach">${symbol('karten')}</div><h2>Noch keine Karten</h2>
         <p class="leise">Lege eine Karte auf das Fach, damit die Box sie kennenlernt, oder bespiele gleich eine neue.</p></div>`;
  };
  abo(signal, 'karten', zeichnen); abo(signal, 'karte', zeichnen, false);

  w.addEventListener('click', async e => {
    const kk = e.target.closest('.kachel');
    if (kk) { detail(kk.dataset.uid, signal); return; }
    const fb = e.target.closest('.filter');
    if (fb) { kFilter = fb.dataset.filter; zuletzt = null; zeichnen(); return; }
    const punkt = e.target.closest('.punkt');
    if (punkt) { const band = $('.bogenband', w); if (band) band.scrollTo({left: band.clientWidth * +punkt.dataset.nr, behavior: 'smooth'}); return; }
    const gb = e.target.closest('.gedruckt');
    if (gb) {
      const uids = gb.dataset.uids.split(',');
      const erg = await sicher('/api/karten/gedruckt', {uids, wert: true});
      melden(erg, 'Bogen als gedruckt markiert.'); kartenLaden();
    }
  }, {signal});
  w.addEventListener('toggle', e => {                                            // Vorschau des Bogens erst beim Öffnen laden (Pi rechnet)
    if (e.target.id === 'druckhilfe' && e.target.open) { const b = $('#bogenbild', w); if (b && !b.src) { b.hidden = false; b.src = '/etikett/bogen.png?vorschau=1&t=' + Date.now(); b.onerror = () => { b.hidden = true; }; } }
  }, {signal, capture: true});
}

// ------------------------------------------------------------ Karte im Detail

function detail(uid, signal) {
  const finden = () => (S.karten && S.karten.karten.find(x => x.uid === uid)) || null;
  if (!finden()) return;
  const d = document.createElement('dialog');
  d.className = 'blatt';
  let t = Date.now();                                                           // Bild-Stand, damit Etikett und Cover neu geladen werden
  const fuellen = () => {
    const k = finden(); if (!k) { d.close(); return; }
    $('#d-bilder', d).innerHTML = `<div>${coverBild(k.cover ? k.cover + '&t=' + t : null, '', k.titel)}<div class="leise klein" style="text-align:center;margin-top:4px">Cover</div></div>
      <div><img class="etikettvorschau" src="${esc(k.etikett)}?t=${t}" alt="Etikett" onerror="this.remove()"><div class="leise klein" style="text-align:center">Etikett ${S.karten.etikett.groesse_mm} × ${S.karten.etikett.groesse_mm} mm</div></div>`;
    $('#d-etikett', d).href = k.etikett + '?laden=1';
    $('#d-titel', d).textContent = k.vorrat ? 'Etikett im Vorrat' : 'Karte';
    $('[data-a=neu]', d).lastChild.textContent = k.vorrat ? ' Karte dafür bespielen' : ' Karte neu bespielen';
    $('[data-a=weg]', d).lastChild.textContent = k.vorrat ? ' Aus dem Vorrat entfernen' : ' Aus der Liste entfernen';
    $('#d-gedruckt', d).checked = k.gedruckt;
    if (document.activeElement !== $('#d-name', d)) $('#d-name', d).value = k.titel;
    $('#d-box', d).innerHTML = k.vorrat ? '' : k.box
      ? `<a class="btn" href="#/karten/inhalt?k=${esc(k.box.id)}" data-a="box">${symbol('musik')} Dateien auf der Box (${k.box.titel_anzahl} Titel, ${esc((M.ZUSTAND[k.box.zustand] || ['', k.box.zustand])[1])})</a>`
      : k.quelle === 'spotify' ? `<label class="btn" for="d-dateien">${symbol('musik')} Auf die Box laden (für unterwegs)</label>
          <input type="file" id="d-dateien" multiple accept="${M.ANNEHMEN}" hidden>
          <p class="leise klein" style="margin:0">Hast du dieses Hörspiel oder Album als Dateien (z. B. von CD)? Dann spielt die Karte sie von der Box, auch ohne WLAN.</p>` : '';
    $('#d-info', d).innerHTML = `${esc(typName(k.typ))} · ${k.vorrat ? 'noch keine Karte' : 'Kartennummer ' + esc(k.uid)}${k.typ === 'lokal' ? '' : ` · <a href="${esc(k.link)}" target="_blank" rel="noopener">in Spotify öffnen</a>`}`
      + (k.vorrat ? '<br>Etikett drucken und auf eine leere Karte kleben. Danach „Karte dafür bespielen“ tippen und genau diese Karte auflegen. Das Etikett wird ihr dann von allein zugeordnet.' : '')
      + (k.auf_karte === false ? '<br>Der Link steht nicht auf der Karte, sondern nur in dieser Box. Die Karte spielt nur hier.' : '');
  };
  const neu = async () => { t = Date.now(); await kartenLaden(); fuellen(); };
  d.innerHTML = `
    <div class="kopfzeile"><h3 id="d-titel">Karte</h3><button class="btn klein" data-a="zu">${symbol('kreuz')} Schließen</button></div>
    <div class="nebeneinander" id="d-bilder"></div>
    <label class="klein leise" for="d-name">Name (steht auf dem Etikett)</label>
    <input type="text" id="d-name" maxlength="80" autocomplete="off">
    <p class="leise klein" id="d-info"></p>
    <div class="stapel">
      <a class="btn haupt" id="d-etikett" href="#" download>${symbol('laden')} Etikett laden</a>
      <label class="zeile" style="border:0;padding:4px 0"><span>Etikett ist gedruckt</span><input type="checkbox" class="schalter" id="d-gedruckt"></label>
      <button class="btn" data-a="cover">${symbol('neu')} Cover neu suchen</button>
      <label class="btn" for="d-bild">${symbol('bild')} Eigenes Bild wählen</label><input type="file" id="d-bild" accept="image/*" hidden>
      <div class="stapel" id="d-box"></div>
      <button class="btn" data-a="neu">${symbol('karten')} Karte neu bespielen</button>
      <button class="btn gefahr" data-a="weg">${symbol('papierkorb')} Aus der Liste entfernen</button>
    </div>`;
  const schliessen = () => d.close();
  d.addEventListener('click', async e => {
    if (e.target === d) return schliessen();
    const b = e.target.closest('[data-a]'); if (!b) return;
    const k = finden(); if (!k) return;
    const a = b.dataset.a;
    if (a === 'zu' || a === 'box') schliessen();
    if (a === 'cover') { b.disabled = true; melden(await sicher('/api/cover/neu', {uri: k.uri}), 'Cover aktualisiert.'); b.disabled = false; await neu(); }
    if (a === 'neu') { vorbelegt = k.link; schliessen(); location.hash = '#/karten/neu'; }
    if (a === 'weg') {
      if (await frage({titel: k.vorrat ? 'Aus dem Vorrat entfernen?' : 'Aus der Liste entfernen?', text: k.vorrat ? 'Das Etikett wird nicht mehr geführt. Du kannst es jederzeit neu anlegen.' : 'Die Karte selbst bleibt unverändert. Legst du sie wieder auf, erscheint sie wieder in der Liste.', ok: 'Entfernen', art: 'gefahr'})) {
        const dateien = !!k.box && await frage({titel: 'Dateien auch von der Box löschen?', text: `„${k.box.titel}“ liegt auf der Box (${k.box.titel_anzahl} Titel). Gelöscht wird nur, wenn keine andere Karte die Dateien benutzt.`, ok: 'Ja, löschen', abbrechen: 'Behalten', art: 'gefahr'});
        melden(await sicher('/api/karten/entfernen', {uid: k.uid, dateien})); schliessen(); kartenLaden();
      }
    }
  });
  $('#d-name', d).addEventListener('change', async e => {
    const k = finden(); if (!k) return;
    const erg = await sicher('/api/karten/umbenennen', {uid: k.uid, titel: e.target.value});
    melden(erg, 'Name gespeichert.'); await neu();
  });
  $('#d-name', d).addEventListener('keydown', e => { if (e.key === 'Enter') e.target.blur(); });
  $('#d-gedruckt', d).addEventListener('change', async e => {
    const k = finden(); if (!k) return;
    melden(await sicher('/api/karten/gedruckt', {uids: [k.uid], wert: e.target.checked}), 'Gespeichert.'); kartenLaden();
  });
  d.addEventListener('change', async e => {
    if (e.target.id !== 'd-dateien') return;
    const k = finden(), f = [...e.target.files]; e.target.value = '';
    if (!k || !f.length) return;
    const erg = await M.hochladen(f, {spotify: k.uri});
    if (!erg.ok) { melden(erg); return; }
    schliessen(); location.hash = '#/karten/inhalt?k=' + erg.inhalt;
  });
  $('#d-bild', d).addEventListener('change', async e => {
    const k = finden(), f = e.target.files[0]; e.target.value = '';
    if (!k || !f) return;
    const erg = await bildHochladen(f, k.schluessel);
    if (erg.abgebrochen) return;
    melden(erg, 'Eigenes Bild gespeichert.'); await neu();
  });
  d.addEventListener('close', () => { d.remove(); kartenLaden(); });
  signal.addEventListener('abort', () => { if (d.isConnected) d.close(); });
  document.body.appendChild(d);
  fuellen();
  d.showModal();
}

// ------------------------------------------------------------ Assistent: Karte bespielen

const STUFEN = ['Link einfügen', 'Karte auflegen', 'Fertig'], STUFEN_DATEIEN = ['Dateien wählen', 'Karte auflegen', 'Fertig'];
const STUFE_VON = {eingabe: 1, warten: 2, belegt: 2, andere: 2, fehler: 2, fertig: 3};

export function assistent(w, signal) {
  const W = {phase: 'eingabe', text: vorbelegt || '', info: null, fehler: null, suche: false, nr: 0, auftrag: null, start: 0, erg: null, danach: null, t: Date.now(),
             quelle: 'spotify', inhalt: null, box: null};
  vorbelegt = null;
  const boxLink = /^https?:\/\/[^/]+\/k\/([0-9a-f]{12})/i.exec(W.text);           // „Karte neu bespielen“ einer Box-Karte
  const vorInhalt = new URLSearchParams(location.hash.split('?')[1] || '').get('lokal') || (boxLink && boxLink[1].toLowerCase());
  if (vorInhalt) { W.quelle = 'dateien'; W.inhalt = vorInhalt; W.text = ''; }
  w.innerHTML = `<h1>Karte bespielen</h1><p class="leise">In drei Schritten bekommt eine Karte ihre Musik: eine Spotify-Playlist oder eigene Dateien. Cover und Etikett entstehen von allein.</p>
    <ol class="stufen" id="stufen"></ol><div id="b"></div>`;
  kartenLaden();

  const stufen = () => {
    $('#stufen', w).innerHTML = (W.quelle === 'dateien' ? STUFEN_DATEIEN : STUFEN).map((s, i) => `<li data-n="${i + 1}" class="${STUFE_VON[W.phase] === i + 1 ? 'jetzt' : STUFE_VON[W.phase] > i + 1 ? 'fertig' : ''}">${s}</li>`).join('');
  };
  const bekannt = uri => (S.karten && S.karten.karten || []).find(k => k.uri === uri) || null;   // Karte oder Vorrat zu dieser Playlist
  const etikettMoeglich = () => !S.karten || !S.karten.etikett || S.karten.etikett.verfuegbar;
  const zeigeEtikett = (uri, titel) => etikettMoeglich() && uri
    ? `<img class="etikettvorschau" src="/etikett/${esc(schl(uri))}.png?t=${W.t}" alt="Etikett: ${esc(titel || '')}" onerror="this.remove()">` : '';

  // ---- Schritt 1: Link einfügen, Cover wird von allein gesucht
  const quellwahl = () => `<div class="quellwahl" role="group" aria-label="Was soll die Karte spielen?">
      <button data-quelle="spotify" class="${W.quelle === 'spotify' ? 'an' : ''}" aria-pressed="${W.quelle === 'spotify'}">${symbol('link')} Spotify-Link<span>Playlist, Album, Hörbuch</span></button>
      <button data-quelle="dateien" class="${W.quelle === 'dateien' ? 'an' : ''}" aria-pressed="${W.quelle === 'dateien'}">${symbol('musik')} Eigene Dateien<span>vom Handy oder PC, spielt ohne Internet</span></button></div>`;
  const eingabeZeigen = () => {
    W.phase = 'eingabe'; stufen();
    if (W.quelle === 'dateien') { dateienZeigen(); return; }
    $('#b', w).innerHTML = quellwahl() + `<section class="k"><h2>Spotify-Link der Playlist</h2>
      <p class="leise klein" style="margin-top:0">In Spotify: Playlist öffnen → drei Punkte → <b>Teilen</b> → <b>Link kopieren</b>. Dann hier einfügen.</p>
      <textarea id="link" rows="2" placeholder="https://open.spotify.com/playlist/…" autocomplete="off" autocapitalize="off" autocorrect="off" spellcheck="false" aria-label="Spotify-Link"></textarea>
      <div class="reihe" style="margin-top:8px">${navigator.clipboard && navigator.clipboard.readText ? `<button class="btn" id="einfuegen">${symbol('einfuegen')} Aus Zwischenablage einfügen</button>` : ''}
        <button class="btn hell" id="leeren">Löschen</button></div>
      <div id="pruefung"></div></section>
      <button class="btn haupt gross" id="weiter" disabled>Weiter: Karte bespielen</button>
      <button class="btn gross" id="vorrat" disabled style="margin-top:8px">Nur Etikett in den Vorrat legen</button>
      <p class="leise klein" style="text-align:center;margin:6px 0 0">Für Etiketten auf Vorrat: Du druckst und klebst sie schon jetzt und bespielst die Karte später.</p>`;
    $('#link', w).value = W.text;
    pruefungZeigen();
  };
  const pruefungZeigen = () => {
    const p = $('#pruefung', w), weiter = $('#weiter', w); if (!p) return;
    const i = W.info;
    weiter.disabled = !(i && i.ok);
    const vb = $('#vorrat', w);
    if (vb) vb.disabled = !(i && i.ok) || !!bekannt(i.uri);
    if (W.suche) { p.innerHTML = `<div class="vorschau">${coverBild(null, 'suche')}<div class="leise">Suche Titel und Cover …</div></div>`; return; }
    if (W.fehler) { p.innerHTML = `<div class="hinweis fehler">${esc(W.fehler)}</div>`; return; }
    if (!i || !i.ok) { p.innerHTML = ''; return; }
    p.innerHTML = `<div class="vorschau">${coverBild(i.cover ? i.cover + '&t=' + W.t : null, '', i.titel || '')}
        <div><span class="marke">${esc(typName(i.typ))}</span><div class="titel" style="margin-top:6px">${esc(i.titel || 'Ohne Titel')}</div></div></div>
      ${i.hat_cover ? '' : `<div class="hinweis warn">${esc(i.meldung || 'Zu diesem Link wurde kein Cover gefunden.')} <br><b>So geht es trotzdem:</b> Mach in Spotify einen Screenshot vom Cover (am PC: Windows-Taste + Umschalt + S), klicke hier in die Seite und drücke <b>Strg + V</b>. Oder wähle unten ein Bild aus. Das Quadrat für das Etikett schiebst du danach zurecht. Ohne Bild bekommt das Etikett ein oranges Namensschild.</div>`}
      ${i.titel ? '' : `<div class="titelzeile" style="margin-top:10px"><label for="titelfeld"><b>Titel selbst eingeben</b> <span class="leise klein">(steht auf dem Etikett und in der Liste)</span></label>
        <div class="reihe"><input type="text" id="titelfeld" maxlength="80" placeholder="z. B. Folge 103: SOS im Bike-Park" autocomplete="off"><button class="btn" id="titelspeichern">Speichern</button></div></div>`}
      ${(k => k ? `<div class="hinweis ${k.vorrat ? '' : 'warn'}" style="margin-top:10px">${k.vorrat ? `Für diese Playlist liegt schon ein Etikett im Vorrat (${k.gedruckt ? 'gedruckt' : 'noch nicht gedruckt'}). Mit „Weiter“ bespielst du die Karte, die dieses Etikett trägt.` : 'Zu dieser Playlist gibt es schon eine Karte. Ihr Etikett findest du unter „Karten“.'}</div>` : '')(bekannt(i.uri))}
      <div class="reihe"><button class="btn klein" id="nochmal">${symbol('neu')} Cover nochmal suchen</button>
        <label class="btn klein" for="eigenes">${symbol('bild')} Eigenes Bild wählen</label><input type="file" id="eigenes" accept="image/*" hidden></div>
      ${etikettMoeglich() ? `<div class="trenner" style="margin-top:12px"><div class="leise klein" style="text-align:center">So sieht dein Etikett aus (${S.karten && S.karten.etikett ? S.karten.etikett.groesse_mm : 40} × ${S.karten && S.karten.etikett ? S.karten.etikett.groesse_mm : 40} mm)</div>${zeigeEtikett(i.uri, i.titel)}</div>` : ''}`;
  };
  // ---- Schritt 1 (eigene Dateien): auswählen, hochladen läuft im Hintergrund, Name und Cover kommen aus den Dateien
  const dateienZeigen = () => {
    $('#b', w).innerHTML = quellwahl() + `<section class="k"><h2>Eigene Dateien</h2>
      <p class="leise klein" style="margin-top:0">Hörbücher, Hörspiele oder Musik als Dateien. Sie kommen auf die Box und spielen dort auch ohne Internet, genau wie eine Spotify-Karte.</p>
      <div id="boxvorschau"></div></section>
      <button class="btn haupt gross" id="weiter" ${W.inhalt ? '' : 'disabled'}>Weiter: Karte bespielen</button>
      <p class="leise klein" style="text-align:center;margin:6px 0 0">Du kannst die Karte schon bespielen, während die Dateien noch hochladen.</p>`;
    boxZeigen();
  };
  let boxSig = null;
  const boxZeigen = () => {
    const ziel = $('#boxvorschau', w); if (!ziel) return;
    const sig = JSON.stringify([W.inhalt, W.box, M.stand(W.inhalt), M.L.fehler]);
    if (sig === boxSig && ziel.innerHTML) return;
    boxSig = sig;
    if (!W.inhalt) { ziel.innerHTML = M.waehler('a-dateien'); return; }
    const b = W.box;
    if (!b) { ziel.innerHTML = `<div class="vorschau">${coverBild(null, 'suche')}<div class="leise">Die Box nimmt die Dateien an …</div></div>`; return; }
    const [art, text] = M.ZUSTAND[b.zustand] || ['', b.zustand];
    const fokus = document.activeElement && document.activeElement.id;
    const name = $('#a-name', w) ? $('#a-name', w).value : null;
    ziel.innerHTML = `<div class="vorschau">${coverBild(b.cover ? b.cover + '&t=' + W.t : null, '', b.titel)}
        <div><span class="marke ${art}">${esc(text)}</span><div class="titel" style="margin-top:6px">${esc(b.titel)}</div>
        <div class="leise klein">${b.dateien} ${b.dateien === 1 ? 'Datei' : 'Dateien'}${b.titel_anzahl ? ` · ${b.titel_anzahl} Titel · ${M.zeit(b.dauer_ms)}` : ''}</div></div></div>
      ${M.standHtml(W.inhalt)}
      ${b.fehler ? `<div class="hinweis warn">${b.fehler} ${b.fehler === 1 ? 'Datei lässt' : 'Dateien lassen'} sich nicht abspielen. Details unter „Bearbeiten“.</div>` : ''}
      <label class="klein leise" for="a-name" style="display:block;margin-top:12px">Name (steht auf dem Etikett)</label>
      <div class="reihe"><input type="text" id="a-name" maxlength="80" placeholder="${esc(b.titel)}" value="${esc(name ?? (b.titel_eigen ? b.titel : ''))}" autocomplete="off"><button class="btn" id="a-namesp">Speichern</button></div>
      <label class="klein leise" for="a-spotify" style="display:block;margin-top:10px">Cover und Name von Spotify (optional): Link zum Hörbuch oder Album</label>
      <div class="reihe"><input type="text" id="a-spotify" value="${esc(b.spotify_link || '')}" placeholder="https://open.spotify.com/…" autocomplete="off" autocapitalize="off" spellcheck="false"><button class="btn" id="a-spsp">Übernehmen</button></div>
      <div class="reihe" style="margin-top:10px"><label class="btn klein" for="a-bild">${symbol('bild')} Eigenes Bild als Cover</label><input type="file" id="a-bild" accept="image/*" hidden>
        <a class="btn klein" href="#/karten/inhalt?k=${esc(W.inhalt)}">${symbol('einstellungen')} Bearbeiten (Reihenfolge, Cover)</a></div>
      ${M.waehler('a-dateien', 'Weitere Dateien hinzufügen', false)}`;
    if (fokus && $('#' + fokus, w)) $('#' + fokus, w).focus();
  };
  const boxLaden = async () => {
    if (!W.inhalt) return;
    try {
      const r = await fetch('/api/medien/inhalt?k=' + encodeURIComponent(W.inhalt), {cache: 'no-store'}), d = await r.json();
      if (d.ok) W.box = d; else if (!M.stand(W.inhalt).dateien) { W.inhalt = null; W.box = null; toast(d.meldung || 'Diese Dateien gibt es nicht mehr.', 'fehler'); if (W.phase === 'eingabe') dateienZeigen(); }
    } catch (e) { /* Aussetzer: beim nächsten Mal */ }
    if (W.phase === 'eingabe' && W.quelle === 'dateien') { boxZeigen(); const wb = $('#weiter', w); if (wb) wb.disabled = !W.inhalt; }
    fertigStand();
  };
  const fertigStand = () => {                                                    // Fertig-Seite: Stand der Dateien live
    const z = $('#fertigstand', w); if (!z || W.phase !== 'fertig') return;
    const html = M.standHtml(W.inhalt) || (W.box && W.box.zustand === 'bereit' ? '<div class="hinweis gut">Die Dateien sind auf der Box. Die Karte spielt sie auch ohne Internet.</div>'
      : '<div class="hinweis">Die Box prüft die Dateien und gleicht die Lautstärke an (etwa 1 bis 3 Minuten je Stunde Ton). Die Karte spielt, sobald das fertig ist.</div>');
    if (z.innerHTML !== html) z.innerHTML = html;
  };
  const dateienGewaehlt = async f => {
    const erg = await M.hochladen(f, {inhalt: W.inhalt});
    if (!erg.ok) { melden(erg); return; }
    if (erg.uebersprungen) toast(`${erg.uebersprungen} ${erg.uebersprungen === 1 ? 'Datei ist keine Audiodatei und wurde' : 'Dateien sind keine Audiodateien und wurden'} übersprungen.`);
    W.inhalt = erg.inhalt; W.t = Date.now();
    await boxLaden();
  };
  const boxAendern = async daten => {
    const erg = await sicher('/api/medien/aendern', {inhalt: W.inhalt, ...daten});
    melden(erg, 'Gespeichert.');
    if (erg.ok) { W.box = erg; W.t = Date.now(); boxSig = null; boxZeigen(); setTimeout(boxLaden, 1500); }
  };
  M.waehlerAn(w, 'a-dateien', dateienGewaehlt, signal);
  bus.addEventListener('hochladen', () => { if (W.phase === 'eingabe' && W.quelle === 'dateien') boxZeigen(); fertigStand(); }, {signal});
  const boxTakt = setInterval(() => { if (document.visibilityState === 'visible' && W.inhalt && (!W.box || W.box.zustand === 'in_arbeit' || M.stand(W.inhalt).offen)) boxLaden(); }, 2000);
  signal.addEventListener('abort', () => clearInterval(boxTakt));
  if (W.inhalt) boxLaden();

  let tipp = null;
  const pruefen = async (neu = false) => {
    const text = W.text.trim(), n = ++W.nr;
    if (!text) { W.info = null; W.fehler = null; W.suche = false; pruefungZeigen(); return; }
    W.suche = true; W.fehler = null; pruefungZeigen();
    const erg = await sicher('/api/karten/pruefen', {text, neu});
    if (n !== W.nr || W.phase !== 'eingabe') return;                            // inzwischen anderer Text
    W.suche = false; W.t = Date.now();
    if (erg.ok) { W.info = erg; W.fehler = null; } else { W.info = null; W.fehler = erg.meldung; }
    pruefungZeigen();
  };
  const eingabeAendern = text => {
    W.text = text; W.info = null; W.fehler = null; clearTimeout(tipp);
    W.nr++;
    if (!text.trim()) { W.suche = false; pruefungZeigen(); return; }
    W.suche = true; pruefungZeigen();
    tipp = setTimeout(() => pruefen(), 500);                                    // erst prüfen, wenn kurz nicht mehr getippt wird
  };

  // ---- Schritt 2: Karte auflegen
  const bespielen = async (ueberschreiben = false) => {
    if (W.busy) return;                                                          // nie zwei Aufträge gleichzeitig stellen
    W.busy = true;
    W.ausVorrat = (k => k && k.vorrat ? k : null)(bekannt(W.info.uri));            // Etikett lag schon im Vorrat?
    try {
      const erg = await sicher('/api/karten/bespielen', {uri: W.info.uri, ueberschreiben});
      if (!erg.ok) { W.erg = {meldung: erg.meldung}; W.phase = 'fehler'; zeigen(); return; }
      W.auftrag = erg.auftrag.auftrag; W.start = Date.now(); W.phase = 'warten'; W.erg = erg.auftrag;
      await karteLaden(); zeigen();
    } finally { W.busy = false; }
  };
  const wartenZeigen = () => {
    const kd = S.karte && S.karte.kartendaten, a = W.erg || {};
    $('#b', w).innerHTML = `<section class="k warten"><div class="fach">${symbol('karten')}</div>
      <h2 id="wtitel"></h2><p class="leise" id="wtext"></p><div class="grosszahl" id="wrest"></div>
      <div class="vorschau" style="grid-template-columns:70px 1fr;text-align:left;max-width:340px;margin:14px auto 0">${coverBild(a.cover, '', a.titel || '')}
        <div><div class="leise klein">${W.quelle === 'dateien' ? 'bekommt die Dateien' : 'bekommt die Playlist'}</div><div class="titel" style="font-size:17px">${esc(a.titel || (W.info && W.info.titel) || 'Playlist')}</div></div></div>
      ${W.ausVorrat ? `<p class="leise klein" style="margin-top:12px"><b>Nimm die Karte mit dem Etikett „${esc(W.ausVorrat.titel)}“.</b> ${W.ausVorrat.gedruckt ? '' : 'Das Etikett ist noch nicht als gedruckt markiert.'}</p>` : ''}</section>
      <button class="btn gross" id="abbrechen">Abbrechen</button>`;
    wartenAktualisieren(kd);
  };
  const wartenAktualisieren = kd => {
    if (!$('#wtitel', w)) return;
    const a = S.karte && S.karte.auftrag;
    $('#wtitel', w).textContent = kd ? 'Karte erkannt, sie wird bespielt …' : 'Lege jetzt die Karte auf das Kartenfach';
    $('#wtext', w).textContent = kd ? 'Bitte die Karte liegen lassen, das dauert nur einen Moment.' : 'Die Box wartet auf die Karte. Sobald sie liegt, geht es von allein weiter.';
    $('#wrest', w).textContent = a && a.status === 'wartet' && !kd ? a.rest_s + NBS + 's' : '';
  };
  const belegtZeigen = () => {
    const a = W.erg, neuTitel = a.titel || (W.info && W.info.titel) || 'diese Playlist';
    $('#b', w).innerHTML = `<section class="k"><h2>Auf dieser Karte ist schon etwas</h2>
      <div class="nebeneinander"><div>${coverBild(a.vorher_cover, '', a.vorher_titel || '')}<div class="leise klein" style="text-align:center;margin-top:4px">${esc(a.vorher_titel || 'eine andere Playlist')}</div></div>
        <div>${coverBild(a.cover, '', neuTitel)}<div class="leise klein" style="text-align:center;margin-top:4px">${esc(neuTitel)}</div></div></div>
      <p>Die Karte spielt bisher <b>${esc(a.vorher_titel || 'eine andere Playlist')}</b>. Soll sie stattdessen <b>${esc(neuTitel)}</b> spielen?</p>
      <div class="stapel"><button class="btn haupt gross" id="ueber">Ja, überschreiben</button><button class="btn gross" id="andere">Nein, andere Karte nehmen</button></div></section>`;
  };
  const andereZeigen = () => {
    $('#b', w).innerHTML = `<section class="k warten"><div class="fach">${symbol('karten')}</div><h2>Bitte die Karte aus dem Fach nehmen</h2>
      <p class="leise">Danach die nächste Karte auflegen. Es geht von allein weiter.</p></section><button class="btn gross" id="abbrechen">Abbrechen</button>`;
  };

  // ---- Schritt 3: Fertig
  const fertigZeigen = () => {
    const a = W.erg, titel = a.titel || (W.info && W.info.titel) || 'Playlist', uri = a.uri;
    const nurBox = a.auf_karte === false;
    $('#b', w).innerHTML = `<section class="k erfolg"><div class="haken">${symbol('haken')}</div>
      <h2>Fertig! Die Karte ist bespielt.</h2>
      ${coverBild(a.cover, '', titel)}<div class="titel" style="font-size:19px;font-weight:800">${esc(titel)}</div>
      ${nurBox ? `<div class="hinweis warn" style="text-align:left">${esc(a.meldung || '')}</div>` : '<p class="leise">Der Link steht jetzt auf der Karte.</p>'}
      ${W.quelle === 'dateien' && W.inhalt ? `<div id="fertigstand" style="text-align:left">${M.standHtml(W.inhalt) || (W.box && W.box.zustand === 'bereit' ? '<div class="hinweis gut">Die Dateien sind auf der Box. Die Karte spielt sie auch ohne Internet.</div>' : '<div class="hinweis">Die Box prüft die Dateien und gleicht die Lautstärke an (etwa 1 bis 3 Minuten je Stunde Ton). Die Karte spielt, sobald das fertig ist.</div>')}</div>` : ''}
      <p class="leise klein">Zum Ausprobieren: Karte kurz abheben und wieder auflegen.</p></section>
      ${W.ausVorrat && W.ausVorrat.gedruckt ? `<section class="k erfolg"><h2>Etikett schon vorhanden</h2>
        <p class="leise">Das Etikett lag im Vorrat und ist jetzt dieser Karte zugeordnet. Es muss nicht noch einmal gedruckt werden.</p></section>`
      : etikettMoeglich() ? `<section class="k erfolg"><h2>Etikett (${S.karten && S.karten.etikett ? S.karten.etikett.groesse_mm : 40} × ${S.karten && S.karten.etikett ? S.karten.etikett.groesse_mm : 40} mm)</h2>
        ${zeigeEtikett(uri, titel)}
        <div class="stapel"><a class="btn haupt gross" href="/etikett/${esc(schl(uri))}.${S.karten && S.karten.etikett && S.karten.etikett.format === 'einschub' ? 'pdf' : 'png'}?laden=1" download>${symbol('laden')} Etikett laden</a></div>
        <p class="leise klein">Alle noch nicht gedruckten Etiketten gibt es gesammelt als Bogen unter „Karten“.</p></section>` : ''}
      <div class="stapel"><button class="btn gross" id="nochmal">${W.quelle === 'dateien' ? 'Noch eine Karte mit diesen Dateien' : 'Noch eine Karte mit dieser Playlist'}</button>
        <button class="btn gross" id="neue">${W.quelle === 'dateien' ? 'Andere Musik bespielen' : 'Andere Playlist bespielen'}</button><a class="btn hell gross" href="#/karten">Zu meinen Karten</a></div>`;
  };
  const fehlerZeigen = () => {
    $('#b', w).innerHTML = `<section class="k"><h2>Das hat nicht geklappt</h2><div class="hinweis fehler">${esc((W.erg && W.erg.meldung) || 'Es ist ein Fehler aufgetreten.')}</div>
      <div class="stapel"><button class="btn haupt gross" id="nochmalversuchen">Nochmal versuchen</button><button class="btn gross" id="zurueck">Zurück zum Link</button></div></section>`;
  };
  function zeigen() {
    stufen();
    ({eingabe: eingabeZeigen, warten: wartenZeigen, belegt: belegtZeigen, andere: andereZeigen, fertig: fertigZeigen, fehler: fehlerZeigen})[W.phase]();
  }

  // ---- Bedienung
  w.addEventListener('input', e => { if (e.target.id === 'link') eingabeAendern(e.target.value); }, {signal});
  const bildSpeichern = async f => {
    if (!W.info || !W.info.ok) { toast('Füge zuerst den Spotify-Link ein, dann das Bild.', 'fehler'); return; }
    const erg = await bildHochladen(f, W.info.schluessel);
    if (erg.abgebrochen) return;
    melden(erg, 'Eigenes Bild gespeichert.');
    if (erg.ok) pruefen();
  };
  const titelSpeichern = async () => {
    const feld = $('#titelfeld', w), titel = feld ? feld.value.trim() : '';
    if (!titel || !W.info) { if (feld) feld.focus(); return; }
    const erg = await sicher('/api/cover/titel', {schluessel: W.info.schluessel, titel});
    if (!erg.ok) { melden(erg, ''); return; }
    W.info = {...W.info, titel: erg.titel}; W.t = Date.now(); pruefungZeigen();
  };
  w.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.id === 'titelfeld') { e.preventDefault(); titelSpeichern(); } }, {signal});
  w.addEventListener('keydown', e => { if (e.key === 'Enter' && (e.target.id === 'a-name' || e.target.id === 'a-spotify')) { e.preventDefault(); $(e.target.id === 'a-name' ? '#a-namesp' : '#a-spsp', w).click(); } }, {signal});
  const bildAusZwischenablage = e => [...((e.clipboardData && e.clipboardData.files) || [])].find(f => f.type.startsWith('image/'));
  document.addEventListener('paste', e => {                       // Screenshot aus der Zwischenablage, egal wo der Fokus steht
    const bild = bildAusZwischenablage(e);
    if (bild && W.phase === 'eingabe' && W.quelle === 'spotify' && !document.querySelector('dialog[open]')) { e.preventDefault(); bildSpeichern(bild); }
  }, {signal});
  w.addEventListener('paste', e => {
    if (e.target.id === 'link' && !bildAusZwischenablage(e)) setTimeout(() => { eingabeAendern(e.target.value); clearTimeout(tipp); pruefen(); }, 0);
  }, {signal});
  w.addEventListener('change', async e => {
    if (e.target.id === 'a-bild') {
      const f = e.target.files[0]; e.target.value = '';
      if (!f || !W.inhalt) return;
      const erg = await bildHochladen(f, 'lokal_' + W.inhalt);
      if (!erg.abgebrochen) { melden(erg, 'Eigenes Bild gespeichert.'); W.t = Date.now(); boxSig = null; boxLaden(); }
      return;
    }
    if (e.target.id !== 'eigenes') return;
    const f = e.target.files[0]; e.target.value = '';
    if (f) bildSpeichern(f);
  }, {signal});
  w.addEventListener('click', async e => {
    const qb = e.target.closest('[data-quelle]');
    if (qb && W.phase === 'eingabe') { W.quelle = qb.dataset.quelle; boxSig = null; eingabeZeigen(); return; }
    if (e.target.closest('[data-a=weiterladen]')) { M.weiter(); return; }
    const id = (e.target.closest('button') || {}).id;
    if (id === 'a-namesp') { boxAendern({titel: $('#a-name', w).value}); return; }
    if (id === 'a-spsp') { boxAendern({spotify: $('#a-spotify', w).value.trim() || null}); return; }
    if (id === 'weiter' && W.quelle === 'dateien') {
      if (!W.inhalt) return;
      const b = W.box || {};
      W.info = {ok: true, uri: 'peppa:lokal:' + W.inhalt, titel: b.titel, cover: b.cover, schluessel: 'lokal_' + W.inhalt, typ: 'lokal'};
      bespielen(false); return;
    }
    if (id === 'einfuegen') {
      try { const t = await navigator.clipboard.readText(); $('#link', w).value = t; eingabeAendern(t); clearTimeout(tipp); pruefen(); }
      catch (x) { toast('Der Browser erlaubt das Einfügen nicht. Bitte den Link ins Feld tippen und „Einfügen“ wählen.', 'fehler'); $('#link', w).focus(); }
    }
    if (id === 'leeren') { $('#link', w).value = ''; eingabeAendern(''); $('#link', w).focus(); }
    if (id === 'nochmal' && W.phase === 'eingabe') pruefen(true);
    if (id === 'titelspeichern') titelSpeichern();
    if (id === 'weiter' && W.info && W.info.ok) bespielen(false);
    if (id === 'vorrat' && W.info && W.info.ok) {
      const erg = await sicher('/api/karten/vorrat', {uri: W.info.uri});
      melden(erg, 'Etikett liegt im Vorrat.');
      if (erg.ok) { W.text = ''; W.info = null; W.fehler = null; W.t = Date.now(); kartenLaden(); eingabeZeigen(); toast('Weiteres Etikett anlegen oder unter „Karten“ ansehen.'); }
    }
    if (id === 'abbrechen') { await sicher('/api/karten/abbrechen', {}); W.phase = 'eingabe'; zeigen(); }
    if (id === 'ueber') bespielen(true);
    if (id === 'andere') { await sicher('/api/karten/abbrechen', {}); W.phase = 'andere'; zeigen(); }
    if (id === 'nochmal' && W.phase === 'fertig') { W.phase = 'andere'; zeigen(); }
    if (id === 'neue') { W.text = ''; W.info = null; W.fehler = null; W.inhalt = null; W.box = null; boxSig = null; W.phase = 'eingabe'; zeigen(); }
    if (id === 'nochmalversuchen') { if (W.info) bespielen(false); else { W.phase = 'eingabe'; zeigen(); } }
    if (id === 'zurueck') { W.phase = 'eingabe'; zeigen(); }
  }, {signal});

  // ---- Rückmeldungen der Box (jede Sekunde)
  abo(signal, 'karte', () => {
    const k = S.karte; if (!k) return;
    const a = k.auftrag, kd = k.laeuft ? k.kartendaten : null;
    if (W.phase === 'andere' && !kd) { bespielen(false); return; }               // Karte ist weg: nächste kann kommen
    if (!['warten'].includes(W.phase) || !a || a.auftrag !== W.auftrag) {
      if (W.phase === 'warten' && a && a.status === 'keiner' && Date.now() - W.start > 4000) { W.phase = 'eingabe'; zeigen(); }
      return;
    }
    if (a.status === 'wartet') { W.erg = Object.assign({}, W.erg, a); wartenAktualisieren(kd); }
    else if (a.status === 'belegt') { W.erg = a; W.phase = 'belegt'; zeigen(); }
    else if (a.status === 'fertig') { W.erg = a; W.t = Date.now(); W.phase = 'fertig'; kartenLaden(); zeigen(); }
    else if (a.status === 'fehler' || a.status === 'abgelaufen') { W.erg = a; W.phase = 'fehler'; zeigen(); }
  }, false);
  signal.addEventListener('abort', () => {                                        // Seite verlassen: laufenden Auftrag beenden
    clearTimeout(tipp);
    if (['warten', 'belegt'].includes(W.phase)) sicher('/api/karten/abbrechen', {});
  });

  zeigen();
  if (W.text) pruefen();
}
