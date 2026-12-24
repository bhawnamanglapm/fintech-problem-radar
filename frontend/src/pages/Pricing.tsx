import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import { errorDetail, useAuth } from "@/lib/auth";
import { Check, Loader2, Minus, Sparkles } from "lucide-react";
import { toast } from "sonner";
import { Button, buttonVariants } from "@/components/ui/button";
import { PageShell } from "@/components/Layout";
import { MonoLabel } from "@/components/Radar";
import { ApiError } from "@/lib/api";
import { useMe, usePlans } from "@/lib/hooks";
import { startProCheckout } from "@/lib/razorpay";
import { cn } from "@/lib/utils";

const ROWS: [string, boolean, boolean][] = [
  ["Daily email: up to 8 problems with sources and product ideas", true, true],
  ["Choose the markets and categories you receive", true, true],
  ["Sample demo board", true, true],
  ["Trends summary (categories & severity)", true, true],
  ["Live board with every sweep's findings", false, true],
  ["Full-text search, filters and saved views", false, true],
  ["Alerts: new matches for a saved view come in your daily email", false, true],
  ["Save findings to come back to", false, true],
  ["Finding pages: impact, brands, source, product idea", false, true],
  ["Full trends dashboard (over time, brands, markets)", false, true],
];

export default function Pricing() {
  const { isSignedIn } = useAuth();
  const me = useMe();
  const plans = usePlans();
  const per = (plan: "monthly" | "yearly") => (plan === "monthly" ? "month" : "year");
  const qc = useQueryClient();
  const navigate = useNavigate();
  const [busy, setBusy] = useState<"monthly" | "yearly" | null>(null);

  const buy = async (plan: "monthly" | "yearly") => {
    if (!isSignedIn) return navigate("/sign-up");
    setBusy(plan);
    try {
      const res = await startProCheckout(plan, `Pro · ${plans.price(plan)} a ${per(plan)}`, me.data?.email);
      if (res?.ok) {
        toast.success("Welcome to Pro — the live board is open");
        await qc.invalidateQueries({ queryKey: ["me"] });
        navigate("/live");
      }
    } catch (e) {
      const status = e instanceof ApiError ? e.status : 0;
      toast.error(status === 503 ? "Payments are being set up — please try again soon" : status === 409 ? errorDetail(e, "You already have Pro") : "Payment did not go through");
    } finally {
      setBusy(null);
    }
  };

  const isPro = !!me.data?.is_pro;

  return (
    <PageShell>
      <div className="mx-auto max-w-6xl px-5 pt-12 lg:px-8">
        <MonoLabel>Pricing</MonoLabel>
        <h1 className="mt-2 text-4xl font-bold tracking-tight">Free, or every sweep with Pro</h1>
        <p className="mt-2 max-w-2xl text-slate-400">Pro is {plans.price("monthly")} a month or {plans.price("yearly")} a year, paid securely through Razorpay (UPI, cards, netbanking). No GST charged. Renews automatically until you cancel. Cancel any time on your account page and you keep Pro until the end of the period you've paid for.</p>

        <div className="mt-10 grid gap-5 md:grid-cols-3">
          <div className="rounded-lg border border-slate-800 bg-panel p-6" data-testid="pricing-free-card">
            <p className="font-heading text-lg font-semibold">Free</p>
            <p className="mt-2 text-4xl font-bold">₹0</p>
            <p className="mt-1 text-sm text-slate-500">One digest a day</p>
            {isSignedIn ? (
              <p className="mt-6 text-sm text-slate-400" data-testid="pricing-free-current">{isPro ? "Included" : "Your current plan"}</p>
            ) : (
              <Link to="/sign-up" className={cn(buttonVariants({ variant: "outline" }), "mt-6 w-full")} data-testid="pricing-free-cta">Create free account</Link>
            )}
          </div>
          {(["monthly", "yearly"] as const).map((plan) => (
            <div key={plan} className={cn("relative rounded-lg border p-6", plan === "yearly" ? "border-emerald-500/40 bg-gradient-to-b from-emerald-500/10 to-panel" : "border-slate-800 bg-panel")} data-testid={`pricing-${plan}-card`}>
              {plan === "yearly" && <span className="absolute right-4 top-4 rounded-full bg-emerald-500/15 px-2 py-0.5 font-mono text-[10px] uppercase tracking-widest text-emerald-300">Best value</span>}
              <p className="font-heading text-lg font-semibold">Pro · {plan === "monthly" ? "Monthly" : "Yearly"}</p>
              <p className="mt-2 text-4xl font-bold" data-testid={`pricing-${plan}-price`}>{plans.price(plan)} <span className="text-base font-normal text-slate-400">/ {per(plan)}</span></p>
              <p className="mt-1 text-sm text-slate-500">Everything in Pro</p>
              <Button className="mt-6 w-full gap-2" onClick={() => buy(plan)} disabled={!!busy || isPro} data-testid={`pricing-${plan}-cta`}>
                {busy === plan ? <Loader2 className="size-4 animate-spin" /> : <Sparkles className="size-4" />}
                {isPro ? (me.data?.plan === plan ? "Your plan" : "You have Pro") : `Get Pro ${plan}`}
              </Button>
            </div>
          ))}
        </div>

        <div className="mt-12 overflow-hidden rounded-lg border border-slate-800" data-testid="pricing-compare-table">
          <div className="grid grid-cols-[1fr_80px_80px] bg-panel px-5 py-3 font-mono text-xs uppercase tracking-widest text-slate-400">
            <span>Compare</span><span className="text-center">Free</span><span className="text-center text-emerald-300">Pro</span>
          </div>
          {ROWS.map(([label, free, pro]) => (
            <div key={label} className="grid grid-cols-[1fr_80px_80px] border-t border-slate-800 px-5 py-3 text-sm">
              <span className="text-slate-300">{label}</span>
              <span className="flex justify-center">{free ? <Check className="size-4 text-slate-400" /> : <Minus className="size-4 text-slate-700" />}</span>
              <span className="flex justify-center">{pro ? <Check className="size-4 text-emerald-400" /> : <Minus className="size-4 text-slate-700" />}</span>
            </div>
          ))}
        </div>
      </div>
    </PageShell>
  );
}
