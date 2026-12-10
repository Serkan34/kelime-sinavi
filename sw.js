// Word Deck: internetsiz çalışma. Sayfayı güncellersen VERSION'ı bir artır.
const VERSION = 'kelime-v91';
const FILES = ['./', './index.html', './data.js', './topics.js', './orig.js', './extra.js', './stories.js', './ipa.js', './telaffuz.js', './sound.js', './manifest.webmanifest', './icon-192.png', './icon-512.png', './icon-maskable-512.png'];

self.addEventListener('install', (e) => {
  // Tarayıcının kendi ara belleğini atla, sunucudaki en yeni dosyaları al
  e.waitUntil(caches.open(VERSION).then((c) => c.addAll(FILES.map((f) => new Request(f, { cache: 'reload' })))).then(() => self.skipWaiting()));
});
self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((ks) => Promise.all(ks.filter((k) => k !== VERSION && k.indexOf('kelime-audio') !== 0 && k !== 'kelime-meta').map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});
// Uygulamanın kendi dosyaları: önce internet (her zaman güncel), internet yoksa ya da çok yavaşsa kayıtlı kopya.
function fetchFresh(u) { return new Request(u, { cache: 'no-cache', credentials: 'same-origin' }); }
function netFirst(req, key, fallback) {
  return new Promise((resolve) => {
    let done = false;
    const finish = (r) => { if (!done && r) { done = true; resolve(r); } };
    const fromCache = () => caches.match(key, { ignoreSearch: true }).then((r) => r || (fallback ? caches.match(fallback) : null));
    const t = setTimeout(() => fromCache().then(finish), 4000);
    fetch(req).then((res) => {
      if (res && res.ok) {
        const copy = res.clone(), path = new URL(key.url).pathname;
        caches.open(VERSION).then((c) => c.keys().then((ks) => Promise.all(ks.filter((k) => new URL(k.url).pathname === path && k.url !== key.url).map((k) => c.delete(k)))).then(() => c.put(key, copy)));
      }
      clearTimeout(t); finish(res);
    }).catch(() => fromCache().then((r) => { clearTimeout(t); finish(r || Response.error()); }));
  });
}
self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  // Doğal ses paketlerini uygulama kendisi saklar
  if (url.pathname.indexOf('/audio/') >= 0) return;
  if (req.mode === 'navigate') {
    e.respondWith(netFirst(fetchFresh(req.url), req, './index.html'));
    return;
  }
  if (url.origin === self.location.origin) {
    e.respondWith(netFirst(new Request(req, { cache: 'no-cache' }), req));
    return;
  }
  // Dış kaynaklar (yazı tipleri): önce kayıtlı kopya
  e.respondWith(caches.match(req).then((r) => r || fetch(req).then((res) => {
    if (res && res.ok) { const copy = res.clone(); caches.open(VERSION).then((c) => c.put(req, copy)); }
    return res;
  })));
});
// Günlük hatırlatma: telefon izin verdiğinde günde bir kez, o gün hiç çalışılmadıysa
function dayOf(d) { return d.getFullYear() + '-' + (d.getMonth() + 1) + '-' + d.getDate(); }
self.addEventListener('periodicsync', (e) => {
  if (e.tag !== 'kelime-hatir') return;
  e.waitUntil(caches.open('kelime-meta').then((c) => c.match('./__meta').then((r) => (r ? r.json() : null)).then((m) => {
    const d = new Date(), day = dayOf(d);
    if (!m || !m.on || m.day === day || m.shown === day) return;
    if (d.getHours() < 10 || d.getHours() > 21) return;
    m.shown = day;
    return c.put('./__meta', new Response(JSON.stringify(m))).then(() =>
      self.registration.showNotification('Word Deck', { body: 'Bugünkü hedefin seni bekliyor. Birkaç dakikalık bir test?', icon: './icon-192.png', badge: './icon-192.png', tag: 'kelime-hatir' }));
  })).catch(() => {}));
});
self.addEventListener('notificationclick', (e) => {
  e.notification.close();
  e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((cs) => {
    for (const c of cs) if ('focus' in c) return c.focus();
    return self.clients.openWindow('./');
  }));
});
