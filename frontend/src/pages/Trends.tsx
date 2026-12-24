import { useQuery } from "@tanstack/react-query";
import { useAuth } from "@/lib/auth";
import { Link } from "react-router-dom";
import { Lock } from "lucide-react";
import { buttonVariants } from "@/components/ui/button";
import { PageShell } from "@/components/Layout";
import { MonoLabel } from "@/components/Radar";
import { ProGate } from "@/components/ProGate";
import { CategoryBars, ChartCard, DailyArea, RankList, SeverityDonut, SweepBars } from "@/components/TrendsCharts";
import { apiGet } from "@/lib/api";
import { usePublicConfig } from "@/lib/hooks";
import type { Trends as TrendsT } from "@/lib/types";

export default function Trends() {
  const { isSignedIn } = useAuth();
  const cfg = usePublicConfig();
  const gate = cfg.isError ? false : cfg.data?.pro_gate;
  const canAsk = gate === false || (gate === true && !!isSignedIn);  // open to everyone while the gate is off (F6.2)
  const q = useQuery({ queryKey: ["trends", !!isSignedIn], queryFn: () => apiGet<TrendsT>("/trends"), enabled: canAsk });
  const t = q.isError ? undefined : q.data;

  return (
    <PageShell>
      <div className="mx-auto max-w-7xl px-5 pt-10 lg:px-8">
        <MonoLabel>Trends</MonoLabel>
        <h1 className="mt-2 text-4xl font-bold tracking-tight">Where fintech is breaking</h1>
        <p className="mt-2 text-slate-400">Built from every real finding the radar has logged.</p>

        {gate === true && !isSignedIn && (
          <div className="mt-8">
            <ProGate testId="trends-sign-in-gate" title="Sign in to see trends" body="Free members get the category and severity summary; Pro members get the full dashboard: findings over time, sweep frequency, most-affected brands and regions." />
          </div>
        )}
        {(gate === undefined || (canAsk && q.isPending)) && <div className="mt-8 h-72 rounded-lg border border-slate-800 bg-panel animate-pulse" />}
        {canAsk && q.isError && <p className="mt-8 text-slate-400" data-testid="trends-error">Trends could not load right now. Try again in a moment.</p>}
        {t && t.total === 0 && <p className="mt-8 text-slate-400" data-testid="trends-empty">No findings have been published yet, so there are no trends to show.</p>}

        {t && (
          <>
            <div className="mt-8 grid gap-3 sm:grid-cols-3">
              <div className="rounded-lg border border-slate-800 bg-panel p-5">
                <p className="font-heading text-3xl font-semibold" data-testid="trends-total">{t.total}</p>
                <p className="font-mono text-[11px] uppercase tracking-widest text-slate-500">Findings logged</p>
              </div>
              <div className="rounded-lg border border-slate-800 bg-panel p-5">
                <p className="font-heading text-3xl font-semibold" data-testid="trends-critical">{t.severity.filter((s) => Number(s.name) >= 4).reduce((a, s) => a + s.count, 0)}</p>
                <p className="font-mono text-[11px] uppercase tracking-widest text-slate-500">High or critical</p>
              </div>
              <div className="rounded-lg border border-slate-800 bg-panel p-5">
                <p className="font-heading text-3xl font-semibold" data-testid="trends-top-category">
                  {[...t.by_category].sort((a, b) => b.count - a.count)[0]?.count ?? 0}
                </p>
                <p className="font-mono text-[11px] uppercase tracking-widest text-slate-500">In the busiest category</p>
              </div>
            </div>
            <div className="mt-5 grid gap-5 lg:grid-cols-2">
              <ChartCard title="Findings by category" testId="chart-by-category"><CategoryBars t={t} /></ChartCard>
              <ChartCard title="Severity distribution" testId="chart-severity"><SeverityDonut t={t} /></ChartCard>
            </div>
            {t.is_full ? (
              <div className="mt-5 grid gap-5 lg:grid-cols-6">
                <ChartCard title="Findings per day · last 30 days" testId="chart-daily" className="lg:col-span-4"><DailyArea t={t} /></ChartCard>
                <ChartCard title="Most-affected brands" testId="chart-brands" className="lg:col-span-2"><RankList items={t.top_brands} testId="trends-brands-list" /></ChartCard>
                <ChartCard title="Sweeps per day" testId="chart-sweeps" className="lg:col-span-3"><SweepBars t={t} /></ChartCard>
                <ChartCard title="Regions" testId="chart-regions" className="lg:col-span-3"><RankList items={t.regions} testId="trends-regions-list" /></ChartCard>
              </div>
            ) : (
              <div className="mt-5 flex flex-wrap items-center justify-between gap-4 rounded-lg border border-dashed border-slate-700 p-6" data-testid="trends-upsell">
                <div className="flex items-center gap-3">
                  <Lock className="size-5 text-emerald-300" />
                  <p className="text-slate-300">Findings over time, sweep frequency, most-affected brands and regions are part of Pro.</p>
                </div>
                <Link to="/pricing" className={buttonVariants()} data-testid="trends-get-pro-button">Get Pro for ₹1</Link>
              </div>
            )}
          </>
        )}
      </div>
    </PageShell>
  );
}
