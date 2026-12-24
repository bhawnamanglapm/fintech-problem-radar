import { useEffect, useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Bell, BellOff, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { apiGet, apiPost } from "@/lib/api";
import { errorDetail } from "@/lib/auth";

const supported = () => "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;

function keyBytes(key: string): Uint8Array<ArrayBuffer> {
  const raw = atob(key.replace(/-/g, "+").replace(/_/g, "/").padEnd(Math.ceil(key.length / 4) * 4, "="));
  const out = new Uint8Array(new ArrayBuffer(raw.length));
  for (let i = 0; i < raw.length; i += 1) out[i] = raw.charCodeAt(i);
  return out;
}

async function currentSubscription() {
  const reg = await navigator.serviceWorker.getRegistration("/");
  return (await reg?.pushManager.getSubscription()) ?? null;
}

async function turnOn() {
  // Ask first: browsers only show the question right after a tap.
  if ((await Notification.requestPermission()) !== "granted") {
    throw new Error("Notifications are blocked for this site. Allow them in the browser's site settings, then try again.");
  }
  const { key } = await apiGet<{ key: string }>("/admin/push/key");
  await navigator.serviceWorker.register("/sw.js");
  const reg = await navigator.serviceWorker.ready;
  await (await reg.pushManager.getSubscription())?.unsubscribe(); // an old one may use an old key
  const sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: keyBytes(key) });
  await apiPost("/admin/push", sub.toJSON());
  await apiPost("/admin/push/test");
}

async function turnOff() {
  const sub = await currentSubscription();
  if (!sub) return;
  await apiPost("/admin/push/off", { endpoint: sub.endpoint });
  await sub.unsubscribe();
}

/** Turns new-finding notifications on or off for the phone or computer this page is open on. */
export function PushToggle() {
  const [on, setOn] = useState(false);
  useEffect(() => {
    if (supported()) currentSubscription().then((s) => setOn(!!s)).catch(() => {});
  }, []);
  const change = useMutation({
    mutationFn: () => (on ? turnOff() : turnOn()),
    onSuccess: () => {
      setOn(!on);
      toast.success(on ? "Notifications are off on this device" : "On. A test notification is on its way.");
    },
    onError: (e) => toast.error(errorDetail(e, e instanceof Error && !e.message.startsWith("request failed") ? e.message : "Could not change notifications")),
  });
  return (
    <section className="mt-6 rounded-lg border border-slate-800 bg-panel px-5 py-5" data-testid="admin-push">
      <p className="font-mono text-xs uppercase tracking-[0.2em] text-slate-400">Notifications on this device</p>
      <p className="mt-2 text-sm text-slate-400">
        Get each new finding as a notification. On Android and computers, Approve and Reject are on the notification itself and act at once. On iPhone, tap it to open the finding.
      </p>
      {supported() ? (
        <Button className="mt-3" variant={on ? "outline" : "default"} onClick={() => change.mutate()} disabled={change.isPending} data-testid="admin-push-button">
          {change.isPending ? <Loader2 className="size-4 animate-spin" /> : on ? <BellOff className="size-4" /> : <Bell className="size-4" />}
          {on ? "Turn off" : "Turn on"}
        </Button>
      ) : (
        <p className="mt-2 text-sm text-amber-300" data-testid="admin-push-unsupported">
          This browser can't show them. On iPhone: open the site in Safari, tap Share, then Add to Home Screen, and open it from there.
        </p>
      )}
    </section>
  );
}
