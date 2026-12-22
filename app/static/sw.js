/* Nadir service worker.
 *
 * Caches the app shell and the compiled rule table so the check still works in
 * an emergency room basement with no signal. The decision endpoint is never
 * cached: when the network is gone the page falls back to engine.js, which
 * evaluates the same cached rules.
 */
var CACHE = "nadir-shell-v3";
var ASSETS = [
  "/",
  "/static/styles.css",
  "/static/app.js",
  "/static/engine.js",
  "/static/data/catalog.json",
  "/static/icon.svg",
  "/static/fonts/NotoNaskhArabic-Regular.ttf",
  "/manifest.webmanifest"
];

self.addEventListener("install", function (event) {
  event.waitUntil(
    caches.open(CACHE).then(function (cache) {
      return cache.addAll(ASSETS);
    }).then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener("activate", function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.map(function (key) {
        return key === CACHE ? null : caches.delete(key);
      }));
    }).then(function () { return self.clients.claim(); })
  );
});

self.addEventListener("fetch", function (event) {
  var url = new URL(event.request.url);
  if (event.request.method !== "GET") return;
  if (url.pathname.indexOf("/api/") === 0) return;

  event.respondWith(
    caches.match(event.request).then(function (cached) {
      if (cached) return cached;
      return fetch(event.request).then(function (response) {
        if (response && response.status === 200 && response.type === "basic") {
          var copy = response.clone();
          caches.open(CACHE).then(function (cache) { cache.put(event.request, copy); });
        }
        return response;
      }).catch(function () {
        return caches.match("/");
      });
    })
  );
});
