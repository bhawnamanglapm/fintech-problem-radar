/* Product events (F10.2). Every event goes to our own server, never to another company.
 *
 * Until the person allows analytics, an event is a bare count: its name and page path, with nothing that ties it
 * to this browser or account. If they allow it, a random id kept in this browser goes with each event, and the
 * server adds the account when signed in, so we can count weekly readers and how many come back.
 * Browsers that send Global Privacy Control are treated as a "no" without asking.
 * Only the page path is sent, never the query string: search text and email addresses stay out (F10.2b). */

const CHOICE_KEY = "radar_analytics"; // "yes" or "no"
const VISITOR_KEY = "radar_visitor";
const CHANGED = "radar-analytics-changed";

export type EventName =
  | "page_viewed"
  | "sign_up_started"
  | "account_confirmed"
  | "preferences_saved"
  | "finding_clicked"
  | "vote"
  | "unsubscribe"
  | "prd_exported";

function storage(): Storage | null {
  try {
    return window.localStorage;
  } catch {
    return null; // storage blocked: behave as "no"
  }
}

function gpc(): boolean {
  return (navigator as Navigator & { globalPrivacyControl?: boolean }).globalPrivacyControl === true;
}

/** "yes", "no", or null when the person hasn't chosen (and the browser sends no GPC signal). */
export function analyticsChoice(): "yes" | "no" | null {
  const saved = storage()?.getItem(CHOICE_KEY);
  if (saved === "yes" || saved === "no") return saved;
  return gpc() ? "no" : null;
}

export function setAnalyticsChoice(choice: "yes" | "no" | null) {
  const s = storage();
  if (!s) return;
  if (choice === null) s.removeItem(CHOICE_KEY);
  else s.setItem(CHOICE_KEY, choice);
  if (choice !== "yes") s.removeItem(VISITOR_KEY); // saying no forgets this browser's id
  window.dispatchEvent(new Event(CHANGED));
}

export function onAnalyticsChange(fn: () => void): () => void {
  window.addEventListener(CHANGED, fn);
  return () => window.removeEventListener(CHANGED, fn);
}

function visitorId(): string | undefined {
  const s = storage();
  if (!s) return undefined;
  let id = s.getItem(VISITOR_KEY);
  if (!id) {
    id = crypto.randomUUID();
    s.setItem(VISITOR_KEY, id);
  }
  return id;
}

export function track(name: EventName, extra: { finding_id?: string; useful?: boolean } = {}) {
  const consent = analyticsChoice() === "yes";
  const body = {
    name,
    path: window.location.pathname,
    ...extra,
    consent,
    ...(consent ? { visitor: visitorId() } : {}),
  };
  // Fire and forget: analytics must never slow the page down or show an error.
  void fetch("/api/events", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    keepalive: true,
    credentials: "same-origin",
  }).catch(() => undefined);
}
