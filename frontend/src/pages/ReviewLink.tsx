import { useState } from "react";
import { useLocation } from "react-router-dom";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Check, ExternalLink, Loader2, X } from "lucide-react";
import { Button, buttonVariants } from "@/components/ui/button";
import { PageShell } from "@/components/Layout";
import { MonoLabel } from "@/components/Radar";
import { SourceVerdict } from "@/components/SourceVerdict";
import { apiPost } from "@/lib/api";
import { errorDetail } from "@/lib/auth";
import type { SourceReview } from "@/lib/types";

interface LinkFinding {
  title: string;
  status: "pending" | "published" | "rejected" | "withdrawn";
  severity: number;
  market: string | null;
  summary: string;
  impact: string;
  product_idea: string;
  source_url: string;
  source_name: string;
  published_date: string | null;
  check_reasons: string[];
  source_review: SourceReview | null;
}

/** Where Approve and Reject in the review email land. Opening the page changes nothing: mail scanners open every
 * link, so the decision counts only when the editor presses Confirm. The token comes after the #, which browsers
 * don't send to the server. */
export default function ReviewLinkPage() {
  const params = new URLSearchParams(useLocation().hash.slice(1));
  const token = params.get("t") ?? "";
  const [action, setAction] = useState<"approve" | "reject">(params.get("v") === "reject" ? "reject" : "approve");
  const [reason, setReason] = useState("");
  const page = useQuery({
    queryKey: ["review-link", token],
    queryFn: () => apiPost<LinkFinding>("/review-links/view", { token }),
    enabled: !!token,
    retry: false,
  });
  const decide = useMutation({
    mutationFn: () => apiPost<LinkFinding>("/review-links/decide", { token, action, reason: action === "reject" ? reason : "" }),
  });
  const f = page.data;
  const approve = action === "approve";
  const safeSource = f?.source_url.startsWith("https://") || f?.source_url.startsWith("http://");

  return (
    <PageShell>
      <div className="mx-auto max-w-lg px-5 py-12" data-testid="review-link-page">
        <MonoLabel>Review a finding</MonoLabel>
        {!token || page.isError ? (
          <>
            <h1 className="mt-3 text-2xl font-bold" data-testid="review-link-status">{token ? errorDetail(page.error, "Could not open this finding") : "This link isn't valid"}</h1>
            <p className="mt-2 text-slate-400">Open the newest review email, or sign in and use the review page.</p>
          </>
        ) : !f ? (
          <p className="mt-3 text-slate-400">Loading…</p>
        ) : decide.isSuccess ? (
          <>
            <h1 className="mt-3 text-2xl font-bold" data-testid="review-link-status">{decide.data.status === "published" ? "Approved and published" : "Rejected"}</h1>
            <p className="mt-2 text-slate-400">{f.title}</p>
          </>
        ) : f.status !== "pending" ? (
          <>
            <h1 className="mt-3 text-2xl font-bold" data-testid="review-link-status">Already {f.status}</h1>
            <p className="mt-2 text-slate-400">{f.title}</p>
            <p className="mt-2 text-slate-400">To change it, sign in and use the review page.</p>
          </>
        ) : (
          <>
            <h1 className="mt-3 text-2xl font-bold" data-testid="review-link-title">{f.title}</h1>
            <p className="mt-2 text-sm text-slate-400">{[f.market, `severity ${f.severity}/5`, f.published_date].filter(Boolean).join(" · ")}</p>
            <div className="mt-3"><SourceVerdict review={f.source_review} /></div>
            <p className="mt-4 text-slate-200">{f.summary}</p>
            {f.impact && <p className="mt-3 text-slate-300"><strong>Impact:</strong> {f.impact}</p>}
            {f.product_idea && <p className="mt-3 text-slate-300"><strong>Product idea:</strong> {f.product_idea}</p>}
            {safeSource && (
              <a href={f.source_url} target="_blank" rel="noopener noreferrer" className={`${buttonVariants({ variant: "outline" })} mt-5`} data-testid="review-link-source">
                <ExternalLink className="size-4" /> Read the source
              </a>
            )}
            {f.source_name && <p className="mt-2 text-sm text-slate-400">{f.source_name}</p>}
            {f.check_reasons.length > 0 && (
              <ul className="mt-4 list-disc pl-5 text-sm text-amber-300">
                {f.check_reasons.map((r) => <li key={r}>{r}</li>)}
              </ul>
            )}
            {!approve && (
              <label className="mt-5 block text-sm text-slate-300">
                Reason (optional, never shown publicly)
                <textarea value={reason} onChange={(e) => setReason(e.target.value)} maxLength={1000} rows={2}
                  className="mt-1 w-full rounded-md border border-slate-700 bg-panel p-2 text-base text-slate-100" data-testid="review-link-reason" />
              </label>
            )}
            <div className="mt-6 flex flex-wrap items-center gap-3">
              <Button size="lg" variant={approve ? "default" : "destructive"} onClick={() => decide.mutate()} disabled={decide.isPending} data-testid="review-link-confirm">
                {decide.isPending ? <Loader2 className="size-4 animate-spin" /> : approve ? <Check className="size-4" /> : <X className="size-4" />}
                {approve ? "Confirm: approve and publish" : "Confirm: reject"}
              </Button>
              <Button size="lg" variant="ghost" onClick={() => setAction(approve ? "reject" : "approve")} disabled={decide.isPending} data-testid="review-link-switch">
                {approve ? "Reject instead" : "Approve instead"}
              </Button>
            </div>
            {decide.isError && <p className="mt-3 text-sm text-red-300" role="alert">{errorDetail(decide.error, "Could not save. Try again.")}</p>}
          </>
        )}
      </div>
    </PageShell>
  );
}
