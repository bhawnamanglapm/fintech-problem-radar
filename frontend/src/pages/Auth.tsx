import { useState } from "react";
import { Link, Navigate, useNavigate, useSearchParams } from "react-router-dom";
import { useMutation } from "@tanstack/react-query";
import { KeyRound, Loader2, MailCheck } from "lucide-react";
import { Button, buttonVariants } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { PageShell } from "@/components/Layout";
import { RadarScope, MonoLabel } from "@/components/Radar";
import { ApiError, apiPost } from "@/lib/api";
import { errorDetail, useAuth } from "@/lib/auth";
import { beginSession } from "@/lib/session";
import { track } from "@/lib/analytics";
import { cn } from "@/lib/utils";
import { usePublicConfig } from "@/lib/hooks";

interface OkMessage {
  ok: boolean;
  message?: string;
  new_account?: boolean; // the sign-in that created the account (F10.2)
}

const IS_LOCAL = ["localhost", "127.0.0.1"].includes(window.location.hostname);

function AuthLayout({ children }: { children: React.ReactNode }) {
  const gate = !!usePublicConfig().data?.pro_gate;
  return (
    <PageShell>
      <div className="mx-auto grid min-h-[70vh] max-w-6xl items-center gap-10 px-5 py-12 lg:grid-cols-2 lg:px-8">
        <div className="hidden lg:block">
          <MonoLabel>Fintech Problem Radar</MonoLabel>
          <h1 className="mt-3 text-4xl font-bold tracking-tight">Real fintech problems, sourced and scored — every day.</h1>
          <p className="mt-3 text-slate-400">
            {gate
              ? "Free account: the daily email, with your choice of markets and categories. Pro: the live board, finding pages and trends."
              : "The board is open to everyone. An account adds the daily email, saved views with alerts, saved findings and your preferences."}
          </p>
          <RadarScope className="mt-10 w-64" />
        </div>
        <div className="flex items-center justify-center" data-testid="auth-form-container">
          <div className="w-full max-w-sm rounded-lg border border-slate-800 bg-panel p-6">{children}</div>
        </div>
      </div>
    </PageShell>
  );
}

// After any successful sign-in: forget the last account's cached data, learn the new session, go to the board.
function useFinishSignIn() {
  const { refresh } = useAuth();
  const navigate = useNavigate();
  return async (data?: OkMessage) => {
    if (data?.new_account) track("account_confirmed");
    beginSession();
    await refresh();
    navigate("/live", { replace: true });
  };
}

function GoogleButton({ signUp = false }: { signUp?: boolean }) {
  const { googleEnabled } = useAuth();
  if (!googleEnabled) return null;
  return (
    <>
      {/* A full page visit: the backend sends the browser on to Google and back. */}
      <a href="/api/auth/google/start" onClick={() => signUp && track("sign_up_started")} className={cn(buttonVariants({ variant: "outline" }), "w-full")} data-testid="auth-google-button">
        Continue with Google
      </a>
      <div className="my-5 flex items-center gap-3 text-xs text-slate-500">
        <span className="h-px flex-1 bg-slate-800" /> or <span className="h-px flex-1 bg-slate-800" />
      </div>
    </>
  );
}

function CheckEmail({ email, onBack }: { email: string; onBack: () => void }) {
  return (
    <div className="text-center" data-testid="auth-check-email">
      <MailCheck className="mx-auto size-10 text-emerald-400" />
      <h1 className="mt-4 text-2xl font-bold">Check your email</h1>
      <p className="mt-2 text-sm text-slate-400">
        If <span className="text-slate-200">{email}</span> can receive email, a sign-in link is on its way. It works once, for 15 minutes.
      </p>
      {IS_LOCAL && (
        <p className="mt-3 rounded-md border border-slate-800 px-3 py-2 text-xs text-slate-400" data-testid="auth-local-hint">
          Running on this computer? The link is also printed in the backend terminal.
        </p>
      )}
      <Button variant="ghost" className="mt-5" onClick={onBack} data-testid="auth-use-another-email">
        Use a different email
      </Button>
    </div>
  );
}

function AuthForm({ mode }: { mode: "sign-in" | "sign-up" }) {
  const { isLoaded, isSignedIn } = useAuth();
  const [params] = useSearchParams();
  const finish = useFinishSignIn();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [usePassword, setUsePassword] = useState(false);
  const [sentTo, setSentTo] = useState<string | null>(null);

  const link = useMutation({
    mutationFn: (to: string) => apiPost<OkMessage>("/auth/link", { email: to }),
    onSuccess: (_data, to) => setSentTo(to),
  });
  const passwordSignIn = useMutation({
    mutationFn: () => apiPost<OkMessage>("/auth/password", { email, password }),
    onSuccess: finish,
  });

  if (isLoaded && isSignedIn) return <Navigate to="/live" replace />;
  if (sentTo) return <CheckEmail email={sentTo} onBack={() => (setSentTo(null), link.reset())} />;

  const signUp = mode === "sign-up";
  const busy = link.isPending || passwordSignIn.isPending;
  const error = link.error ?? passwordSignIn.error;
  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    if (usePassword) passwordSignIn.mutate();
    else {
      if (signUp) track("sign_up_started");
      link.mutate(email.trim());
    }
  };

  return (
    <div data-testid={`auth-${mode}-form`}>
      <h1 className="text-2xl font-bold">{signUp ? "Create your free account" : "Sign in"}</h1>
      <p className="mt-1 text-sm text-slate-400">
        {signUp ? "No password needed: we email you a link. You can add a password later." : "Welcome back."}
      </p>
      {params.get("error") === "google" && (
        <p className="mt-4 rounded-md border border-red-500/30 bg-red-500/10 px-3 py-2 text-sm text-red-300" data-testid="auth-google-error">
          Google sign-in didn't finish. Try again, or use an email link.
        </p>
      )}

      <div className="mt-6">
        <GoogleButton signUp={signUp} />
        <form onSubmit={submit} className="flex flex-col gap-4">
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="auth-email">Email</Label>
            <Input id="auth-email" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} data-testid="auth-email-input" />
          </div>
          {usePassword && (
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="auth-password">Password</Label>
              <Input id="auth-password" type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} data-testid="auth-password-input" />
            </div>
          )}
          {error && (
            <p className="text-sm text-red-300" role="alert" data-testid="auth-error">
              {error instanceof ApiError && error.status === 429
                ? "Too many tries. Wait a few minutes, then try again."
                : errorDetail(error, "Something went wrong. Please try again.")}
            </p>
          )}
          <Button type="submit" disabled={busy} data-testid="auth-submit-button">
            {busy && <Loader2 className="size-4 animate-spin" />}
            {usePassword ? "Sign in" : signUp ? "Email me a link to create my account" : "Email me a sign-in link"}
          </Button>
        </form>
        {!signUp && (
          <button
            type="button"
            onClick={() => (setUsePassword(!usePassword), link.reset(), passwordSignIn.reset())}
            className="mt-3 flex items-center gap-1.5 text-sm text-slate-400 hover:text-white"
            data-testid="auth-toggle-password"
          >
            <KeyRound className="size-3.5" /> {usePassword ? "Email me a link instead" : "Use a password instead"}
          </button>
        )}
      </div>

      <p className="mt-6 text-sm text-slate-400">
        {signUp ? "Already have an account? " : "New here? "}
        <Link to={signUp ? "/sign-in" : "/sign-up"} className="text-sky-300 hover:text-sky-200" data-testid="auth-switch-link">
          {signUp ? "Sign in" : "Create a free account"}
        </Link>
      </p>
    </div>
  );
}

export function SignInPage() {
  return (
    <AuthLayout>
      <AuthForm mode="sign-in" />
    </AuthLayout>
  );
}

export function SignUpPage() {
  return (
    <AuthLayout>
      <AuthForm mode="sign-up" />
    </AuthLayout>
  );
}

// The emailed link opens this page. Signing in takes a click, so email scanners that open links
// can't use the one-time token up before the person does.
export function VerifyPage() {
  const [params] = useSearchParams();
  const token = params.get("token") ?? "";
  const finish = useFinishSignIn();
  const verify = useMutation({ mutationFn: () => apiPost<OkMessage>("/auth/verify", { token }), onSuccess: finish });

  return (
    <AuthLayout>
      <div className="text-center" data-testid="auth-verify">
        <h1 className="text-2xl font-bold">{token ? "Finish signing in" : "This link isn't complete"}</h1>
        {verify.isError ? (
          <>
            <p className="mt-2 text-sm text-red-300" role="alert" data-testid="auth-verify-error">
              {errorDetail(verify.error, "Could not sign you in. Ask for a new link.")}
            </p>
            <Link to="/sign-in" className={cn(buttonVariants({ variant: "outline" }), "mt-5")} data-testid="auth-verify-new-link">
              Get a new link
            </Link>
          </>
        ) : token ? (
          <>
            <p className="mt-2 text-sm text-slate-400">This link signs you in once, on this browser.</p>
            <Button className="mt-5 w-full" onClick={() => verify.mutate()} disabled={verify.isPending || verify.isSuccess} data-testid="auth-verify-button">
              {(verify.isPending || verify.isSuccess) && <Loader2 className="size-4 animate-spin" />} Sign in
            </Button>
          </>
        ) : (
          <Link to="/sign-in" className={cn(buttonVariants({ variant: "outline" }), "mt-5")} data-testid="auth-verify-new-link">
            Get a new link
          </Link>
        )}
      </div>
    </AuthLayout>
  );
}
