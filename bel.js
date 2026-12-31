"use strict";
// Toont het seintje als de competitie verdergaat, ook als de game dicht is.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", e => e.waitUntil(self.clients.claim()));
self.addEventListener("push", e => e.waitUntil(self.registration.showNotification("Basketbalgame", {body: "Iedereen was klaar. De competitie gaat verder.", icon: "icoon.png", tag: "verder", renotify: true})));
self.addEventListener("notificationclick", e => { e.notification.close(); e.waitUntil((async () => {
  const c = (await self.clients.matchAll({type: "window"}))[0]; if (c) return c.focus();
  const r = await (await caches.open("bel")).match("laatste"); return self.clients.openWindow("./" + (r ? "#samen=" + await r.text() : ""));
})()); });
