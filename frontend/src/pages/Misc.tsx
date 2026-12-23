import { useEffect } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useMutation } from "@tanstack/react-query";
import { MailX, MailCheck } from "lucide-react";
import { buttonVariants } from "@/components/ui/button";
import { PageShell } from "@/components/Layout";
import { apiPost } from "@/lib/api";

export function Unsubscribe() {
  const [params] = useSearchParams();
  const token = params.get("token") ?? "";
  const unsub = useMutation({ mutationFn: () => apiPost("/unsubscribe", { token }) });
  const { mutate } = unsub;
  useEffect(() => {
    if (token) mutate();
  }, [token, mutate]);
  const ok = unsub.isSuccess;
  return (
    <PageShell>
      <div className="mx-auto max-w-lg px-5 py-24 text-center" data-testid="unsubscribe-page">
        {ok ? <MailCheck className="mx-auto size-10 text-emerald-400" /> : <MailX className="mx-auto size-10 text-slate-500" />}
        <h1 className="mt-4 text-3xl font-bold" data-testid="unsubscribe-status">
          {!token || unsub.isError ? "This link isn't valid" : ok ? "You're unsubscribed" : "Unsubscribing…"}
        </h1>
        <p className="mt-2 text-slate-400">{ok ? "No more digest emails. You can switch them back on from your account page any time." : "You can manage emails from your account page."}</p>
        <Link to="/account" className={`${buttonVariants({ variant: "outline" })} mt-6`} data-testid="unsubscribe-account-link">Go to account</Link>
      </div>
    </PageShell>
  );
}

export function NotFound() {
  return (
    <PageShell>
      <div className="mx-auto max-w-lg px-5 py-24 text-center" data-testid="not-found-page">
        <p className="font-mono text-emerald-400">404 · off the radar</p>
        <h1 className="mt-3 text-3xl font-bold">This page doesn't exist</h1>
        <Link to="/" className={`${buttonVariants()} mt-6`} data-testid="not-found-home-link">Back home</Link>
      </div>
    </PageShell>
  );
}
