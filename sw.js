const C = "bcnsos-v7";
const CORE = ["./", "index.html", "data/places.js?v=7", "manifest.json?v=7"];

self.addEventListener("install", (e) => {
  e.waitUntil(
    caches.open(C)
      .then((c) => c.addAll(CORE))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((ks) => Promise.all(ks.filter((k) => k !== C).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

// Network-first for everything same-origin (HTML, data, manifest):
// cache is only an offline fallback, so a stale places.js can never
// be mixed with a new index.html. Cross-origin (map tiles, Leaflet)
// goes straight to network.
self.addEventListener("fetch", (e) => {
  if (e.request.method !== "GET") return;
  const url = new URL(e.request.url);
  if (url.origin !== location.origin) return;
  e.respondWith(
    fetch(e.request, { cache: "no-cache" })
      .then((r) => {
        if (r.ok) {
          const cp = r.clone();
          caches.open(C).then((c) => c.put(e.request, cp));
        }
        return r;
      })
      .catch(() => caches.match(e.request, { ignoreSearch: true }))
  );
});
