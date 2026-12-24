import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Link, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useAuth } from "@/lib/auth";
import { ArrowLeft, Building2, CalendarDays, Copy, ExternalLink, Flag, Lightbulb, MapPin, PencilLine, Share2, Users, AlertTriangle } from "lucide-react";
import { toast } from "sonner";
import { Button, buttonVariants } from "@/components/ui/button";
import { PageShell } from "@/components/Layout";
import { CategoryBadge, MonoLabel, SeverityBadge } from "@/components/Radar";
import { ProGate } from "@/components/ProGate";
import { ApiError, apiGet, apiPost } from "@/lib/api";
import { SEVERITY_META } from "@/lib/constants";
import { useMe } from "@/lib/hooks";
import { cn } from "@/lib/utils";
import type { Finding } from "@/lib/types";

function Section({ icon: Icon, title, children, testId }: { icon: typeof Users; title: string; children: React.ReactNode; testId: string }) {
  return (
    <div className="rounded-lg border border-slate-800 bg-panel p-5" data-testid={testId}>
      <p className="flex items-center gap-2 font-mono text-xs uppercase tracking-[0.2em] text-slate-400"><Icon className="size-3.5" />{title}</p>
      <div className="mt-3 text-[15px] leading-relaxed text-slate-300">{children}</div>
    </div>
  );
}

/** "Report an error" (F5.4c): anyone can tell the editors a finding is wrong. */
function ReportError({ findingId }: { findingId: string }) {
  const [open, setOpen] = useState(false);
  const [message, setMessage] = useState("");
  const [email, setEmail] = useState("");
  const send = useMutation({
    mutationFn: () => apiPost<{ received: boolean }>(`/findings/${findingId}/report`, { message: message.trim(), email: email.trim() || null }),
    onSuccess: () => {
      toast.success("Thanks: an editor will check it");
      setOpen(false);
      setMessage("");
      setEmail("");
    },
    onError: (e) => {
      const detail = e instanceof ApiError ? (e.body as { detail?: unknown } | null)?.detail : null;
      toast.error(typeof detail === "string" ? detail : "Could not send the report. Check the email address and try again.");
    },
  });
  const ok = message.trim().length >= 10;
  return (
    <>
      <button type="button" onClick={() => setOpen(true)} className="mt-3 inline-flex items-center gap-1.5 text-xs text-slate-400 hover:text-white" data-testid="finding-report-button">
        <Flag className="size-3.5" /> Report an error
      </button>
      <Dialog open={open} onOpenChange={(o: boolean) => setOpen(o)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Report an error</DialogTitle>
            <DialogDescription>Tell us what is wrong. An editor checks every report and corrects the finding publicly if needed.</DialogDescription>
          </DialogHeader>
          <Textarea value={message} onChange={(e) => setMessage(e.target.value)} maxLength={2000}
                    placeholder="What is wrong, and where did you see the right information?" data-testid="finding-report-message" />
          <Input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Your email (optional, only if you want a reply)" data-testid="finding-report-email" />
          <DialogFooter>
            <Button variant="outline" onClick={() => setOpen(false)}>Cancel</Button>
            <Button disabled={!ok || send.isPending} onClick={() => send.mutate()} data-testid="finding-report-send">Send report</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}

export default function FindingDetail({ demo }: { demo: boolean }) {
  const { id = "" } = useParams();
  const { isSignedIn } = useAuth();
  const me = useMe();
  const canView = demo || !!me.data?.is_pro;
  const [copied, setCopied] = useState(false);
  const q = useQuery({
    queryKey: ["finding", demo, id],
    queryFn: () => apiGet<Finding>(demo ? `/demo/findings/${id}` : `/findings/${id}`),
    enabled: canView,
    retry: (n, e) => !(e instanceof ApiError && [401, 402, 404].includes(e.status)) && n < 2,
  });
  const f = q.isError ? undefined : q.data;
  const back = demo ? "/demo" : "/live";

  const copyIdea = async () => {
    if (!f) return;
    await navigator.clipboard.writeText(`${f.product_idea}\n\n${f.product_idea_detail}`);
    setCopied(true);
    toast.success("Product idea copied");
    setTimeout(() => setCopied(false), 1500);
  };
  const share = async () => {
    await navigator.clipboard.writeText(window.location.href);
    toast.success("Link copied");
  };

  return (
    <PageShell>
      <div className="mx-auto max-w-7xl px-5 pt-8 lg:px-8">
        <Link to={back} className="inline-flex items-center gap-1.5 text-sm text-slate-400 hover:text-white" data-testid="finding-back-link">
          <ArrowLeft className="size-4" /> Back to {demo ? "the demo" : "the live board"}
        </Link>

        {!demo && !canView && !(isSignedIn && me.isPending) && (
          <div className="mt-6">
            <ProGate testId="finding-pro-gate" title="Finding pages are part of Pro" body="Open the full problem story, impact analysis, affected brands, source and an expanded product idea for every finding." />
          </div>
        )}
        {canView && q.isPending && <div className="mt-8 h-80 rounded-lg border border-slate-800 bg-panel animate-pulse" />}
        {canView && q.isError && (
          <p className="mt-10 text-slate-400" data-testid="finding-not-found">This finding could not be found.</p>
        )}

        {f && (
          <article className="mt-6 animate-fade-up" data-testid="finding-detail">
            {demo && <p className="mb-4 inline-block rounded bg-amber-400/10 px-2 py-1 text-xs text-amber-200">Sample demo data</p>}
            <div className="flex flex-wrap items-center gap-2">
              <CategoryBadge category={f.category} testId="finding-category" />
              <SeverityBadge severity={f.severity} testId="finding-severity" />
              <span className="inline-flex items-center gap-1 text-sm text-slate-400" data-testid="finding-region"><MapPin className="size-3.5" />{f.region}</span>
              <span className="inline-flex items-center gap-1 text-sm text-slate-500"><CalendarDays className="size-3.5" />Found {new Date(f.found_at).toLocaleString()}</span>
            </div>
            <h1 className="mt-4 max-w-4xl text-3xl font-bold leading-tight tracking-tight sm:text-4xl" data-testid="finding-title">{f.title}</h1>
            {f.correction_note && (
              <div className="mt-4 max-w-4xl rounded-lg border border-sky-500/30 bg-sky-500/5 p-4 text-sm text-slate-300" data-testid="finding-correction">
                <p className="flex items-center gap-2 font-mono text-xs uppercase tracking-[0.2em] text-sky-300">
                  <PencilLine className="size-3.5" /> Corrected{f.corrected_at ? ` on ${new Date(f.corrected_at).toLocaleDateString()}` : ""}
                </p>
                <p className="mt-2">{f.correction_note}</p>
                <Link to="/corrections" className="mt-2 inline-block text-xs text-sky-400 hover:text-sky-300">All corrections</Link>
              </div>
            )}

            <div className="mt-8 grid gap-6 lg:grid-cols-12">
              <div className="flex flex-col gap-4 lg:col-span-7">
                <Section icon={AlertTriangle} title="The problem" testId="finding-summary"><p>{f.summary}</p></Section>
                <Section icon={Users} title="Impact analysis" testId="finding-impact">
                  {f.impact && <p>{f.impact}</p>}
                  {f.who_affected && <p className="mt-3 text-slate-400"><span className="text-slate-200">Who it hits: </span>{f.who_affected}</p>}
                  <div className="mt-4">
                    <div className="flex gap-1">
                      {[1, 2, 3, 4, 5].map((n) => (
                        <span key={n} className="h-1.5 flex-1 rounded" style={{ background: n <= f.severity ? SEVERITY_META[f.severity].color : "#1E293B" }} />
                      ))}
                    </div>
                    <p className="mt-1.5 font-mono text-[11px] uppercase tracking-widest text-slate-500">Severity {f.severity}/5 · {SEVERITY_META[f.severity].label}</p>
                  </div>
                </Section>
                <Section icon={Building2} title="Affected companies" testId="finding-companies">
                  {f.companies.length ? (
                    <div className="flex flex-wrap gap-2">
                      {f.companies.map((c) => (
                        <Link key={c} to={`${back}?brand=${encodeURIComponent(c)}`} className="rounded-full border border-slate-700 px-3 py-1 text-sm text-slate-200 hover:border-sky-500/50" data-testid={`finding-company-${c}`}>{c}</Link>
                      ))}
                    </div>
                  ) : <p className="text-slate-500">None named.</p>}
                </Section>
                <div className="rounded-lg border border-slate-800 bg-panel p-5" data-testid="finding-source">
                  <p className="font-mono text-xs uppercase tracking-[0.2em] text-slate-400">Source</p>
                  <a href={f.source_url} target="_blank" rel="noreferrer" className="mt-2 inline-flex items-center gap-1.5 break-all text-sky-400 hover:text-sky-300" data-testid="finding-source-link">
                    {f.source_name || f.source_url} <ExternalLink className="size-3.5 shrink-0" />
                  </a>
                  {f.published_date && <p className="mt-1 text-xs text-slate-500">Published {f.published_date}</p>}
                  <p className="mt-3 text-xs text-amber-200/70">Not verified — gathered by an AI model with web search. Check the source before you act.</p>
                  <ReportError findingId={f.id} />
                </div>
              </div>

              <div className="lg:col-span-5">
                <div className="sticky top-24 overflow-hidden rounded-xl border border-emerald-500/30 bg-gradient-to-b from-emerald-500/10 to-panel" data-testid="finding-idea">
                  <div className="p-6">
                    <MonoLabel className="flex items-center gap-2"><Lightbulb className="size-3.5" /> Product opportunity</MonoLabel>
                    <p className="mt-3 font-heading text-xl font-semibold leading-snug text-white" data-testid="finding-idea-title">{f.product_idea}</p>
                    {f.product_idea_detail && <p className="mt-3 text-[15px] leading-relaxed text-slate-300" data-testid="finding-idea-detail">{f.product_idea_detail}</p>}
                    <div className="mt-6 flex flex-wrap gap-2">
                      <Button onClick={copyIdea} className="gap-2" data-testid="finding-copy-idea-button"><Copy className="size-4" />{copied ? "Copied" : "Copy idea"}</Button>
                      <Button variant="outline" onClick={share} className="gap-2" data-testid="finding-share-button"><Share2 className="size-4" />Share</Button>
                    </div>
                  </div>
                </div>
                {demo && (
                  <Link to="/pricing" className={cn(buttonVariants({ variant: "outline" }), "mt-4 w-full")} data-testid="finding-demo-get-pro">Get real findings like this with Pro</Link>
                )}
              </div>
            </div>
          </article>
        )}
      </div>
    </PageShell>
  );
}
