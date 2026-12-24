import { useEffect, useState } from "react";
import { Link, Navigate } from "react-router-dom";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { errorDetail, useAuth } from "@/lib/auth";
import { Loader2 } from "lucide-react";
import { toast } from "sonner";
import { Button, buttonVariants } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Dialog, DialogClose, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { PageShell } from "@/components/Layout";
import { MonoLabel } from "@/components/Radar";
import { ApiError, apiPost, apiPut } from "@/lib/api";
import { CATEGORIES, CATEGORY_META, MARKETS } from "@/lib/constants";
import { useMe } from "@/lib/hooks";
import { cn } from "@/lib/utils";
import type { Category, Me, Prefs, StatusOut } from "@/lib/types";

type ChoosableMarket = Prefs["markets"][number];

export default function Account() {
  const { isSignedIn, isLoaded } = useAuth();
  const me = useMe();
  const qc = useQueryClient();
  const [prefs, setPrefs] = useState<Prefs | null>(null);
  useEffect(() => {
    if (me.data) setPrefs(me.data.prefs);
  }, [me.data]);

  const save = useMutation({
    mutationFn: (p: Prefs) => apiPut<Me>("/me/prefs", p),
    onSuccess: (data) => {
      qc.setQueryData(["me"], data);
      toast.success("Preferences saved");
    },
    onError: (e) => toast.error(e instanceof ApiError && e.status === 402 ? "That setting is a Pro feature" : errorDetail(e, "Could not save preferences")),
  });
  const cancel = useMutation({
    mutationFn: () => apiPost<StatusOut>("/billing/cancel"),
    onSuccess: () => {
      toast.success("Pro cancelled. You're back on the free plan.");
      qc.invalidateQueries({ queryKey: ["me"] });
    },
    onError: () => toast.error("Could not cancel right now — please try again"),
  });

  const [password, setPassword] = useState("");
  const savePassword = useMutation({
    mutationFn: (pw: string) => apiPut<{ ok: boolean }>("/auth/password", { password: pw }),
    onSuccess: () => {
      setPassword("");
      toast.success("Password saved. Any other browsers were signed out.");
    },
    onError: (e) => toast.error(e instanceof ApiError && e.status === 429 ? "Too many changes. Try again later." : errorDetail(e, "Could not save the password")),
  });

  if (isLoaded && !isSignedIn) return <Navigate to="/sign-in" replace />;
  const m = me.data;
  const pro = !!m?.is_pro;
  const paidPro = m?.subscription_status === "active" || m?.subscription_status === "authenticated";

  const toggleCat = (c: Category) => {
    if (!prefs) return;
    const has = prefs.categories.includes(c);
    setPrefs({ ...prefs, categories: has ? prefs.categories.filter((x) => x !== c) : CATEGORIES.filter((x) => x === c || prefs.categories.includes(x)) });
  };
  const toggleMarket = (mk: ChoosableMarket) => {
    if (!prefs) return;
    const has = prefs.markets.includes(mk);
    setPrefs({ ...prefs, markets: has ? prefs.markets.filter((x) => x !== mk) : MARKETS.filter((x) => x === mk || prefs.markets.includes(x)) });
  };

  return (
    <PageShell>
      <div className="mx-auto max-w-4xl px-5 pt-10 lg:px-8">
        <MonoLabel>Account</MonoLabel>
        <h1 className="mt-2 text-4xl font-bold tracking-tight">Your radar</h1>
        <p className="mt-2 text-slate-400" data-testid="account-email">{m?.email ?? "…"}</p>

        <section className="mt-8 rounded-lg border border-slate-800 bg-panel p-6" data-testid="account-plan-section">
          <p className="font-mono text-xs uppercase tracking-[0.2em] text-slate-400">Plan</p>
          <div className="mt-3 flex flex-wrap items-center justify-between gap-4">
            <div>
              <p className="font-heading text-2xl font-semibold" data-testid="account-plan-name">
                {m?.role === "admin" && !paidPro ? "Admin (full access)" : paidPro ? `Pro · ${m?.plan === "yearly" ? "₹1 a year" : "₹1 a month"}` : "Free"}
              </p>
              {m?.subscription_status && <p className="text-sm text-slate-500" data-testid="account-subscription-status">Subscription status: {m.subscription_status}</p>}
            </div>
            {paidPro ? (
              <Dialog>
                <DialogTrigger render={<Button variant="outline" data-testid="account-cancel-pro-button" />}>Cancel Pro</DialogTrigger>
                <DialogContent>
                  <DialogHeader>
                    <DialogTitle>Cancel Pro?</DialogTitle>
                    <DialogDescription>Your subscription stops now and no further renewals are charged. You'll keep the free daily digest.</DialogDescription>
                  </DialogHeader>
                  <DialogFooter>
                    <DialogClose render={<Button variant="ghost" data-testid="account-cancel-keep-button" />}>Keep Pro</DialogClose>
                    <DialogClose render={<Button variant="destructive" onClick={() => cancel.mutate()} data-testid="account-cancel-confirm-button" />}>
                      {cancel.isPending ? <Loader2 className="size-4 animate-spin" /> : "Yes, cancel"}
                    </DialogClose>
                  </DialogFooter>
                </DialogContent>
              </Dialog>
            ) : (
              !pro && <Link to="/pricing" className={buttonVariants()} data-testid="account-get-pro-button">Get Pro for ₹1</Link>
            )}
          </div>
        </section>

        {prefs && (
          <section className="mt-5 rounded-lg border border-slate-800 bg-panel p-6" data-testid="account-prefs-section">
            <p className="font-mono text-xs uppercase tracking-[0.2em] text-slate-400">Digest email</p>
            <label className="mt-4 flex items-center gap-3">
              <Checkbox checked={prefs.email_on} onCheckedChange={(v: boolean) => setPrefs({ ...prefs, email_on: !!v })} data-testid="account-email-on-checkbox" />
              <span className="text-slate-200">Send me digest emails</span>
            </label>

            <div className={cn("mt-6", !pro && "opacity-60")}>
              <Label className="text-slate-200">Emails per day {!pro && <span className="ml-2 text-xs text-emerald-300">Pro</span>}</Label>
              <div className="mt-2 flex gap-2">
                {[1, 2, 3, 4, 5].map((n) => (
                  <button
                    key={n}
                    disabled={!pro}
                    onClick={() => setPrefs({ ...prefs, digest_per_day: n })}
                    data-testid={`account-frequency-${n}`}
                    className={cn("size-10 rounded-md border font-mono transition-colors duration-150",
                      prefs.digest_per_day === n ? "border-sky-500/60 bg-sky-500/15 text-sky-200" : "border-slate-700 text-slate-400 hover:text-white",
                      !pro && "cursor-not-allowed")}
                  >
                    {n}
                  </button>
                ))}
              </div>
              <p className="mt-1.5 text-xs text-slate-500">Sent after the scheduled sweeps (UTC 00:30, 05:30, 10:30, 15:30, 20:30). Only sent when there's something new.</p>
            </div>

            <fieldset className="mt-6">
              <legend className="text-sm font-medium text-slate-200">Categories</legend>
              <div className="mt-2 grid gap-2 sm:grid-cols-2">
                {CATEGORIES.map((c) => (
                  <label key={c} className="flex items-center gap-3 rounded-md border border-slate-800 px-3 py-2.5">
                    <Checkbox checked={prefs.categories.includes(c)} onCheckedChange={() => toggleCat(c)} data-testid={`account-category-${c}`} />
                    <span className="text-sm text-slate-200">{CATEGORY_META[c].label}</span>
                  </label>
                ))}
              </div>
              {prefs.categories.length === 0 && <p className="mt-1.5 text-xs text-amber-300" data-testid="account-categories-empty">Pick at least one category.</p>}
            </fieldset>

            <fieldset className="mt-6">
              <legend className="text-sm font-medium text-slate-200">Markets</legend>
              <div className="mt-2 grid gap-2 sm:grid-cols-3">
                {MARKETS.map((mk) => (
                  <label key={mk} className="flex items-center gap-3 rounded-md border border-slate-800 px-3 py-2.5">
                    <Checkbox checked={prefs.markets.includes(mk)} onCheckedChange={() => toggleMarket(mk)} data-testid={`account-market-${mk}`} />
                    <span className="text-sm text-slate-200">{mk}</span>
                  </label>
                ))}
              </div>
              <p className="mt-1.5 text-xs text-slate-500">Findings that span several markets (Global) come with any choice.</p>
              {prefs.markets.length === 0 && <p className="mt-1 text-xs text-amber-300" data-testid="account-markets-empty">Pick at least one market.</p>}
            </fieldset>

            <Button className="mt-6" onClick={() => save.mutate(prefs)} disabled={save.isPending || prefs.categories.length === 0 || prefs.markets.length === 0} data-testid="account-save-prefs-button">
              {save.isPending && <Loader2 className="size-4 animate-spin" />} Save preferences
            </Button>
          </section>
        )}

        <section className="mt-5 rounded-lg border border-slate-800 bg-panel p-6" data-testid="account-password-section">
          <p className="font-mono text-xs uppercase tracking-[0.2em] text-slate-400">Password (optional)</p>
          <p className="mt-3 text-sm text-slate-400">
            You can always sign in with an emailed link. Add a password to sign in without opening your email. Setting a new one signs out your other browsers.
          </p>
          <form
            className="mt-4 flex flex-wrap items-end gap-3"
            onSubmit={(e) => {
              e.preventDefault();
              savePassword.mutate(password);
            }}
          >
            <div className="flex min-w-64 flex-1 flex-col gap-1.5">
              <Label htmlFor="account-password">New password</Label>
              <Input
                id="account-password"
                type="password"
                autoComplete="new-password"
                minLength={10}
                maxLength={128}
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                data-testid="account-password-input"
              />
              <p className="text-xs text-slate-500">10 to 128 characters.</p>
            </div>
            <Button type="submit" disabled={savePassword.isPending || password.length < 10} className="mb-6" data-testid="account-save-password-button">
              {savePassword.isPending && <Loader2 className="size-4 animate-spin" />} Save password
            </Button>
          </form>
        </section>
      </div>
    </PageShell>
  );
}
