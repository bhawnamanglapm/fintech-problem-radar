import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Show } from "@/components/auth/AuthProvider";
import { ArrowRight, Check, Mail, Radar as RadarIcon, Search, Sparkles, ShieldAlert } from "lucide-react";
import { buttonVariants } from "@/components/ui/button";
import { PageShell } from "@/components/Layout";
import { CategoryBadge, MonoLabel, RadarDot, RadarScope, SeverityBadge } from "@/components/Radar";
import { apiGet } from "@/lib/api";
import { CATEGORIES, CATEGORY_META, timeAgo } from "@/lib/constants";
import { useStats } from "@/lib/hooks";
import { cn } from "@/lib/utils";
import type { FindingTeaser } from "@/lib/types";

const HERO_IMG = "https://images.unsplash.com/photo-1517400508447-f8dd518b86db?crop=entropy&cs=srgb&fm=jpg&q=80&w=1800";

const FAQ = [
  ["What does it cost?", "The account and the daily email are free. Pro is ₹1 a month or ₹1 a year. It renews automatically until you cancel, and you can cancel any time on your account page."],
  ["How do I sign in?", "With a link we email you, with Google, or with a password you add later. Your email address is your account."],
  ["How do I stop the emails?", "Every email has an unsubscribe link, and you can switch emails off on your account page any time."],
  ["Can I trust what it finds?", "The items are gathered by an AI model with live web search and are not verified. Every finding links to its source — check it before you act."],
  ["How often does it sweep?", "Five scheduled sweeps a day (UTC 00:30, 05:30, 10:30, 15:30, 20:30). Free members get one digest a day; Pro members choose 1 to 5."],
];

function Stat({ label, value, testId }: { label: string; value: string | number; testId: string }) {
  return (
    <div className="rounded-lg border border-slate-800 bg-panel/70 px-4 py-3">
      <p className="font-heading text-2xl font-semibold text-white" data-testid={testId}>{value}</p>
      <p className="font-mono text-[11px] uppercase tracking-widest text-slate-500">{label}</p>
    </div>
  );
}

export default function Landing() {
  const stats = useStats();
  const recent = useQuery({ queryKey: ["public-recent"], queryFn: () => apiGet<FindingTeaser[]>("/public/recent") });
  const s = stats.isError ? undefined : stats.data;

  return (
    <PageShell>
      {/* Hero */}
      <section className="relative overflow-hidden border-b border-slate-800/70">
        <img src={HERO_IMG} alt="" className="absolute inset-0 h-full w-full object-cover opacity-40" />
        <div className="absolute inset-0" style={{ background: "linear-gradient(180deg, rgba(11,15,23,0.85) 0%, rgba(11,15,23,0.98) 100%)" }} />
        <div className="absolute inset-0 bg-grid" />
        <div className="relative mx-auto grid max-w-7xl gap-12 px-5 pb-20 pt-16 lg:grid-cols-12 lg:px-8 lg:pt-24">
          <div className="lg:col-span-7">
            <div className="inline-flex items-center gap-2 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3 py-1" data-testid="hero-live-pill">
              <RadarDot />
              <span className="font-mono text-[11px] uppercase tracking-widest text-emerald-300">
                Last sweep {s?.last_sweep_at ? timeAgo(s.last_sweep_at) : "—"} · up to 5 a day
              </span>
            </div>
            <h1 className="mt-6 text-5xl font-bold leading-[1.05] tracking-tight text-slate-50 sm:text-6xl" data-testid="hero-title">
              Fintech problems, <span className="italic text-emerald-300">found for you.</span>
            </h1>
            <p className="mt-6 max-w-xl text-lg leading-relaxed text-slate-300">
              An AI model with live web search finds real problems in fintech — what customers complain about, new rules from regulators,
              outages and broken apps, and shifts in the industry. Each one comes with its source, a severity score, the companies hit,
              and a product idea that could solve it.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Show when="signed-out">
                <Link to="/sign-up" className={cn(buttonVariants({ size: "lg" }), "gap-2")} data-testid="hero-create-account-button">
                  Create free account <ArrowRight className="size-4" />
                </Link>
              </Show>
              <Show when="signed-in">
                <Link to="/live" className={cn(buttonVariants({ size: "lg" }), "gap-2")} data-testid="hero-open-board-button">
                  Open the live board <ArrowRight className="size-4" />
                </Link>
              </Show>
              <Link to="/demo" className={buttonVariants({ size: "lg", variant: "outline" })} data-testid="hero-try-demo-button">
                Try the sample demo
              </Link>
            </div>
            <p className="mt-4 text-sm text-slate-500">Free. Sign in with email or Google.</p>
          </div>
          <div className="lg:col-span-5">
            <div className="rounded-xl border border-slate-800 bg-[#0B0F17]/80 p-5 shadow-2xl shadow-emerald-950/40 backdrop-blur">
              <div className="flex items-center justify-between">
                <MonoLabel>Radar · today</MonoLabel>
                <span className="font-mono text-[11px] text-slate-500">UTC</span>
              </div>
              <div className="mt-4 grid grid-cols-[1fr_1.1fr] items-center gap-5">
                <RadarScope className="w-full" />
                <div className="grid gap-3">
                  <Stat label="Found today" value={s?.findings_today ?? "—"} testId="stat-findings-today" />
                  <Stat label="Findings to date" value={s?.findings_total ?? "—"} testId="stat-findings-total" />
                  <Stat label="Sources cited" value={s?.sources_scanned ?? "—"} testId="stat-sources" />
                </div>
              </div>
              <div className="mt-5 grid grid-cols-4 gap-2">
                {CATEGORIES.map((c) => {
                  const Icon = CATEGORY_META[c].icon;
                  return (
                    <div key={c} className="rounded-md border border-slate-800 p-2 text-center" data-testid={`hero-category-count-${c}`}>
                      <Icon className="mx-auto size-4" style={{ color: CATEGORY_META[c].color }} />
                      <p className="mt-1 font-heading text-lg text-white">{s?.category_counts[c] ?? 0}</p>
                      <p className="truncate text-[10px] text-slate-500">{CATEGORY_META[c].label}</p>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Social proof strip */}
      <section className="border-b border-slate-800/70 bg-panel/40">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-10 gap-y-3 px-5 py-5 font-mono text-xs uppercase tracking-widest text-slate-400 lg:px-8">
          <span data-testid="proof-sweeps"><span className="text-white">{s?.sweeps_total ?? "—"}</span> sweeps run</span>
          <span data-testid="proof-findings"><span className="text-white">{s?.findings_total ?? "—"}</span> problems logged</span>
          <span data-testid="proof-members"><span className="text-white">{s?.subscribers ?? "—"}</span> members</span>
          <span className="text-emerald-400/80">Every finding sourced · nothing invented</span>
        </div>
      </section>

      {/* Categories */}
      <section className="mx-auto max-w-7xl px-5 pt-20 lg:px-8">
        <MonoLabel>What it watches</MonoLabel>
        <h2 className="mt-3 max-w-2xl text-3xl font-semibold tracking-tight">Four kinds of problems, sorted and scored for you</h2>
        <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {CATEGORIES.map((c, i) => {
            const M = CATEGORY_META[c];
            const Icon = M.icon;
            return (
              <div key={c} data-testid={`category-card-${c}`} className={cn("rounded-lg border border-slate-800 bg-panel p-5 transition-[border-color,transform] duration-200 hover:-translate-y-0.5 hover:border-slate-600", i % 2 === 1 && "lg:translate-y-6")}>
                <div className="flex size-10 items-center justify-center rounded-md" style={{ background: `${M.color}1f` }}>
                  <Icon className="size-5" style={{ color: M.color }} />
                </div>
                <p className="mt-4 font-heading text-lg font-semibold">{M.label}</p>
                <p className="mt-1 text-sm leading-relaxed text-slate-400">{M.blurb}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Recent */}
      <section className="mx-auto max-w-7xl px-5 pt-28 lg:px-8">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <MonoLabel>From the latest sweeps</MonoLabel>
            <h2 className="mt-3 text-3xl font-semibold tracking-tight">What it found recently</h2>
            <p className="mt-2 text-slate-400">Headlines only. Sources, impact and product ideas are on the live board for Pro members.</p>
          </div>
          <Link to="/live" className={cn(buttonVariants({ variant: "outline" }), "gap-2")} data-testid="recent-open-live-button">
            Open the live board <ArrowRight className="size-4" />
          </Link>
        </div>
        <div className="mt-8 divide-y divide-slate-800 rounded-lg border border-slate-800 bg-panel" data-testid="recent-findings-list">
          {recent.isPending && <p className="p-5 text-sm text-slate-500">Loading the latest sweep…</p>}
          {(recent.isError || recent.data?.length === 0) && <p className="p-5 text-sm text-slate-500">The first sweep hasn't landed yet — see the sample demo meanwhile.</p>}
          {!recent.isError && recent.data?.map((f) => (
            <div key={f.id} className="flex flex-wrap items-center gap-3 px-5 py-4" data-testid={`recent-finding-${f.id}`}>
              <CategoryBadge category={f.category} />
              <SeverityBadge severity={f.severity} />
              <p className="min-w-0 flex-1 basis-72 text-slate-200">{f.title}</p>
              <span className="font-mono text-xs text-slate-500">{f.region} · {timeAgo(f.found_at)}</span>
            </div>
          ))}
        </div>
      </section>

      {/* How it works */}
      <section className="mx-auto max-w-7xl px-5 pt-28 lg:px-8">
        <div className="grid gap-10 lg:grid-cols-[1fr_2fr]">
          <div>
            <MonoLabel>How it works</MonoLabel>
            <h2 className="mt-3 text-3xl font-semibold tracking-tight">From the open web to your inbox</h2>
          </div>
          <ol className="grid gap-4 sm:grid-cols-3">
            {[
              { icon: Search, t: "It sweeps the web", d: "Up to five times a day an AI model searches news, forums and regulator sites for fresh fintech problems." },
              { icon: ShieldAlert, t: "It sorts and scores", d: "Duplicates are dropped. Each problem gets a category, a 1–5 severity, the region and the brands affected." },
              { icon: Mail, t: "You get the findings", d: "A daily digest with counts and headlines. With Pro: the live board, deep finding pages and trends." },
            ].map((step, i) => (
              <li key={step.t} className="rounded-lg border border-slate-800 bg-panel p-5" data-testid={`how-step-${i + 1}`}>
                <span className="font-mono text-xs text-emerald-400">0{i + 1}</span>
                <step.icon className="mt-3 size-5 text-slate-300" />
                <p className="mt-3 font-heading font-semibold">{step.t}</p>
                <p className="mt-1 text-sm leading-relaxed text-slate-400">{step.d}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      {/* Plans */}
      <section className="mx-auto max-w-7xl px-5 pt-28 lg:px-8" id="plans">
        <MonoLabel>Plans</MonoLabel>
        <h2 className="mt-3 text-3xl font-semibold tracking-tight">Free, or every sweep with Pro</h2>
        <div className="mt-10 grid gap-5 md:grid-cols-[1fr_1.25fr]">
          <div className="rounded-lg border border-slate-800 bg-panel p-6" data-testid="plan-card-free">
            <p className="font-heading text-xl font-semibold">Free</p>
            <p className="mt-1 text-3xl font-bold">₹0</p>
            <ul className="mt-5 flex flex-col gap-2.5 text-sm text-slate-300">
              {["One digest email a day after the first sweep", "Counts per category and the headlines", "The sample demo board, any time", "Trends summary"].map((x) => (
                <li key={x} className="flex gap-2"><Check className="size-4 shrink-0 text-slate-500" />{x}</li>
              ))}
            </ul>
            <Link to="/sign-up" className={cn(buttonVariants({ variant: "outline" }), "mt-6 w-full")} data-testid="plan-free-cta">Create free account</Link>
          </div>
          <div className="relative rounded-lg border border-emerald-500/40 bg-gradient-to-b from-emerald-500/10 to-panel p-6" data-testid="plan-card-pro">
            <span className="absolute right-5 top-5 inline-flex items-center gap-1 rounded-full bg-emerald-500/15 px-2.5 py-0.5 font-mono text-[11px] uppercase tracking-widest text-emerald-300">
              <Sparkles className="size-3" /> Pro
            </span>
            <p className="font-heading text-xl font-semibold">Pro</p>
            <p className="mt-1 text-3xl font-bold">₹1 <span className="text-base font-normal text-slate-400">a month or ₹1 a year</span></p>
            <ul className="mt-5 grid gap-2.5 text-sm text-slate-200 sm:grid-cols-2">
              {["The live board, any time", "Search, filters and saved views", "Deep finding pages with impact & idea", "Full trends dashboard", "1 to 5 digests a day", "Choose your categories"].map((x) => (
                <li key={x} className="flex gap-2"><Check className="size-4 shrink-0 text-emerald-400" />{x}</li>
              ))}
            </ul>
            <Link to="/pricing" className={cn(buttonVariants(), "mt-6 w-full gap-2")} data-testid="plan-pro-cta"><RadarIcon className="size-4" /> Get Pro</Link>
            <p className="mt-3 text-xs text-slate-500">No GST charged. Renews automatically until you cancel; cancel any time on your account page.</p>
          </div>
        </div>
      </section>

      {/* FAQ */}
      <section className="mx-auto max-w-4xl px-5 pt-28 lg:px-8">
        <MonoLabel>Questions</MonoLabel>
        <h2 className="mt-3 text-3xl font-semibold tracking-tight">Good to know</h2>
        <div className="mt-8 divide-y divide-slate-800 border-y border-slate-800">
          {FAQ.map(([q, a], i) => (
            <details key={q} className="group py-4" data-testid={`faq-item-${i}`}>
              <summary className="flex cursor-pointer list-none items-center justify-between font-medium text-slate-200">
                {q}
                <span className="font-mono text-slate-500 transition-transform duration-200 group-open:rotate-45">+</span>
              </summary>
              <p className="mt-2 text-sm leading-relaxed text-slate-400">{a}</p>
            </details>
          ))}
        </div>
      </section>
    </PageShell>
  );
}
