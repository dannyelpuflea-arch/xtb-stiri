/* Service worker: aplicația se deschide și fără internet (cu ultimele date salvate). */
const CACHE = "stiri-live-v1";
const SHELL = ["./", "index.html", "app.js", "manifest.webmanifest", "icons/icon-192.png", "icons/icon-512.png"];
self.addEventListener("install", (e) => { e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL))); self.skipWaiting(); });
self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((k) => Promise.all(k.filter((x) => x !== CACHE).map((x) => caches.delete(x)))));
  self.clients.claim();
});
self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;
  // mereu încearcă internetul întâi, ca datele să fie proaspete; fără internet, folosește copia
  e.respondWith(fetch(e.request).then((r) => {
    if (r.ok) { const copie = r.clone(); const cheie = url.pathname.includes("/data/") ? url.pathname : e.request;
      caches.open(CACHE).then((c) => c.put(cheie, copie)); }
    return r;
  }).catch(() => caches.match(url.pathname.includes("/data/") ? url.pathname : e.request)));
});
self.addEventListener("notificationclick", (e) => { e.notification.close(); e.waitUntil(self.clients.openWindow("./")); });
