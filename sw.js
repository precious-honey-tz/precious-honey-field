/* Precious Honey Field service worker: keeps the app itself on the phone so it opens without network.
   Data is not cached here (the app keeps its own offline store); Supabase calls always go to the network. */
const VERSION = 'ph-field-v1';
const SHELL = ['/', '/index.html', '/config.js', '/shim.js', '/ui.css', '/ui2.css', '/ui.js', '/ui2.js', '/manifest.webmanifest',
  '/icons/icon-192.png', '/icons/icon-512.png', '/icons/apple-touch-icon.png',
  'https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2/dist/umd/supabase.js',
  'https://cdn.jsdelivr.net/npm/qrcode-generator@1.4.4/qrcode.js'];
self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSION).then(c => Promise.all(SHELL.map(u => c.add(new Request(u, { cache: 'reload' })).catch(() => null)))).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== VERSION).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
const timeout = (p, ms) => new Promise((res, rej) => { const t = setTimeout(() => rej(new Error('timeout')), ms); p.then(v => { clearTimeout(t); res(v); }, e => { clearTimeout(t); rej(e); }); });
self.addEventListener('fetch', e => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== 'GET') return;
  if (url.hostname.endsWith('supabase.co')) return;                       // data and sign-in: never from cache
  const isCdn = url.hostname === 'cdn.jsdelivr.net' || url.hostname === 'fonts.googleapis.com' || url.hostname === 'fonts.gstatic.com';
  if (isCdn) {                                                            // libraries and fonts: cache first
    e.respondWith(caches.match(req).then(hit => hit || fetch(req).then(r => { const cp = r.clone(); caches.open(VERSION).then(c => c.put(req, cp)); return r; })));
    return;
  }
  if (url.origin !== self.location.origin) return;
  // the app: network first so updates arrive, the saved copy when there is no network
  const key = req.mode === 'navigate' ? '/index.html' : req;
  e.respondWith(timeout(fetch(req), 6000).then(r => { if (r.ok) { const cp = r.clone(); caches.open(VERSION).then(c => c.put(key, cp)); } return r; })
    .catch(() => caches.match(key).then(hit => hit || caches.match('/index.html'))));
});
