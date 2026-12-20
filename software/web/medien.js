// Eigene Dateien auf der Box: Hochladen (in Stücken, robust gegen WLAN-Aussetzer), Inhalt bearbeiten, Speicher.
// Das Hochladen läuft im Hintergrund weiter, auch wenn man die Seite in der App wechselt (nicht beim Schließen der App).
import {$, NB, S, bus, coverBild, esc, frage, kartenLaden, melden, sicher, symbol, toast} from './kern.js';

// ------------------------------------------------------------ SHA-256 (crypto.subtle gibt es unter http nicht)

const K = new Uint32Array([
  0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5, 0xd807aa98, 0x12835b01,
  0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174, 0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc,
  0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da, 0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147,
  0x06ca6351, 0x14292967, 0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
  0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070, 0x19a4c116, 0x1e376c08,
  0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3, 0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208,
  0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2]);

export function sha256(puffer) {
  const daten = new Uint8Array(puffer), n = daten.length;
  const laenge = ((n + 9 + 63) >> 6) << 6;
  const m = new Uint8Array(laenge);
  m.set(daten); m[n] = 0x80;
  const bits = n * 8, dv = new DataView(m.buffer);
  dv.setUint32(laenge - 8, Math.floor(bits / 0x100000000)); dv.setUint32(laenge - 4, bits >>> 0);
  const h = new Uint32Array([0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19]);
  const w = new Uint32Array(64);
  for (let o = 0; o < laenge; o += 64) {
    for (let i = 0; i < 16; i++) w[i] = dv.getUint32(o + i * 4);
    for (let i = 16; i < 64; i++) {
      const a = w[i - 15], b = w[i - 2];
      const s0 = ((a >>> 7) | (a << 25)) ^ ((a >>> 18) | (a << 14)) ^ (a >>> 3);
      const s1 = ((b >>> 17) | (b << 15)) ^ ((b >>> 19) | (b << 13)) ^ (b >>> 10);
      w[i] = (w[i - 16] + s0 + w[i - 7] + s1) | 0;
    }
    let [a, b, c, d, e, f, g, hh] = h;
    for (let i = 0; i < 64; i++) {
      const S1 = ((e >>> 6) | (e << 26)) ^ ((e >>> 11) | (e << 21)) ^ ((e >>> 25) | (e << 7));
      const t1 = (hh + S1 + ((e & f) ^ (~e & g)) + K[i] + w[i]) | 0;
      const S0 = ((a >>> 2) | (a << 30)) ^ ((a >>> 13) | (a << 19)) ^ ((a >>> 22) | (a << 10));
      const t2 = (S0 + ((a & b) ^ (a & c) ^ (b & c))) | 0;
      hh = g; g = f; f = e; e = (d + t1) | 0; d = c; c = b; b = a; a = (t1 + t2) | 0;
    }
    h[0] += a; h[1] += b; h[2] += c; h[3] += d; h[4] += e; h[5] += f; h[6] += g; h[7] += hh;
  }
  return Array.from(h, x => x.toString(16).padStart(8, '0')).join('');
}

// ------------------------------------------------------------ Hochladen

const AUDIO = /\.(mp3|m4a|m4b|aac|ogg|oga|opus|flac|wav|wma|aif|aiff|alac|mp4|mka|webm|ape|wv)$/i;
const BILD = /\.(jpe?g|png)$/i;
export const ANNEHMEN = 'audio/*,.mp3,.m4a,.m4b,.aac,.ogg,.opus,.flac,.wav,.wma,.aif,.aiff,.jpg,.jpeg,.png';
const WARTEN_MS = [1000, 2000, 4000, 8000, 15000, 30000, 30000, 30000, 60000, 60000];   // nach Verbindungsfehlern, ca. 4 Minuten
const PARALLEL = 2;

// L: alles, was gerade hochlädt (über alle Seiten hinweg). Ereignis 'hochladen' bei jeder Änderung.
export const L = {auftraege: [], laeuft: false, fehler: null};
const melde = () => bus.dispatchEvent(new Event('hochladen'));

/** Welche der gewählten Dateien nimmt die Box? Audio (nach Typ oder Endung) und Bilder (Cover); der Rest wird übersprungen. */
export function sortieren(dateien) {
  const ja = [], nein = [];
  for (const f of dateien) {
    const name = f.webkitRelativePath || f.name;
    if (/(^|\/)\./.test(name)) continue;                                        // versteckte Dateien (.DS_Store …)
    if ((f.type || '').startsWith('audio/') || AUDIO.test(name) || (BILD.test(name) && f.size < 8_000_000)) ja.push(f); else nein.push(f);
  }
  return {ja, nein};
}

let wachhalter = null;
async function wachHalten(an) {
  try {
    if (an && !wachhalter && navigator.wakeLock) wachhalter = await navigator.wakeLock.request('screen');
    if (!an && wachhalter) { await wachhalter.release(); wachhalter = null; }
  } catch (e) { wachhalter = null; }                                              // unter http meist nicht erlaubt
}
window.addEventListener('beforeunload', e => { if (L.laeuft) { e.preventDefault(); e.returnValue = ''; } });

/** Dateien hochladen. Gibt sofort zurück, sobald die Box sie angenommen hat ({ok, inhalt}); das Hochladen läuft weiter. */
export async function hochladen(dateien, {inhalt = null, spotify = null, titel = null} = {}) {
  const {ja, nein} = sortieren(dateien);
  if (!ja.length) return {ok: false, meldung: nein.length ? 'Unter den gewählten Dateien ist keine Audiodatei.' : 'Keine Dateien ausgewählt.'};
  const liste = ja.map(f => ({name: f.webkitRelativePath || f.name, groesse: f.size, zeit: f.lastModified || 0}));
  const erg = await sicher('/api/medien/neu', {dateien: liste, inhalt, spotify, titel});
  if (!erg.ok) return erg;
  const a = {inhalt: erg.inhalt, stueck: erg.stueck, dateien: erg.dateien.map((d, i) => ({...d, datei: ja[i],
    fertigeStuecke: new Set(d.vorhanden), fehler: null})), uebersprungen: nein.length};
  const alt = L.auftraege.find(x => x.inhalt === a.inhalt);
  if (alt) {                                                                     // weitere Dateien zum selben Inhalt
    for (const d of a.dateien) if (!alt.dateien.some(x => x.schluessel === d.schluessel)) alt.dateien.push(d);
  } else L.auftraege.push(a);
  L.fehler = null;
  pumpe();
  melde();
  return {ok: true, inhalt: a.inhalt, uebersprungen: nein.length};
}

/** Stand je Inhalt (oder gesamt): {bytes, fertig, dateien, offen, laeuft}. */
export function stand(inhalt = null) {
  let bytes = 0, fertig = 0, n = 0, offen = 0;
  for (const a of L.auftraege) {
    if (inhalt && a.inhalt !== inhalt) continue;
    for (const d of a.dateien) {
      n++; bytes += d.groesse;
      const st = a.stueck || 4194304;
      const da = d.fertig ? d.groesse : [...d.fertigeStuecke].reduce((s, nr) => s + Math.min(st, d.groesse - nr * st), 0);
      fertig += da;
      if (!d.fertig) offen++;
    }
  }
  return {bytes, fertig, dateien: n, offen, laeuft: L.laeuft && offen > 0, anteil: bytes ? fertig / bytes : 1};
}

function naechstes() {
  for (const a of L.auftraege) for (const d of a.dateien) {
    if (d.fertig || d.fehler) continue;
    for (let nr = 0; nr < d.stuecke; nr++) if (!d.fertigeStuecke.has(nr) && !d.unterwegs?.has(nr)) return {a, d, nr};
  }
  return null;
}

let laeufer = 0;
function pumpe() {
  if (L.fehler) return;
  while (laeufer < PARALLEL) {
    const job = naechstes();
    if (!job) break;
    (job.d.unterwegs ||= new Set()).add(job.nr);
    laeufer++;
    L.laeuft = true; wachHalten(true);
    stueckSenden(job).finally(() => {
      job.d.unterwegs.delete(job.nr);
      laeufer--;
      if (!naechstes() && !laeufer) {
        L.laeuft = false; wachHalten(false);
        L.auftraege = L.auftraege.filter(a => a.dateien.some(d => !d.fertig && !d.fehler));    // fertige Aufträge weg
        kartenLaden();
      }
      melde();
      pumpe();
    });
  }
  melde();
}

async function stueckSenden({a, d, nr}) {
  const st = a.stueck, teil = d.datei.slice(nr * st, Math.min(d.groesse, (nr + 1) * st));
  const puffer = await teil.arrayBuffer();
  const pruef = sha256(puffer);
  for (let versuch = 0; ; versuch++) {
    let erg = null;
    try {
      const r = await fetch('/api/medien/stueck', {method: 'POST', body: puffer, headers: {
        'X-Peppa-Box': '1', 'X-Peppa-Datei': d.schluessel, 'X-Peppa-Stueck': String(nr), 'X-Peppa-Pruefsumme': pruef,
        'Content-Type': 'application/octet-stream'}});
      erg = await r.json();
    } catch (e) { erg = null; }                                                    // Verbindung weg: gleich noch einmal
    if (erg && erg.ok) {
      d.fertigeStuecke.add(nr);
      if (d.fertigeStuecke.size >= d.stuecke) d.fertig = true;
      return;
    }
    if (erg && erg.neu_anmelden) { d.fehler = 'Die Box kennt die Datei nicht mehr. Bitte die Dateien noch einmal wählen.'; return; }
    if (erg && !erg.wiederholen && versuch >= 2) { d.fehler = erg.meldung || 'Fehler beim Hochladen.'; return; }
    if (versuch >= WARTEN_MS.length) {
      L.fehler = 'Die Verbindung zur Box ist weg. Sobald sie wieder da ist: „Weiter hochladen“ tippen.';
      return;
    }
    await new Promise(r => setTimeout(r, erg ? 300 : WARTEN_MS[versuch]));
  }
}

/** Nach einem Verbindungsabbruch weitermachen (die Dateien sind noch im Speicher der App). */
export function weiter() { L.fehler = null; for (const a of L.auftraege) for (const d of a.dateien) if (d.fehler && !d.fertig) d.fehler = null; pumpe(); }

// ------------------------------------------------------------ kleine Helfer

export const mb = n => n >= 1e9 ? (n / 1e9).toFixed(1).replace('.', ',') + NB + 'GB' : Math.max(1, Math.round(n / 1e6)) + NB + 'MB';
/** Genaue Dauer eines Titels: 3:10, 1:02:05. */
export const dauer = ms => { const s = Math.round((ms || 0) / 1000), h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = String(s % 60).padStart(2, '0');
  return h ? `${h}:${String(m).padStart(2, '0')}:${x}` : `${m}:${x}`; };
export const zeit = ms => { const s = Math.round((ms || 0) / 1000), h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60);
  return h ? `${h}${NB}h ${m}${NB}min` : m ? `${m}${NB}min ${s % 60}${NB}s` : `${s}${NB}s`; };
export const ZUSTAND = {bereit: ['gut', 'Spielt ohne Internet'], in_arbeit: ['warn', 'Wird vorbereitet'], fehler: ['fehler', 'Nicht abspielbar'], leer: ['', 'Noch leer']};

/** Auswahlknöpfe (Dateien, Ordner) mit Ablagefläche fürs Ziehen am PC. bei(dateien) wird mit der Auswahl aufgerufen. */
export function waehler(id, text = 'Dateien auswählen', haupt = true) {
  return `<div class="ablage" data-ablage="${id}">
    <label class="btn ${haupt ? 'haupt gross' : ''}" for="${id}">${symbol(haupt ? 'musik' : 'plus')} ${esc(text)}</label>
    <input type="file" id="${id}" multiple accept="${ANNEHMEN}" hidden>
    <label class="btn" for="${id}-ordner">${symbol('karten')} Ganzen Ordner wählen</label>
    <input type="file" id="${id}-ordner" webkitdirectory multiple hidden>
    <p class="leise klein" style="margin:6px 0 0">MP3, M4A/M4B (Hörbücher), Ogg, FLAC, WAV und mehr. Am PC kannst du Dateien auch hierher ziehen. Ein Bild (z. B. cover.jpg) wird zum Cover.</p></div>`;
}
export function waehlerAn(w, id, bei, signal) {
  w.addEventListener('change', e => {
    if (e.target.id !== id && e.target.id !== id + '-ordner') return;
    const f = [...e.target.files]; e.target.value = '';
    if (f.length) bei(f);
  }, {signal});
  w.addEventListener('dragover', e => { const z = e.target.closest(`[data-ablage="${id}"]`); if (z) { e.preventDefault(); z.classList.add('drueber'); } }, {signal});
  w.addEventListener('dragleave', e => { const z = e.target.closest(`[data-ablage="${id}"]`); if (z) z.classList.remove('drueber'); }, {signal});
  w.addEventListener('drop', e => {
    const z = e.target.closest(`[data-ablage="${id}"]`); if (!z) return;
    e.preventDefault(); z.classList.remove('drueber');
    const f = [...(e.dataTransfer.files || [])]; if (f.length) bei(f);
  }, {signal});
}

export function standHtml(inhalt) {
  const s = stand(inhalt);
  if (!s.dateien) return '';
  if (L.fehler && s.offen) return `<div class="hinweis fehler">${esc(L.fehler)}<div class="reihe" style="margin-top:8px"><button class="btn" data-a="weiterladen">${symbol('neu')} Weiter hochladen</button></div></div>`;
  if (!s.offen) return '';
  return `<div class="hochstand"><div class="reihe" style="justify-content:space-between"><b>Hochladen: ${Math.floor(s.anteil * 100)}${NB}%</b>
    <span class="leise klein">${mb(s.fertig)} von ${mb(s.bytes)}</span></div>
    <div class="balken"><div style="width:${(s.anteil * 100).toFixed(1)}%"></div></div>
    <p class="leise klein" style="margin:6px 0 0">Bitte die App offen und den Bildschirm an lassen, bis alles oben ist. Bricht das WLAN kurz ab, geht es von allein weiter.</p></div>`;
}

// ------------------------------------------------------------ Seite: Inhalt auf der Box

const kennungAusAdresse = () => new URLSearchParams(location.hash.split('?')[1] || '').get('k');

export function inhaltSeite(w, signal) {
  const k = kennungAusAdresse();
  w.innerHTML = `<h1>Auf der Box</h1><div id="i-b"><p class="leise">Lade …</p></div>`;
  let I = null, sig = null, offen = null;
  const laden = async () => {
    try {
      const r = await fetch('/api/medien/inhalt?k=' + encodeURIComponent(k || ''), {cache: 'no-store'});
      const d = await r.json();
      I = d.ok ? d : {fehlt: true, meldung: d.meldung};
    } catch (e) { if (!I) I = {fehlt: true, meldung: 'Keine Verbindung zur Box.'}; }
    zeichnen();
  };
  const zeichnen = () => {
    const s = stand(k);
    const neu = JSON.stringify([I, s, L.fehler]);
    if (neu === sig) return;
    sig = neu;
    const b = $('#i-b', w);
    if (!I) return;
    if (I.fehlt) { b.innerHTML = `<div class="hinweis fehler">${esc(I.meldung || 'Diesen Inhalt gibt es nicht mehr.')}</div><a class="btn gross" href="#/karten">Zu den Karten</a>`; return; }
    const [art, text] = ZUSTAND[I.zustand] || ['', I.zustand];
    const aktiv = document.activeElement && document.activeElement.id;
    const jetzt = I.cover_quelle === 'eigen' ? 'eigen' : I.cover_wahl !== 'auto' ? I.cover_wahl : I.cover_quelle;   // was gerade gilt
    const leer = wert => `<div class="cover leer wahlleer" role="img" aria-label="${wert === 'eigen' ? 'Bild wählen' : 'Kein Cover in den Dateien'}">${symbol(wert === 'eigen' ? 'bild' : 'musik')}<span class="klein">${wert === 'eigen' ? 'Bild wählen' : 'kein Cover'}</span></div>`;
    const coverWahl = (wert, titel, bild) => `<button class="coverwahl ${jetzt === wert ? 'an' : ''}" data-wahl="${wert}" aria-pressed="${jetzt === wert}">${bild ? coverBild(bild, '', titel) : leer(wert)}<span class="klein">${titel}</span></button>`;
    b.innerHTML = `
      <section class="k"><div class="vorschau">${coverBild(I.cover ? I.cover + '&t=' + Date.now() : null, '', I.titel)}
        <div><span class="marke ${art}">${esc(text)}</span><div class="titel" style="margin-top:6px">${esc(I.titel)}</div>
        <div class="leise klein">${I.titel_anzahl} ${I.titel_anzahl === 1 ? 'Titel' : 'Titel'} · ${zeit(I.dauer_ms)} · ${mb(I.bytes || 0)}</div></div></div>
        ${standHtml(k)}
        ${I.fehler ? `<div class="hinweis warn">${I.fehler} ${I.fehler === 1 ? 'Datei lässt' : 'Dateien lassen'} sich nicht abspielen (siehe unten). Die übrigen spielen.</div>` : ''}
        ${I.ffmpeg === false ? `<div class="hinweis fehler">Auf der Box fehlt das Programm ffmpeg. Einmal am Pi eingeben: <b>sh ~/peppa-box/software/dienst_einrichten.sh</b></div>` : ''}
        ${I.zustand === 'in_arbeit' && !s.offen ? `<p class="leise klein">${I.wartet === 'hochladen' ? 'Die Box wartet, bis alles hochgeladen ist, und bereitet die Dateien danach vor (schont Akku und WLAN).'
          : `Die Box prüft die Dateien und gleicht die Lautstärke an${I.arbeitet ? ` (gerade: ${esc(I.arbeitet)})` : ''}. Das dauert je Datei einige Sekunden${I.wartet === 'musik' ? ', während Musik läuft etwas länger' : ''}.`}</p>` : ''}
        ${I.karten.length ? `<p class="leise klein">Gehört zu ${I.karten.length === 1 ? 'einer Karte' : I.karten.length + ' Karten'}.</p>` : `<div class="hinweis">Noch keine Karte spielt diese Dateien.</div><a class="btn haupt" href="#/karten/neu?lokal=${esc(I.id)}">${symbol('karten')} Karte dafür bespielen</a>`}
      </section>
      <section class="k"><h2>Name</h2>
        <div class="reihe"><input type="text" id="i-name" maxlength="80" value="${esc(I.titel_eigen ? I.titel : '')}" placeholder="${esc(I.titel)}" autocomplete="off">
          <button class="btn" data-a="name">Speichern</button></div>
        <p class="leise klein" style="margin:6px 0 0">Steht auf dem Etikett. Leer lassen = Name aus den Dateien${I.spotify ? ' oder von Spotify' : ''}.</p></section>
      <section class="k"><h2>Cover</h2>
        <div class="coverreihe">${coverWahl('datei', 'Aus der Datei', I.datei_cover)}${I.spotify ? coverWahl('spotify', 'Von Spotify', I.spotify_cover) : ''}${coverWahl('eigen', 'Eigenes Bild', I.cover_quelle === 'eigen' ? I.cover : null)}</div>
        <input type="file" id="i-bild" accept="image/*" hidden>
        <label class="klein leise" for="i-spotify" style="display:block;margin-top:10px">Spotify-Link für Cover und Name (optional)</label>
        <div class="reihe"><input type="text" id="i-spotify" value="${esc(I.spotify_link || '')}" placeholder="https://open.spotify.com/…" autocomplete="off" autocapitalize="off" spellcheck="false">
          <button class="btn" data-a="spotify">Übernehmen</button></div></section>
      <section class="k"><h2>Titel in dieser Reihenfolge</h2>
        <ol class="titelliste">${I.liste.filter(d => d.art !== 'bild').map((d, n, arr) => `<li data-s="${esc(d.schluessel)}">
          <div class="mt"><b>${esc(d.name)}</b><span class="leise klein">${d.zustand === 'laedt' ? `wird hochgeladen (${Math.round(d.fortschritt * 100)}${NB}%)` : d.zustand === 'pruefen' ? 'wird geprüft …' : d.zustand === 'fehler' ? `<span class="rot">${esc(d.meldung || 'Fehler')}</span>` : dauer(d.dauer_ms) + (d.kapitel ? ` · ${d.kapitel} Kapitel` : '')}</span></div>
          <div class="knoepfe"><button class="btn klein" data-a="hoch" ${n === 0 ? 'disabled' : ''} aria-label="nach oben">↑</button><button class="btn klein" data-a="runter" ${n === arr.length - 1 ? 'disabled' : ''} aria-label="nach unten">↓</button><button class="btn klein" data-a="weg" aria-label="entfernen">${symbol('kreuz')}</button></div></li>`).join('')}</ol>
        ${waehler('i-dateien', 'Weitere Dateien hinzufügen', false)}</section>
      <section class="k"><h2>Ohne Internet</h2><p class="leise" style="margin-top:0">Diese Dateien liegen auf der Box. Die Karte spielt sie immer, auch ohne WLAN. Die Lautstärke wird an Spotify angeglichen${I.gain_db != null ? ` (${I.gain_db > 0 ? '+' : ''}${String(I.gain_db).replace('.', ',')}${NB}dB)` : ''}.</p>
        <button class="btn gefahr" data-a="loeschen">${symbol('papierkorb')} Von der Box löschen</button></section>`;
    if (aktiv && $('#' + aktiv, w) && aktiv.startsWith('i-')) $('#' + aktiv, w).focus();
  };
  const aendern = async daten => { const erg = await sicher('/api/medien/aendern', {inhalt: k, ...daten}); melden(erg, 'Gespeichert.'); if (erg.ok) { I = erg; sig = null; zeichnen(); } };
  w.addEventListener('click', async e => {
    const b = e.target.closest('[data-a],[data-wahl]'); if (!b || !I || I.fehlt) return;
    const a = b.dataset.a, li = b.closest('li');
    if (b.dataset.wahl === 'eigen') { $('#i-bild', w).click(); return; }
    if (b.dataset.wahl) { aendern({cover_wahl: b.dataset.wahl}); return; }
    if (a === 'weiterladen') weiter();
    if (a === 'name') aendern({titel: $('#i-name', w).value});
    if (a === 'spotify') aendern({spotify: $('#i-spotify', w).value.trim() || null});
    if (a === 'hoch' || a === 'runter') {
      const s = I.liste.map(d => d.schluessel), i = s.indexOf(li.dataset.s), j = a === 'hoch' ? i - 1 : i + 1;
      if (j < 0 || j >= s.length) return;
      [s[i], s[j]] = [s[j], s[i]]; aendern({reihenfolge: s});
    }
    if (a === 'weg') {
      const d = I.liste.find(x => x.schluessel === li.dataset.s);
      if (await frage({titel: 'Titel entfernen?', text: `„${d.name}“ wird von der Box gelöscht.`, ok: 'Entfernen', art: 'gefahr'})) aendern({entfernen: d.schluessel});
    }
    if (a === 'loeschen') {
      const n = I.karten.length;
      if (await frage({titel: 'Von der Box löschen?', text: n ? `${n === 1 ? 'Die Karte' : 'Die ' + n + ' Karten'} dazu ${I.spotify ? 'spielen danach wieder über Spotify (mit Internet).' : 'spielen danach nichts mehr, bis du sie neu bespielst.'}` : 'Die Dateien werden gelöscht.', ok: 'Löschen', art: 'gefahr'})) {
        melden(await sicher('/api/medien/loeschen', {inhalt: k})); kartenLaden(); location.hash = '#/karten';
      }
    }
  }, {signal});
  w.addEventListener('keydown', e => { if (e.key === 'Enter' && (e.target.id === 'i-name' || e.target.id === 'i-spotify')) { e.preventDefault(); $(`[data-a=${e.target.id === 'i-name' ? 'name' : 'spotify'}]`, w).click(); } }, {signal});
  w.addEventListener('change', async e => {
    if (e.target.id !== 'i-bild') return;
    const f = e.target.files[0]; e.target.value = ''; if (!f) return;
    const {coverHochladen} = await import('./karten.js');
    const erg = await coverHochladen(f, 'lokal_' + k);
    if (!erg.abgebrochen) { melden(erg, 'Eigenes Bild gespeichert.'); sig = null; laden(); }
  }, {signal});
  waehlerAn(w, 'i-dateien', async f => { const erg = await hochladen(f, {inhalt: k}); if (!erg.ok) melden(erg); else if (erg.uebersprungen) toast(`${erg.uebersprungen} Datei(en) übersprungen (keine Audiodatei).`); laden(); }, signal);
  bus.addEventListener('hochladen', zeichnen, {signal});
  laden();
  const takt = setInterval(() => { if (document.visibilityState === 'visible' && I && !I.fehlt && (I.zustand === 'in_arbeit' || stand(k).offen)) laden(); }, 2000);
  signal.addEventListener('abort', () => clearInterval(takt));
}

// ------------------------------------------------------------ Seite: Speicher

export function speicherSeite(w, signal) {
  w.innerHTML = `<h1>Speicher</h1><p class="leise">Eigene Dateien auf der Box. Karten mit diesen Dateien spielen auch ohne Internet.</p><div id="sp-b"><p class="leise">Lade …</p></div>`;
  let D = null;
  const laden = async () => {
    try { const r = await fetch('/api/medien', {cache: 'no-store'}); D = await r.json(); } catch (e) { D = {ok: false}; }
    zeichnen();
  };
  const zeichnen = () => {
    const b = $('#sp-b', w);
    if (!D || !D.ok) { b.innerHTML = '<div class="hinweis fehler">Keine Verbindung zur Box.</div>'; return; }
    const sp = D.speicher, voll = sp.gesamt ? 1 - (sp.frei + sp.reserve) / sp.gesamt : 0;
    const frei = D.inhalte.filter(i => !i.karten.length);
    b.innerHTML = `<section class="k"><h2>Platz</h2><div class="balken"><div style="width:${Math.max(2, Math.min(100, voll * 100)).toFixed(1)}%"></div></div>
        <p class="leise klein">Frei: <b>${mb(sp.frei)}</b> · Eigene Dateien: ${mb(sp.belegt)}. Grob 1${NB}GB reicht für 15 bis 20 Stunden Hörbuch.</p>
        ${D.ffmpeg ? '' : '<div class="hinweis fehler">Auf der Box fehlt ffmpeg. Einmal am Pi eingeben: <b>sh ~/peppa-box/software/dienst_einrichten.sh</b></div>'}</section>
      <section class="k"><h2>Inhalte (${D.inhalte.length})</h2>
        ${D.inhalte.length ? `<div class="stapel">${D.inhalte.map(i => { const [art, text] = ZUSTAND[i.zustand] || ['', i.zustand];
          return `<a class="k zeilenlink" href="#/karten/inhalt?k=${esc(i.id)}">${coverBild(i.cover, 'klein', i.titel)}<span class="mt"><b>${esc(i.titel)}</b>
            <span class="leise klein">${i.titel_anzahl} Titel · ${zeit(i.dauer_ms)} · ${mb(i.bytes)} · ${i.karten.length ? (i.karten.length === 1 ? '1 Karte' : i.karten.length + ' Karten') : 'nicht verwendet'}</span>
            <span class="marke ${art}" style="margin-top:4px">${esc(text)}</span></span>${symbol('rechts', 'pfeil')}</a>`; }).join('')}</div>`
          : '<p class="leise">Noch keine eigenen Dateien. Unter Karten → Neue Karte bespielen → „Eigene Dateien“ lädst du welche hoch.</p>'}
        ${frei.length ? `<p class="leise klein">${frei.length} ${frei.length === 1 ? 'Inhalt wird' : 'Inhalte werden'} von keiner Karte benutzt.</p>` : ''}</section>`;
  };
  laden();
  const takt = setInterval(() => { if (document.visibilityState === 'visible') laden(); }, 5000);
  signal.addEventListener('abort', () => clearInterval(takt));
}
