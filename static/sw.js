// Minimal service worker — required for the site to qualify as an installable
// PWA (and to be wrapped as a Play Store app via PWABuilder / Bubblewrap).
// It intentionally does NOT cache pages, so logged-in / dynamic pharmacy pages
// always show fresh data. Bump CACHE_VERSION to force clients to update.
const CACHE_VERSION = "pill-v1";

self.addEventListener("install", (event) => {
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(self.clients.claim());
});

self.addEventListener("fetch", (event) => {
  // Network-first, no offline caching of dynamic content.
  // Presence of this handler is what makes the app installable.
  return;
});