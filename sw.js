// Sürümü scripts/surum.py ile güncelle.
const VERSION = 'kpss-alimlari-v1.2.0';
const FILES = [
  'index.html',
  'style.css',
  'match.js',
  'taban.js',
  'app.js',
  'kampus.svg',
  'manrope.woff2',
  'manifest.webmanifest',
  'icon.svg',
  'icon-192.png',
  'icon-512.png',
];
const dataURL = new URL('data.json', self.registration.scope).href;

async function latest(request, cache) {
  try {
    const res = await fetch(request, { cache: 'no-store' });
    if (!res.ok) throw Error('HTTP ' + res.status);
    const data = await res.clone().json();
    if (
      !Array.isArray(data.ilanlar) ||
      !data.ilanlar.some((x) => x?.id && x.kurum && x.unvan && x.bas && x.bit && Array.isArray(x.req))
    )
      throw Error('Liste boş');
    await cache.put(dataURL, res.clone()).catch(() => {});
    return res;
  } catch (error) {
    const old = await cache.match(dataURL);
    if (!old) throw error;
    return new Response(old.body, { headers: { 'Content-Type': 'application/json', 'X-Offline': '1' } });
  }
}

self.addEventListener('install', (event) =>
  event.waitUntil(
    (async () => {
      const cache = await caches.open(VERSION);
      await cache.addAll(
        FILES.map((f) => new Request(new URL(f, self.registration.scope), { cache: 'reload' })),
      );
      const previous = await caches.match(dataURL);
      if (previous?.ok) await cache.put(dataURL, previous);
      await latest(dataURL, cache).catch(() => {});
      await self.skipWaiting();
    })(),
  ),
);

self.addEventListener('activate', (event) =>
  event.waitUntil(
    (async () => {
      for (const k of await caches.keys()) {
        if ((k === 'kpss-v1' || k.startsWith('kpss-alimlari-')) && k !== VERSION) await caches.delete(k);
      }
      await self.clients.claim();
    })(),
  ),
);

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET' || !req.url.startsWith(self.registration.scope)) return;
  const file = req.url.slice(self.registration.scope.length).split(/[?#]/)[0] || 'index.html';
  if (['taban/P3.json', 'taban/P93.json', 'taban/P94.json'].includes(file)) {
    event.respondWith(
      (async () => {
        const cache = await caches.open(VERSION);
        const saved = await cache.match(file);
        if (saved) return saved;
        const response = await fetch(req, { cache: 'no-cache' });
        if (response.ok && response.headers.get('Content-Type')?.includes('json')) {
          await cache.put(file, response.clone()).catch(() => {});
        }
        return response;
      })(),
    );
  } else if (file === 'data.json') {
    event.respondWith(caches.open(VERSION).then((cache) => latest(req, cache)));
  } else if (FILES.includes(file)) {
    event.respondWith(caches.open(VERSION).then(async (cache) => (await cache.match(file)) || fetch(req)));
  }
});
