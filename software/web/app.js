// Peppa Box – Eltern-App: Gerüst, Navigation, Seitenwechsel.
// Vier Hauptpunkte unten (Handy) bzw. links (PC): Start, Karten, Einstellungen, Hilfe.
// Jede Funktion ist mit höchstens zwei Klicks erreichbar: Hauptpunkt → (Unterseite).
import {$, S, abo, bus, coverBild, esc, starten, symbol} from './kern.js';

const START = () => import('./start.js'), KARTEN = () => import('./karten.js'), EINST = () => import('./einstellungen.js'), HILFE = () => import('./hilfe.js');
const MEDIEN = () => import('./medien.js');

const NAV = [
  {pfad: 'start', name: 'Start', symbol: 'start'},
  {pfad: 'karten', name: 'Karten', symbol: 'karten'},
  {pfad: 'einstellungen', name: 'Einstellungen', symbol: 'einstellungen'},
  {pfad: 'hilfe', name: 'Hilfe', symbol: 'hilfe'},
];
// nav: welcher Hauptpunkt leuchtet; zurueck: Unterseite mit Zurück-Link
const SEITEN = [
  {pfad: 'start', name: 'Start', nav: 'start', laden: () => START().then(m => m.start)},
  {pfad: 'karten', name: 'Karten', nav: 'karten', laden: () => KARTEN().then(m => m.liste)},
  {pfad: 'karten/neu', name: 'Karte bespielen', nav: 'karten', zurueck: 'karten', laden: () => KARTEN().then(m => m.assistent)},
  {pfad: 'karten/inhalt', name: 'Auf der Box', nav: 'karten', zurueck: 'karten', laden: () => MEDIEN().then(m => m.inhaltSeite)},
  {pfad: 'einstellungen', name: 'Einstellungen', nav: 'einstellungen', laden: () => EINST().then(m => m.menue)},
  {pfad: 'einstellungen/zeiten', name: 'Zeiten', nav: 'einstellungen', zurueck: 'einstellungen', laden: () => EINST().then(m => m.zeiten)},
  {pfad: 'einstellungen/ton', name: 'Lautstärke & Klang', nav: 'einstellungen', zurueck: 'einstellungen', laden: () => EINST().then(m => m.ton)},
  {pfad: 'einstellungen/tasten', name: 'Tasten & Touch', nav: 'einstellungen', zurueck: 'einstellungen', laden: () => EINST().then(m => m.tasten)},
  {pfad: 'einstellungen/etiketten', name: 'Etiketten', nav: 'einstellungen', zurueck: 'einstellungen', laden: () => EINST().then(m => m.etiketten)},
  {pfad: 'einstellungen/software', name: 'Software-Update', nav: 'einstellungen', zurueck: 'einstellungen', laden: () => EINST().then(m => m.software)},
  {pfad: 'einstellungen/speicher', name: 'Speicher', nav: 'einstellungen', zurueck: 'einstellungen', laden: () => MEDIEN().then(m => m.speicherSeite)},
  {pfad: 'einstellungen/wlan', name: 'WLAN', nav: 'einstellungen', zurueck: 'einstellungen', laden: () => EINST().then(m => m.wlan)},
  {pfad: 'einstellungen/zustand', name: 'Zustand der Box', nav: 'einstellungen', zurueck: 'einstellungen', laden: () => EINST().then(m => m.zustand)},
  {pfad: 'hilfe', name: 'Hilfe', nav: 'hilfe', laden: () => HILFE().then(m => m.hilfe)},
];
// Adressen der früheren Fassung (Lesezeichen, Verknüpfung auf dem Handy) führen auf die neue Seite
const FRUEHER = {'zeiten': 'einstellungen/zeiten', 'dev/ton': 'einstellungen/ton', 'dev/bedienung': 'einstellungen/tasten',
                 'dev/etiketten': 'einstellungen/etiketten', 'dev/system': 'einstellungen/software'};

const MELDUNG = {
  offline: 'Keine Verbindung zur Box. Ist sie an und im WLAN?',
  boxfehler: 'Die Box ist erreichbar, meldet aber einen Fehler. Näheres unter Hilfe → Fehlersuche.',
};

function geruest() {
  $('#app').innerHTML = `
    <div id="banner" class="banner versteckt" role="alert"></div>
    <header class="kopf"><a href="#/start" aria-label="Start"><img class="logo" src="/logo.png" alt="Peppa Box"></a><div class="rest" id="chip-kopf"></div></header>
    <aside class="seitenleiste" id="seitenleiste">
      <a href="#/start" aria-label="Start"><img class="logo" src="/logo.png" alt="Peppa Box"></a>
      <nav id="nav-seite" aria-label="Seiten"></nav>
      <div class="unten"><div id="chip-seite"></div><div class="leise klein" id="rechner"></div></div>
    </aside>
    <main class="seite" id="seite" tabindex="-1"></main>
    <nav class="leiste" id="leiste" aria-label="Seiten"></nav>
    <a id="hochband" class="versteckt" href="#/einstellungen/speicher" aria-live="polite"></a>
    <div id="toasts" aria-live="polite"></div>`;
}

function navigation(aktuell) {
  const html = NAV.map(n => `<a href="#/${n.pfad}" ${n.pfad === aktuell.nav ? 'aria-current="page"' : ''}>${symbol(n.symbol)}<span>${n.name}</span></a>`).join('');
  $('#nav-seite').innerHTML = html; $('#leiste').innerHTML = html;
}

// ------------------------------------------------------------ Seitenwechsel

let ende = null;                                                       // beendet Abfragen und Zuhörer der verlassenen Seite
let nummer = 0;
async function zeigen() {
  const pfad = (location.hash.replace(/^#\/?/, '').split('?')[0]) || 'start';
  if (FRUEHER[pfad]) { location.replace('#/' + FRUEHER[pfad]); return; }
  const seite = SEITEN.find(s => s.pfad === pfad) || SEITEN[0];
  if (ende) ende.abort();
  ende = new AbortController();
  const meine = ++nummer;
  navigation(seite);
  document.title = seite.name + ' · Peppa Box';
  const wurzel = $('#seite');
  const oben = seite.zurueck ? SEITEN.find(s => s.pfad === seite.zurueck) : null;
  wurzel.innerHTML = (oben ? `<a class="zurueck" href="#/${oben.pfad}">${symbol('links')}<span>${esc(oben.name)}</span></a>` : '') + '<div id="inhalt"></div>';
  try {
    const rendern = await seite.laden();
    if (meine !== nummer) return;                                      // inzwischen woanders
    await rendern($('#inhalt'), ende.signal);
  } catch (e) {
    console.error(e);
    if (meine === nummer) $('#inhalt').innerHTML = `<div class="hinweis fehler">Diese Seite ließ sich nicht laden (${esc(e.message || e)}). Bitte die Seite neu laden.</div>`;
  }
  if (meine === nummer) window.scrollTo(0, 0);
}

// ------------------------------------------------------------ Kopfzeile: Karte im Fach, Verbindung

function kartenchip() {
  const k = S.karte, d = k && k.laeuft ? k.kartendaten : null;
  let html = '';
  if (d) {
    const titel = d.titel || (d.uri ? 'Karte im Fach' : 'Karte ohne Playlist');
    html = `<a class="chip-karte" href="#/start" title="${esc(titel)}">${d.cover ? coverBild(d.cover, '', '') : '<span class="punkt an" style="margin:8px 0 8px 8px"></span>'}<span>${esc(titel)}</span></a>`;
  }
  const sig = html;
  ['#chip-kopf', '#chip-seite'].forEach(id => { const e = $(id); if (e && e.dataset.sig !== sig) { e.innerHTML = html; e.dataset.sig = sig; } });
}

geruest();
abo(new AbortController().signal, 'karte', kartenchip, false);
bus.addEventListener('verbindung', () => {
  const art = S.offline ? 'offline' : S.boxfehler ? 'boxfehler' : null, b = $('#banner');
  if (art) b.textContent = MELDUNG[art];
  b.classList.toggle('versteckt', !art);
});
bus.addEventListener('zustand', () => { $('#rechner').textContent = S.zustand ? S.zustand.rechner : ''; });
// Hochladen eigener Dateien: kleines Band auf jeder Seite, solange es läuft (das Hochladen geht beim Seitenwechsel weiter)
bus.addEventListener('hochladen', async () => {
  const m = await MEDIEN(), s = m.stand(), b = $('#hochband');
  const auftrag = m.L.auftraege.find(a => a.dateien.some(d => !d.fertig));
  if (!s.offen) { b.classList.add('versteckt'); return; }
  b.href = auftrag ? '#/karten/inhalt?k=' + auftrag.inhalt : '#/einstellungen/speicher';
  b.classList.toggle('fehler', !!m.L.fehler);
  b.textContent = m.L.fehler ? 'Hochladen unterbrochen – antippen' : `Hochladen ${Math.floor(s.anteil * 100)} % · App offen lassen`;
  b.classList.toggle('versteckt', location.hash.startsWith('#/karten/inhalt'));
});
window.addEventListener('hashchange', zeigen);
window.addEventListener('hashchange', () => bus.dispatchEvent(new Event('hochladen')));
starten();
zeigen();
if ('serviceWorker' in navigator && window.isSecureContext) navigator.serviceWorker.register('/sw.js').catch(() => {});
