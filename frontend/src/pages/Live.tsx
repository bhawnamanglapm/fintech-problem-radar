import { Link } from "react-router-dom";
import { PageShell } from "@/components/Layout";
import { Board } from "@/components/Board";
import { ProGate } from "@/components/ProGate";
import { MonoLabel, RadarDot } from "@/components/Radar";
import { SavedViews } from "@/components/SavedViews";
import { EmailConsentPrompt } from "@/components/EmailConsent";
import { RunSweepButton } from "@/components/RunSweep";
import { useBoardAccess, useMe, useStats } from "@/lib/hooks";
import { timeAgo } from "@/lib/constants";
import { useAuth } from "@/lib/auth";
import { useEffect } from "react";
import { useSearchParams } from "react-router-dom";
import { track } from "@/lib/analytics";

export default function Live() {
  const { isSignedIn } = useAuth();
  const me = useMe();
  const stats = useStats();
  const { allowed, checking } = useBoardAccess();
  const [params, setParams] = useSearchParams();
  useEffect(() => {  // Google sign-in lands here with ?new=1 when it created the account (F10.2)
    if (params.get("new") !== "1") return;
    track("account_confirmed");
    const next = new URLSearchParams(params);
    next.delete("new");
    setParams(next, { replace: true });
  }, [params, setParams]);

  return (
    <PageShell>
      <div className="mx-auto max-w-7xl px-5 pt-10 lg:px-8">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <MonoLabel className="flex items-center gap-2"><RadarDot /> Live board</MonoLabel>
            <h1 className="mt-2 text-4xl font-bold tracking-tight">Today's fintech problems</h1>
            <p className="mt-2 text-slate-400" data-testid="live-last-sweep">
              Last sweep {stats.data?.last_sweep_at ? timeAgo(stats.data.last_sweep_at) : "—"} · {stats.data?.findings_today ?? 0} found today ·{" "}
              <span className="text-slate-500">AI-gathered, not verified — check each source</span>
            </p>
          </div>
          {me.data?.role === "admin" && (
            <div className="flex items-center gap-3">
              <Link to="/admin" className="text-sm text-slate-400 hover:text-white" data-testid="live-admin-link">Sweep history</Link>
              <RunSweepButton />
            </div>
          )}
        </div>
        {isSignedIn && <EmailConsentPrompt />}
        <div className="mt-6">
          {checking && <p className="text-sm text-slate-500">Loading…</p>}
          {!checking && allowed && (
            <Board demo={false} aside={isSignedIn ? (f, set) => <SavedViews current={f} apply={set} /> : undefined} />
          )}
          {!checking && !allowed && (
            <ProGate
              testId="live-pro-gate"
              title={isSignedIn ? "The live board is part of Pro" : "Sign in to reach the live board"}
              body="Every sweep's real, sourced findings with full-text search, filters by category, market, severity and brand, saved views, and deep finding pages. Pro is ₹1 a month or ₹1 a year."
            />
          )}
        </div>
      </div>
    </PageShell>
  );
}
