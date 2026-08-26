// GroundingSense 경보용 서비스 워커.
// 앱을 닫아도, 화면이 꺼져 있어도 이 워커가 살아 있다가 잠금화면에 경보를 띄운다.
const VERSION = "gs-care-1";

self.addEventListener("install", (e) => { self.skipWaiting(); });
self.addEventListener("activate", (e) => { e.waitUntil(self.clients.claim()); });

self.addEventListener("push", (event) => {
  let d = {};
  try { d = event.data ? event.data.json() : {}; } catch { d = { title: "GroundingSense", body: event.data ? event.data.text() : "" }; }
  const critical = d.type === "fall" || d.type === "emergency";
  const title = d.title || "GroundingSense";
  const options = {
    body: d.body || "",
    tag: critical ? "gs-fall" : "gs-" + (d.type || "info"),
    renotify: true,
    requireInteraction: critical,
    silent: false,
    vibrate: critical ? [500, 200, 500, 200, 500, 200, 500] : [200],
    badge: "/icons/badge.png",
    icon: "/icons/icon-192.png",
    timestamp: (d.t ? d.t * 1000 : Date.now()),
    data: { url: d.url || "/", type: d.type, alert: d.alert || null, checkin: d.checkin || null, siren: !!d.siren },
    actions: critical
      ? [{ action: "ack", title: "괜찮아요" }, { action: "open", title: "지금 확인" }]
      : d.checkin
        ? [{ action: "checkin_ok", title: "괜찮아요" }, { action: "open", title: "열기" }]
        : [{ action: "open", title: "열기" }],
  };

  event.waitUntil((async () => {
    await self.registration.showNotification(title, options);
    // 앱이 열려 있으면 화면 경보와 사이렌도 같이 울린다.
    const clients = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
    for (const c of clients) c.postMessage({ gs: "push", payload: d });
  })());
});

self.addEventListener("notificationclick", (event) => {
  const data = event.notification.data || {};
  event.notification.close();

  if (event.action === "checkin_ok" && data.checkin) {
    event.waitUntil(fetch("/api/checkin", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id: data.checkin, answer: "괜찮습니다" }),
    }).catch(() => {}));
    return;
  }

  if (event.action === "ack" && data.alert) {
    event.waitUntil(fetch(`/api/alerts/${data.alert}/ack`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ by: "잠금화면" }),
    }).catch(() => {}));
    return;
  }

  const url = data.url || "/";
  event.waitUntil((async () => {
    const clients = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
    for (const c of clients) {
      if ("focus" in c) { c.postMessage({ gs: "open", url }); return c.focus(); }
    }
    return self.clients.openWindow(url);
  })());
});

self.addEventListener("pushsubscriptionchange", (event) => {
  // 브라우저가 구독을 새로 발급하면 서버에 다시 올린다.
  event.waitUntil((async () => {
    try {
      const res = await fetch("/api/push/key");
      const { key } = await res.json();
      if (!key) return;
      const sub = await self.registration.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: Uint8Array.from(atob(key.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0)),
      });
      await fetch("/api/push/subscribe", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(sub.toJSON()),
      });
    } catch { /* 다음에 앱을 열 때 다시 등록된다 */ }
  })());
});
