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
import { useMe, usePlans } from "@/lib/hooks";
import type { Category, Me, Prefs, StatusOut } from "@/lib/types";
import { track } from "@/lib/analytics";

const longDate = (iso: string) => new Date(iso).toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" });

type ChoosableMarket = Prefs["markets"][number];

export default function Account() {
  const { isSignedIn, isLoaded } = useAuth();
  const me = useMe();
  const plans = usePlans();
  const qc = useQueryClient();
  const [prefs, setPrefs] = useState<Prefs | null>(null);
  useEffect(() => {
    if (me.data) setPrefs(me.data.prefs);
  }, [me.data]);

  const save = useMutation({
    // Ticking the box is consent (F9.1): send the wording version shown next to it, which the server records.
    mutationFn: (p: Prefs) =>
      apiPut<Me>("/me/prefs", { ...p, consent_version: p.email_on ? me.data?.consent_version : null, consent_source: "account page" }),
    onSuccess: (data) => {
      qc.setQueryData(["me"], data);
      track("preferences_saved");
      toast.success("Preferences saved");
    },
    onError: (e) => {
      if (e instanceof ApiError && e.status === 409) qc.invalidateQueries({ queryKey: ["me"] });
      toast.error(errorDetail(e, "Could not save preferences"));
    },
  });
  const [confirmEmail, setConfirmEmail] = useState("");
  const remove = useMutation({
    mutationFn: (email: string) => apiPost<{ ok: boolean }>("/me/delete", { confirm_email: email }),
    onSuccess: () => {
      qc.clear();
      window.location.assign("/?deleted=1"); // a fresh page load forgets the signed-in state
    },
    onError: (e) => toast.error(errorDetail(e, "Could not delete the account")),
  });
  const cancel = useMutation({
    mutationFn: () => apiPost<StatusOut>("/billing/cancel"),
    onSuccess: (res) => {
      toast.success(res.ends_at ? `Pro is cancelled. You keep it until ${longDate(res.ends_at)}.` : "Pro cancelled. You're back on the free plan.");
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
  const status = m?.subscription_status ?? "";
  const paidPro = ["authenticated", "active", "pending"].includes(status);
  // Can still charge, so it needs cancelling (before deleting the account too). Not once it is set to end.
  const renewing = ["authenticated", "active", "pending", "halted", "paused"].includes(status) && !m?.pro_ends_at;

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
                {m?.role === "admin" && !paidPro ? "Admin (full access)" : paidPro ? `Pro · ${m?.plan === "yearly" ? `${plans.price("yearly")} a year` : `${plans.price("monthly")} a month`}` : "Free"}
              </p>
              {m?.subscription_status && <p className="text-sm text-slate-500" data-testid="account-subscription-status">Subscription status: {m.subscription_status}</p>}
              {m?.pro_ends_at && paidPro && <p className="text-sm text-amber-300" data-testid="account-pro-ends">Pro ends on {longDate(m.pro_ends_at)}. It won't renew.</p>}
            </div>
            {renewing ? (
              <Dialog>
                <DialogTrigger render={<Button variant="outline" data-testid="account-cancel-pro-button" />}>Cancel Pro</DialogTrigger>
                <DialogContent>
                  <DialogHeader>
                    <DialogTitle>Cancel Pro?</DialogTitle>
                    <DialogDescription>
                      {status === "active"
                        ? "No further renewals are charged. You keep Pro until the end of the period you've paid for, then you're back on the free plan with the daily digest."
                        : "Your subscription stops now and no further renewals are charged. You'll keep the free daily digest."}
                    </DialogDescription>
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
              !pro && !paidPro && <Link to="/pricing" className={buttonVariants()} data-testid="account-get-pro-button">Get Pro</Link>
            )}
          </div>
        </section>

        {prefs && (
          <section className="mt-5 rounded-lg border border-slate-800 bg-panel p-6" data-testid="account-prefs-section">
            <p className="font-mono text-xs uppercase tracking-[0.2em] text-slate-400">Daily email</p>
            {m?.email_blocked && (
              <p className="mt-3 rounded-md border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-sm text-amber-200" data-testid="account-email-blocked">
                {m.email_blocked === "bounced"
                  ? "We stopped the daily email because it couldn't be delivered to this address."
                  : "We stopped the daily email because it was marked as spam."}{" "}
                Tick the box below and save to start it again.
              </p>
            )}
            <label className="mt-4 flex items-start gap-3">
              <Checkbox checked={prefs.email_on} onCheckedChange={(v: boolean) => setPrefs({ ...prefs, email_on: !!v })} className="mt-0.5" data-testid="account-email-on-checkbox" />
              <span className="text-slate-200" data-testid="account-consent-text">{m?.consent_text || "Send me the daily email"}</span>
            </label>
            <p className="mt-1.5 text-xs text-slate-500">
              One email a day at 03:30 UTC (09:00 in India) with up to 8 of the most severe new problems in your choices below. On a quiet day it's a short note.
            </p>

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

        <section className="mt-5 rounded-lg border border-red-500/30 bg-panel p-6" data-testid="account-delete-section">
          <p className="font-mono text-xs uppercase tracking-[0.2em] text-slate-400">Delete account</p>
          <p className="mt-3 text-sm text-slate-400">
            Deletes your account, preferences, saved views and alerts, saved findings, password and email history, and signs you out on every device.
            It can't be undone. See the <Link to="/privacy" className="text-sky-400 underline underline-offset-2">privacy page</Link> for what is kept.
          </p>
          {renewing && <p className="mt-2 text-sm text-amber-300" data-testid="account-delete-cancel-first">Cancel Pro above first, so it can't renew.</p>}
          <Dialog onOpenChange={(open) => !open && setConfirmEmail("")}>
            <DialogTrigger render={<Button variant="destructive" className="mt-4" disabled={renewing} data-testid="account-delete-button" />}>Delete my account</DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>Delete your account?</DialogTitle>
                <DialogDescription>
                  Everything listed on this page is deleted now and can't be brought back. To confirm, type your email address.
                </DialogDescription>
              </DialogHeader>
              <form
                id="delete-account-form"
                onSubmit={(e) => {
                  e.preventDefault();
                  remove.mutate(confirmEmail);
                }}
                className="flex flex-col gap-1.5"
              >
                <Label htmlFor="delete-confirm-email">Your email address</Label>
                <Input
                  id="delete-confirm-email"
                  type="email"
                  autoComplete="off"
                  value={confirmEmail}
                  onChange={(e) => setConfirmEmail(e.target.value)}
                  placeholder={m?.email}
                  data-testid="account-delete-confirm-input"
                />
              </form>
              <DialogFooter>
                <DialogClose render={<Button variant="ghost" data-testid="account-delete-keep-button" />}>Keep my account</DialogClose>
                <Button
                  type="submit"
                  form="delete-account-form"
                  variant="destructive"
                  disabled={remove.isPending || confirmEmail.trim().toLowerCase() !== (m?.email ?? "").toLowerCase()}
                  data-testid="account-delete-confirm-button"
                >
                  {remove.isPending && <Loader2 className="size-4 animate-spin" />} Delete forever
                </Button>
              </DialogFooter>
            </DialogContent>
          </Dialog>
        </section>
      </div>
    </PageShell>
  );
}
