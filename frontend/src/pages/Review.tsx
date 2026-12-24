import { useEffect, useState } from "react";
import { Link, Navigate } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ExternalLink } from "lucide-react";
import { toast } from "sonner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { PageShell } from "@/components/Layout";
import { MonoLabel } from "@/components/Radar";
import { ApiError, apiGet, apiPatch, apiPost } from "@/lib/api";
import { CATEGORIES, CATEGORY_META } from "@/lib/constants";
import { useMe } from "@/lib/hooks";
import type { Confidence, ErrorReport, FindingEdit, Market, ReviewDetail, ReviewItem, ReviewQueue, Status } from "@/lib/types";

const STATUSES: Status[] = ["pending", "published", "rejected", "withdrawn"];
const MARKETS: Market[] = ["India", "US", "UK", "EU", "Singapore", "Global"];
const CONFIDENCES: Confidence[] = ["official", "reported", "user_complaint"];
const MIN_REASON = 3;
const MIN_CORRECTION = 10;
type Action = "approve" | "reject" | "withdraw";

const fmt = (iso: string | null) => (iso ? new Date(iso).toLocaleString() : "—");

function errorText(e: unknown): string {
  if (e instanceof ApiError) {
    const detail = (e.body as { detail?: unknown } | null)?.detail;
    if (typeof detail === "string") return detail;
    if (e.status === 409) return "Someone else changed this finding; it has been reloaded";
  }
  return "Could not save the change";
}

function CheckResults({ f }: { f: ReviewItem }) {
  return (
    <div className="space-y-3 text-sm" data-testid="review-check-results">
      {f.check_reasons.length > 0 && (
        <div>
          <p className="font-mono text-xs uppercase tracking-[0.2em] text-amber-400">Why it waits</p>
          <ul className="mt-1 list-disc pl-5 text-slate-300">{f.check_reasons.map((r) => <li key={r}>{r}</li>)}</ul>
        </div>
      )}
      <p><span className="text-slate-500">Source check:</span> {f.source_check ? `${f.source_check.outcome}: ${f.source_check.reason}` : "not run"}
        {f.source_check?.page_date && <span className="text-slate-500"> (page dated {f.source_check.page_date})</span>}</p>
      <p><span className="text-slate-500">Claim check:</span> {f.claim_check ? `${f.claim_check.outcome}: ${f.claim_check.reason}` : "not run"}</p>
      {f.claim_check?.problems.length ? (
        <ul className="list-disc pl-5 text-slate-300">
          {f.claim_check.problems.map((p, i) => <li key={i}><b>{p.field}</b>: "{p.claim}" ({p.why})</li>)}
        </ul>
      ) : null}
      {f.sensitive && (
        <p className="text-red-300">Sensitive: {f.sensitive.types.join(", ")} (found by {f.sensitive.found_by.join(" and ")}
          {f.sensitive.words.length ? `; words: ${f.sensitive.words.join(", ")}` : ""})</p>
      )}
    </div>
  );
}

function EditForm({ f, onSaved }: { f: ReviewItem; onSaved: () => void }) {
  const [draft, setDraft] = useState<FindingEdit>({ reason: "" });
  useEffect(() => setDraft({ reason: "" }), [f.id]);
  const value = <K extends keyof FindingEdit>(k: K, fallback: FindingEdit[K]) => (draft[k] ?? fallback) as FindingEdit[K];
  const set = (patch: Partial<FindingEdit>) => setDraft((d) => ({ ...d, ...patch }));
  const changed = Object.keys(draft).some((k) => k !== "reason" && k !== "correction");
  const wasPublic = !!f.published_at;  // readers may have seen it: the API asks for a public correction note (F5.4a)
  const noteOk = !wasPublic || (draft.correction ?? "").trim().length >= MIN_CORRECTION;
  const save = useMutation({
    mutationFn: () => apiPatch<ReviewItem>(`/admin/findings/${f.id}`, draft),
    onSuccess: () => {
      toast.success("Saved");
      setDraft({ reason: "" });
      onSaved();
    },
    onError: (e) => toast.error(errorText(e)),
  });
  const field = "mt-1 w-full rounded-md border border-slate-700 bg-slate-950 px-2 py-1.5 text-sm text-slate-100";
  return (
    <form className="space-y-3" onSubmit={(e) => { e.preventDefault(); save.mutate(); }} data-testid="review-edit-form">
      <label className="block text-sm text-slate-400">Title
        <Input value={value("title", f.title)} onChange={(e) => set({ title: e.target.value })} data-testid="review-edit-title" />
      </label>
      <label className="block text-sm text-slate-400">Summary
        <Textarea value={value("summary", f.summary)} onChange={(e) => set({ summary: e.target.value })} data-testid="review-edit-summary" />
      </label>
      <label className="block text-sm text-slate-400">Impact
        <Textarea value={value("impact", f.impact)} onChange={(e) => set({ impact: e.target.value })} />
      </label>
      <div className="grid gap-3 sm:grid-cols-2">
        <label className="block text-sm text-slate-400">Who is affected
          <Input value={value("who_affected", f.who_affected)} onChange={(e) => set({ who_affected: e.target.value })} />
        </label>
        <label className="block text-sm text-slate-400">Companies (comma-separated)
          <Input value={(value("companies", f.companies) ?? []).join(", ")}
                 onChange={(e) => set({ companies: e.target.value.split(",").map((c) => c.trim()) })} />
        </label>
        <label className="block text-sm text-slate-400">Buyer
          <Input value={value("buyer", f.buyer ?? "") ?? ""} onChange={(e) => set({ buyer: e.target.value })} data-testid="review-edit-buyer" />
        </label>
        <label className="block text-sm text-slate-400">Product idea
          <Input value={value("product_idea", f.product_idea)} onChange={(e) => set({ product_idea: e.target.value })} />
        </label>
        <label className="block text-sm text-slate-400">Category
          <select className={field} value={value("category", f.category)} onChange={(e) => set({ category: e.target.value as FindingEdit["category"] })}>
            {CATEGORIES.map((c) => <option key={c} value={c}>{CATEGORY_META[c].label}</option>)}
          </select>
        </label>
        <label className="block text-sm text-slate-400">Severity
          <select className={field} value={value("severity", f.severity)} onChange={(e) => set({ severity: Number(e.target.value) })}>
            {[1, 2, 3, 4, 5].map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
        </label>
        <label className="block text-sm text-slate-400">Market
          <select className={field} value={value("market", f.market ?? undefined) ?? ""} onChange={(e) => set({ market: e.target.value as Market })} data-testid="review-edit-market">
            {!f.market && <option value="">Not set</option>}
            {MARKETS.map((m) => <option key={m} value={m}>{m}</option>)}
          </select>
        </label>
        <label className="block text-sm text-slate-400">Confidence
          <select className={field} value={value("confidence", f.confidence ?? undefined) ?? ""} onChange={(e) => set({ confidence: e.target.value as Confidence })}>
            {!f.confidence && <option value="">Not set</option>}
            {CONFIDENCES.map((c) => <option key={c} value={c}>{c.replace("_", " ")}</option>)}
          </select>
        </label>
      </div>
      <label className="block text-sm text-slate-400">Why you're changing it (kept in the history)
        <Input value={draft.reason} onChange={(e) => set({ reason: e.target.value })} data-testid="review-edit-reason" />
      </label>
      {wasPublic && (
        <label className="block text-sm text-slate-400">Public correction note: readers see this on the finding and on the corrections page
          <Textarea value={draft.correction ?? ""} onChange={(e) => set({ correction: e.target.value })}
                    placeholder="e.g. The summary said one day; the source says two days." data-testid="review-edit-correction" />
        </label>
      )}
      <Button type="submit" variant="outline" disabled={!changed || !noteOk || draft.reason.trim().length < MIN_REASON || save.isPending} data-testid="review-edit-save">
        Save changes
      </Button>
    </form>
  );
}

function Reports({ reports, onResolved }: { reports: ErrorReport[]; onResolved: () => void }) {
  const resolve = useMutation({
    mutationFn: (id: string) => apiPost<ErrorReport>(`/admin/reports/${id}/resolve`, { note: "" }),
    onSuccess: () => { toast.success("Report resolved"); onResolved(); },
    onError: (e) => { toast.error(errorText(e)); onResolved(); },
  });
  if (reports.length === 0) return null;
  return (
    <section data-testid="review-reports">
      <p className="font-mono text-xs uppercase tracking-[0.2em] text-slate-400">Readers' error reports</p>
      <ul className="mt-2 space-y-2">
        {reports.map((r) => (
          <li key={r.id} className="rounded-md border border-slate-800 p-3 text-sm" data-testid={`review-report-${r.id}`}>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-mono text-xs text-slate-500">{fmt(r.at)}{r.email ? ` · ${r.email}` : ""}</span>
              {r.status === "open"
                ? <Button size="sm" variant="outline" disabled={resolve.isPending} onClick={() => resolve.mutate(r.id)} data-testid="review-report-resolve">Mark resolved</Button>
                : <Badge variant="outline">resolved by {r.resolved_by}</Badge>}
            </div>
            <p className="mt-1 whitespace-pre-wrap text-slate-300">{r.message}</p>
          </li>
        ))}
      </ul>
    </section>
  );
}

function ReasonDialog({ action, onClose, onConfirm, busy }: { action: Action | null; onClose: () => void; onConfirm: (reason: string) => void; busy: boolean }) {
  const [reason, setReason] = useState("");
  useEffect(() => setReason(""), [action]);
  const needed = action === "reject" || action === "withdraw";
  const ok = !needed || reason.trim().length >= MIN_REASON;
  const title = action === "approve" ? "Publish this finding?" : action === "reject" ? "Reject this finding?" : "Withdraw this finding?";
  return (
    <Dialog open={action !== null} onOpenChange={(open: boolean) => !open && onClose()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{title}</DialogTitle>
          <DialogDescription>
            {needed ? "Say why. The reason is kept in the history and is never shown publicly." : "Optionally note what you checked."}
          </DialogDescription>
        </DialogHeader>
        <Textarea aria-label={needed ? "Reason (required)" : "Note (optional)"} value={reason} onChange={(e) => setReason(e.target.value)} placeholder={needed ? "Reason (required)" : "Note (optional)"} data-testid="review-reason-input" />
        <DialogFooter>
          <Button variant="ghost" onClick={onClose}>Cancel</Button>
          <Button variant={action === "approve" ? "default" : "destructive"} disabled={!ok || busy} onClick={() => onConfirm(reason.trim())} data-testid="review-reason-confirm">
            {action === "approve" ? "Publish" : action === "reject" ? "Reject" : "Withdraw"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function Detail({ id, onChanged }: { id: string; onChanged: () => void }) {
  const qc = useQueryClient();
  const detail = useQuery({ queryKey: ["review-detail", id], queryFn: () => apiGet<ReviewDetail>(`/admin/findings/${id}`) });
  const [action, setAction] = useState<Action | null>(null);
  const refresh = () => {
    qc.invalidateQueries({ queryKey: ["review-detail", id] });
    onChanged();
  };
  const act = useMutation({
    mutationFn: ({ a, reason }: { a: Action; reason: string }) => apiPost<ReviewItem>(`/admin/findings/${id}/${a}`, { reason }),
    onSuccess: (_, { a }) => {
      toast.success(a === "approve" ? "Published" : a === "reject" ? "Rejected" : "Withdrawn");
      setAction(null);
      refresh();
    },
    onError: (e) => {
      toast.error(errorText(e));
      refresh();
    },
  });
  const f = detail.data?.finding;
  const history = detail.data?.history ?? [];
  const reports = detail.data?.reports ?? [];
  if (!f) return <p className="p-6 text-slate-500">{detail.isError ? "Could not load this finding." : "Loading…"}</p>;
  return (
    <div className="space-y-6 p-6" data-testid="review-detail">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <Badge variant="outline">{f.status}</Badge>
          <h2 className="mt-2 text-xl font-semibold text-white">{f.title}</h2>
          <p className="mt-1 text-sm text-slate-400">{CATEGORY_META[f.category].label} · severity {f.severity} · {f.market ?? "no market"} · found {fmt(f.found_at)}</p>
        </div>
        <div className="flex gap-2">
          {f.status !== "published" && <Button onClick={() => setAction("approve")} data-testid="review-approve-button">Approve</Button>}
          {f.status === "pending" && <Button variant="destructive" onClick={() => setAction("reject")} data-testid="review-reject-button">Reject</Button>}
          {f.status === "published" && <Button variant="destructive" onClick={() => setAction("withdraw")} data-testid="review-withdraw-button">Withdraw</Button>}
        </div>
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <section className="space-y-3">
          <a href={f.source_url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 text-sky-400 hover:underline" data-testid="review-source-link">
            {f.source_name || f.source_url} <ExternalLink className="size-3.5" />
          </a>
          {f.extra_sources.length > 0 && <p className="text-xs text-slate-500">Also: {f.extra_sources.map((s) => s.name).join(", ")}</p>}
          <CheckResults f={f} />
        </section>
        <section><EditForm f={f} onSaved={refresh} /></section>
      </div>
      {f.correction_note && (
        <p className="rounded-md border border-sky-500/30 bg-sky-500/5 p-3 text-sm text-slate-300" data-testid="review-correction-note">
          <span className="text-sky-300">Public correction{f.corrected_at ? ` (${fmt(f.corrected_at)})` : ""}: </span>{f.correction_note}
        </p>
      )}
      <Reports reports={reports} onResolved={refresh} />
      <section>
        <p className="font-mono text-xs uppercase tracking-[0.2em] text-slate-400">History</p>
        {history.length === 0 ? <p className="mt-2 text-sm text-slate-500">No changes yet.</p> : (
          <ul className="mt-2 space-y-1 text-sm text-slate-300" data-testid="review-history">
            {history.map((h) => (
              <li key={h.id}>
                <span className="font-mono text-xs text-slate-500">{fmt(h.at)}</span> {h.by}: {h.action}
                {h.action === "edit" ? ` (${Object.keys(h.changes).join(", ")})` : ` (${h.from_status} → ${h.to_status})`}
                {h.reason && <span className="text-slate-500">: {h.reason}</span>}
              </li>
            ))}
          </ul>
        )}
      </section>
      <ReasonDialog action={action} onClose={() => setAction(null)} busy={act.isPending} onConfirm={(reason) => action && act.mutate({ a: action, reason })} />
    </div>
  );
}

export default function Review() {
  const me = useMe();
  const qc = useQueryClient();
  const isAdmin = me.data?.role === "admin";
  const [status, setStatus] = useState<Status>("pending");
  const [selected, setSelected] = useState<string | null>(null);
  const queue = useQuery({
    queryKey: ["review-queue", status],
    queryFn: () => apiGet<ReviewQueue>(`/admin/review?status=${status}`),
    enabled: isAdmin,
  });
  const changed = () => {
    qc.invalidateQueries({ queryKey: ["review-queue"] });
    qc.invalidateQueries({ queryKey: ["review-count"] });
  };

  if (me.data && !isAdmin) return <Navigate to="/" replace />;

  return (
    <PageShell>
      <div className="mx-auto max-w-7xl px-5 pt-10 lg:px-8">
        <MonoLabel>Admin</MonoLabel>
        <div className="mt-2 flex flex-wrap items-end justify-between gap-4">
          <h1 className="text-4xl font-bold tracking-tight">Review findings</h1>
          <Link to="/admin" className="text-sm text-slate-400 hover:text-white">Back to radar control</Link>
        </div>
        <p className="mt-2 text-slate-400">Findings that did not pass every check wait here. Nothing pending is shown publicly.</p>
        <div className="mt-6 flex flex-wrap gap-2" data-testid="review-status-tabs">
          {STATUSES.map((s) => (
            <Button key={s} size="sm" variant={s === status ? "default" : "outline"} onClick={() => { setStatus(s); setSelected(null); }} data-testid={`review-tab-${s}`}>
              {s} {queue.data ? `(${queue.data.counts[s] ?? 0})` : ""}
            </Button>
          ))}
        </div>
        <div className="mt-4 grid gap-4 lg:grid-cols-[22rem_1fr]">
          <ul className="max-h-[70vh] overflow-y-auto rounded-lg border border-slate-800 bg-panel" data-testid="review-list">
            {queue.data?.items.map((f) => (
              <li key={f.id}>
                <button type="button" onClick={() => setSelected(f.id)} data-testid={`review-item-${f.id}`}
                        className={`w-full border-b border-slate-800 px-4 py-3 text-left hover:bg-slate-900 ${selected === f.id ? "bg-slate-900" : ""}`}>
                  <p className="text-sm font-medium text-slate-100">{f.title}</p>
                  <p className="mt-1 text-xs text-slate-500">{CATEGORY_META[f.category].label} · {fmt(f.found_at)}</p>
                  {f.check_reasons[0] && <p className="mt-1 truncate text-xs text-amber-400">{f.check_reasons[0]}</p>}
                </button>
              </li>
            ))}
            {queue.data?.items.length === 0 && <li className="p-4 text-sm text-slate-500">Nothing {status}.</li>}
          </ul>
          <div className="rounded-lg border border-slate-800 bg-panel">
            {selected ? <Detail id={selected} onChanged={changed} /> : <p className="p-6 text-slate-500">Pick a finding to review it.</p>}
          </div>
        </div>
      </div>
    </PageShell>
  );
}
