import { useEffect, useState } from "react";
import { VoteBox } from "@/components/VoteBox";
import { SaveFindingButton } from "@/components/SaveFindingButton";
import { useMutation } from "@tanstack/react-query";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Link, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, BadgeCheck, Building2, CalendarClock, CalendarDays, Copy, Download, ExternalLink, FileText, Flag, History, Lightbulb, MapPin, PencilLine, Share2, Sparkles, Users, AlertTriangle, Wrench } from "lucide-react";
import { toast } from "sonner";
import { Button, buttonVariants } from "@/components/ui/button";
import { PageShell } from "@/components/Layout";
import { CategoryBadge, MonoLabel, SeverityBadge } from "@/components/Radar";
import { ProGate } from "@/components/ProGate";
import { track } from "@/lib/analytics";
import { ApiError, apiGet, apiPost } from "@/lib/api";
import { CONFIDENCE_META, KEY_DATE_LABELS, SEVERITY_META } from "@/lib/constants";
import { useBoardAccess } from "@/lib/hooks";
import { cn } from "@/lib/utils";
import type { Finding, PrdDraft, RelatedFinding, SeenBefore } from "@/lib/types";

/** Marks text written by the AI model, not taken from the source (F6.3c). */
function AiLabel({ what, testId }: { what: string; testId?: string }) {
  return (
    <span className="ml-auto inline-flex items-center gap-1 rounded-full border border-slate-700 px-2 py-0.5 font-sans text-[11px] normal-case tracking-normal text-slate-400" data-testid={testId}>
      <Sparkles className="size-3" /> {what}
    </span>
  );
}

function Section({ icon: Icon, title, children, testId, ai }: { icon: typeof Users; title: string; children: React.ReactNode; testId: string; ai?: string }) {
  return (
    <div className="rounded-lg border border-slate-800 bg-panel p-5" data-testid={testId}>
      <p className="flex items-center gap-2 font-mono text-xs uppercase tracking-[0.2em] text-slate-400"><Icon className="size-3.5" />{title}{ai && <AiLabel what={ai} />}</p>
      <div className="mt-3 text-[15px] leading-relaxed text-slate-300">{children}</div>
    </div>
  );
}

/** "Seen before" (F13.1c): other published findings about the same underlying problem, and where it happened. */
/** F14.1c: a starting PRD made on the server from this finding's saved fields only (backend/lib/prd.py). */
function PrdDraftBox({ id, demo }: { id: string; demo: boolean }) {
  const [busy, setBusy] = useState<"copy" | "download" | null>(null);
  const run = async (kind: "copy" | "download") => {
    setBusy(kind);
    try {
      const draft = await apiGet<PrdDraft>(demo ? `/demo/findings/${id}/prd` : `/findings/${id}/prd`);
      if (kind === "copy") {
        await navigator.clipboard.writeText(draft.markdown);
        toast.success("PRD draft copied as Markdown");
      } else {
        const href = URL.createObjectURL(new Blob([draft.markdown], { type: "text/markdown;charset=utf-8" }));
        const a = document.createElement("a");
        a.href = href;
        a.download = draft.filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        setTimeout(() => URL.revokeObjectURL(href), 1000);
        toast.success(`Downloaded ${draft.filename}`);
      }
      track("prd_exported", { finding_id: id });
    } catch (e) {
      toast.error(e instanceof ApiError && e.status === 404 ? "This finding is no longer published." : "Could not make the PRD draft. Try again.");
    } finally {
      setBusy(null);
    }
  };
  return (
    <div className="mt-6 border-t border-emerald-500/20 pt-4" data-testid="finding-prd">
      <p className="flex items-center gap-2 text-sm text-slate-300"><FileText className="size-3.5" /> PRD draft</p>
      <p className="mt-1 text-xs leading-relaxed text-slate-500">
        A starting document made from this finding only. Facts link to the source, AI suggestions are marked
        <span className="text-slate-300"> Assumption</span>, and questions to answer are marked <span className="text-slate-300">To check</span>.
      </p>
      <div className="mt-3 flex flex-wrap gap-2">
        <Button variant="outline" size="sm" disabled={busy !== null} onClick={() => run("copy")} data-testid="finding-prd-copy">
          <Copy className="size-3.5" />{busy === "copy" ? "Copying…" : "Copy as Markdown"}
        </Button>
        <Button variant="outline" size="sm" disabled={busy !== null} onClick={() => run("download")} data-testid="finding-prd-download">
          <Download className="size-3.5" />{busy === "download" ? "Preparing…" : "Download .md"}
        </Button>
      </div>
    </div>
  );
}

function SeenBeforeBox({ id, demo }: { id: string; demo: boolean }) {
  const q = useQuery({
    queryKey: ["seen-before", demo, id],
    queryFn: () => apiGet<SeenBefore>(demo ? `/demo/findings/${id}/seen-before` : `/findings/${id}/seen-before`),
    retry: false,
  });
  const s = q.isError ? undefined : q.data;
  if (!s?.problem || s.total < 2) return null;
  const base = demo ? "/demo/finding" : "/finding";
  const list = (items: RelatedFinding[], label: string, testId: string) => (
    <div className="mt-3">
      <p className="text-sm text-slate-400">{label}</p>
      <ul className="mt-1 space-y-1.5" data-testid={testId}>
        {items.map((r) => (
          <li key={r.id} className="text-sm">
            <Link to={`${base}/${r.id}`} className="text-sky-400 hover:text-sky-300" data-testid={`finding-seen-before-item-${r.id}`}>{r.title}</Link>
            <span className="text-slate-500"> · {r.market ?? "market not given"} · found {new Date(r.found_at).toLocaleDateString()}</span>
          </li>
        ))}
      </ul>
    </div>
  );
  return (
    <Section icon={History} title={s.earlier.length ? "Seen before" : "Seen again since"} testId="finding-seen-before" ai="Linked by AI or an editor">
      <p>
        This problem has come up in <span className="text-slate-100">{s.total} findings</span>
        {s.markets.length > 0 && <> across <span className="text-slate-100" data-testid="finding-seen-before-markets">{s.markets.join(", ")}</span></>}:
        {" "}<span className="text-slate-100" data-testid="finding-seen-before-problem">{s.problem}</span>.
      </p>
      {s.earlier.length > 0 && list(s.earlier, "Earlier", "finding-seen-before-earlier")}
      {s.later.length > 0 && list(s.later, "Since then", "finding-seen-before-later")}
    </Section>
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
          <Textarea aria-label="What is wrong" value={message} onChange={(e) => setMessage(e.target.value)} maxLength={2000}
                    placeholder="What is wrong, and where did you see the right information?" data-testid="finding-report-message" />
          <Input type="email" aria-label="Your email (optional)" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Your email (optional, only if you want a reply)" data-testid="finding-report-email" />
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
  const access = useBoardAccess();
  const canView = demo || access.allowed;
  const [copied, setCopied] = useState(false);
  const q = useQuery({
    queryKey: ["finding", demo, id],
    queryFn: () => apiGet<Finding>(demo ? `/demo/findings/${id}` : `/findings/${id}`),
    enabled: canView,
    retry: (n, e) => !(e instanceof ApiError && [401, 402, 404].includes(e.status)) && n < 2,
  });
  const f = q.isError ? undefined : q.data;
  const back = demo ? "/demo" : "/live";

  useEffect(() => {  // the tab title names the finding (F6.3d); the server writes it into share previews too
    if (!f) return;
    const before = document.title;
    document.title = `${demo ? "Sample: " : ""}${f.title} — Fintech Problem Radar`;
    return () => { document.title = before; };
  }, [f, demo]);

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

        {!demo && !canView && !access.checking && (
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
              {f.market && <span className="inline-flex items-center gap-1 text-sm text-slate-400" data-testid="finding-market"><MapPin className="size-3.5" />{f.market}</span>}
              {f.confidence && (
                <span className={cn("inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs", CONFIDENCE_META[f.confidence].className)}
                      title={CONFIDENCE_META[f.confidence].help} data-testid="finding-confidence">
                  <BadgeCheck className="size-3.5" />{CONFIDENCE_META[f.confidence].label}
                </span>
              )}
              <span className="inline-flex items-center gap-1 text-sm text-slate-500"><CalendarDays className="size-3.5" />Found {new Date(f.found_at).toLocaleString()}</span>
            </div>
            <h1 className="mt-4 max-w-4xl text-3xl font-bold leading-tight tracking-tight sm:text-4xl" data-testid="finding-title">{f.title}</h1>
            <p className="mt-3 flex max-w-4xl flex-wrap items-center gap-x-2 gap-y-1 text-sm text-slate-400" data-testid="finding-byline">
              <span>Source:</span>
              <a href={f.source_url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 text-sky-400 hover:text-sky-300" data-testid="finding-byline-source">
                {f.source_name || new URL(f.source_url, window.location.href).hostname} <ExternalLink className="size-3.5" />
              </a>
              <span>· {f.published_date ? `published ${f.published_date}` : "publication date not given"}</span>
              {f.extra_sources.length > 0 && (
                <span data-testid="finding-extra-sources">
                  · also covered by{" "}
                  {f.extra_sources.map((s, i) => (
                    <span key={s.url}>{i > 0 && ", "}<a href={s.url} target="_blank" rel="noopener noreferrer" className="text-sky-400 hover:text-sky-300">{s.name || s.url}</a></span>
                  ))}
                </span>
              )}
            </p>
            {f.key_date && (
              <p className="mt-3 inline-flex items-center gap-2 rounded-md border border-violet-500/30 bg-violet-500/10 px-3 py-1.5 text-sm text-violet-100" data-testid="finding-key-date">
                <CalendarClock className="size-4" />
                {KEY_DATE_LABELS[f.key_date_label ?? "other"]}: {new Date(`${f.key_date}T00:00:00`).toLocaleDateString(undefined, { day: "numeric", month: "long", year: "numeric" })}
              </p>
            )}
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
                <Section icon={AlertTriangle} title="The problem" testId="finding-summary" ai="AI-written summary"><p>{f.summary}</p></Section>
                <Section icon={Users} title="Impact analysis" testId="finding-impact" ai="AI-written">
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
                <SeenBeforeBox id={f.id} demo={demo} />
                <div className="rounded-lg border border-slate-800 bg-panel p-5" data-testid="finding-source">
                  <p className="font-mono text-xs uppercase tracking-[0.2em] text-slate-400">Source</p>
                  <a href={f.source_url} target="_blank" rel="noreferrer" className="mt-2 inline-flex items-center gap-1.5 break-all text-sky-400 hover:text-sky-300" data-testid="finding-source-link">
                    {f.source_name || f.source_url} <ExternalLink className="size-3.5 shrink-0" />
                  </a>
                  {f.published_date && <p className="mt-1 text-xs text-slate-500">Published {f.published_date}</p>}
                  <p className="mt-3 text-xs text-amber-200/70">Not verified — gathered by an AI model with web search. Check the source before you act.</p>
                  <ReportError findingId={f.id} />
                </div>
                {!demo && <VoteBox findingId={f.id} />}
              </div>

              <div className="lg:col-span-5">
                <div className="sticky top-24">
                <div className="overflow-hidden rounded-xl border border-emerald-500/30 bg-gradient-to-b from-emerald-500/10 to-panel" data-testid="finding-idea">
                  <div className="p-6">
                    <MonoLabel className="flex items-center gap-2"><Lightbulb className="size-3.5" /> Product opportunity<AiLabel what="AI-generated idea" testId="finding-idea-ai-label" /></MonoLabel>
                    <p className="mt-3 font-heading text-xl font-semibold leading-snug text-white" data-testid="finding-idea-title">{f.product_idea}</p>
                    {f.product_idea_detail && <p className="mt-3 text-[15px] leading-relaxed text-slate-300" data-testid="finding-idea-detail">{f.product_idea_detail}</p>}
                    {f.buyer && (
                      <p className="mt-4 text-sm text-slate-300" data-testid="finding-buyer">
                        <span className="text-slate-400">Who might pay (a suggestion): </span>{f.buyer}
                      </p>
                    )}
                    <div className="mt-4 border-t border-emerald-500/20 pt-4" data-testid="finding-existing-solutions">
                      <p className="flex items-center gap-2 text-sm text-slate-400"><Wrench className="size-3.5" /> Existing solutions</p>
                      {f.existing_solutions.length ? (
                        <ul className="mt-2 space-y-1 text-sm">
                          {f.existing_solutions.map((s) => (
                            <li key={s.url}><a href={s.url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 text-sky-400 hover:text-sky-300">{s.name || s.url} <ExternalLink className="size-3" /></a></li>
                          ))}
                        </ul>
                      ) : <p className="mt-1 text-sm text-slate-500">Not checked: look for existing products before you build.</p>}
                    </div>
                    <p className="mt-4 text-xs text-slate-500">The idea, buyer and solutions are suggestions from the AI model, not research.</p>
                    <div className="mt-6 flex flex-wrap gap-2">
                      <Button onClick={copyIdea} className="gap-2" data-testid="finding-copy-idea-button"><Copy className="size-4" />{copied ? "Copied" : "Copy idea"}</Button>
                      <Button variant="outline" onClick={share} className="gap-2" data-testid="finding-share-button"><Share2 className="size-4" />Share</Button>
                      <SaveFindingButton findingId={f.id} />
                    </div>
                    <PrdDraftBox id={f.id} demo={demo} />
                  </div>
                </div>
                {demo && (
                  <Link to={access.gate ? "/pricing" : "/live"} className={cn(buttonVariants({ variant: "outline" }), "mt-4 w-full")} data-testid="finding-demo-get-pro">See real findings on the live board</Link>
                )}
                </div>
              </div>
            </div>
          </article>
        )}
      </div>
    </PageShell>
  );
}
