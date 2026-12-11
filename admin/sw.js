// 모여펫 관리 앱: 휴대폰 홈 화면 설치용. 늘 새 화면을 먼저 받고, 인터넷이 끊겼을 때만 마지막으로 본 화면을 보여 준다.
const C = "mp-admin-v1";
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", e => e.waitUntil(self.clients.claim()));
self.addEventListener("fetch", e => {
  const r = e.request;
  if (r.method !== "GET" || r.mode !== "navigate" || new URL(r.url).origin !== location.origin) return;
  e.respondWith(fetch(r).then(res => {
    if (res.ok) { const copy = res.clone(); caches.open(C).then(c => c.put(r, copy)); }
    return res;
  }).catch(() => caches.match(r).then(m => m || Response.error())));
});
