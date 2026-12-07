// Hors réseau : l'appli entière est gardée dans le téléphone dès la première ouverture.
// Les appels au PC (autre adresse) ne passent jamais par ici.
const CACHE = "carnet-telephone-2";
const FICHIERS = ["./", "appli.js", "magneto.js", "manifest.webmanifest", "icone-192.png", "icone-512.png",
  "../carnet/static/fonts/caveat.woff2", "../carnet/static/fonts/fell.woff2", "../carnet/static/fonts/fell-italic.woff2"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(FICHIERS)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener("fetch", (e) => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin) return;
  const cle = e.request.mode === "navigate" ? "./" : e.request;
  // la copie gardée tout de suite (en forêt, pas d'attente), et la version du réseau pour la prochaine fois
  e.respondWith(caches.open(CACHE).then(async (c) => {
    const garde = await c.match(cle, {ignoreSearch: true});
    const reseau = fetch(e.request).then((r) => {
      if (r.ok && r.type === "basic") c.put(cle, r.clone());
      return r;
    }).catch(() => garde || Response.error());
    if (garde) { e.waitUntil(reseau.catch(() => {})); return garde; }
    return reseau;
  }));
});
