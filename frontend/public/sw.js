// Phone notifications for editors (backend/lib/push.py). It only shows notifications and handles their buttons;
// it caches nothing, so the site itself always loads fresh.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));

self.addEventListener("push", (event) => {
  const d = event.data ? event.data.json() : {};
  event.waitUntil(self.registration.showNotification(d.title || "Fintech Problem Radar", {
    body: d.body || "",
    tag: d.tag,
    icon: "/apple-touch-icon.png",
    data: { token: d.token },
    actions: d.token ? [{ action: "approve", title: "Approve" }, { action: "reject", title: "Reject" }] : [],
  }));
});

async function decide(token, action, tag) {
  let title = "Could not save that";
  let body = "Tap to open the finding and try again.";
  let done = false;
  try {
    const res = await fetch("/api/review-links/decide", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token, action }),
    });
    const data = await res.json().catch(() => ({}));
    if (res.ok) {
      done = true;
      title = action === "approve" ? "Approved and published" : "Rejected";
      body = data.title || "";
    } else if (typeof data.detail === "string") {
      body = data.detail;
    }
  } catch {
    // offline: keep the message above
  }
  await self.registration.showNotification(title, {
    body, tag, icon: "/apple-touch-icon.png", silent: true, data: done ? {} : { token },
  });
}

self.addEventListener("notificationclick", (event) => {
  const { token } = event.notification.data || {};
  const tag = event.notification.tag;
  event.notification.close();
  if (token && (event.action === "approve" || event.action === "reject")) {
    event.waitUntil(decide(token, event.action, tag));
  } else {
    event.waitUntil(self.clients.openWindow(token ? `/review-link#t=${token}` : "/admin/review"));
  }
});
