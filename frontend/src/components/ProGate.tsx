import { Link } from "react-router-dom";
import { useAuth } from "@clerk/react";
import { Lock, Sparkles } from "lucide-react";
import { buttonVariants } from "@/components/ui/button";
import { cn } from "@/lib/utils";

// Upsell panel for signed-out and Free visitors on Pro-only surfaces.
export function ProGate({ title, body, testId }: { title: string; body: string; testId: string }) {
  const { isSignedIn } = useAuth();
  return (
    <div className="relative overflow-hidden rounded-xl border border-slate-800 bg-panel p-8 sm:p-12" data-testid={testId}>
      <div className="absolute inset-0 bg-grid opacity-60" />
      <div className="relative max-w-xl">
        <span className="inline-flex size-11 items-center justify-center rounded-lg bg-emerald-500/15">
          <Lock className="size-5 text-emerald-300" />
        </span>
        <h2 className="mt-5 text-3xl font-semibold tracking-tight">{title}</h2>
        <p className="mt-3 text-slate-400">{body}</p>
        <div className="mt-7 flex flex-wrap gap-3">
          {isSignedIn ? (
            <Link to="/pricing" className={cn(buttonVariants({ size: "lg" }), "gap-2")} data-testid={`${testId}-get-pro-button`}>
              <Sparkles className="size-4" /> Get Pro for ₹1
            </Link>
          ) : (
            <Link to="/sign-up" className={buttonVariants({ size: "lg" })} data-testid={`${testId}-sign-up-button`}>
              Create free account
            </Link>
          )}
          <Link to="/demo" className={buttonVariants({ size: "lg", variant: "outline" })} data-testid={`${testId}-demo-button`}>
            See the sample demo
          </Link>
        </div>
      </div>
    </div>
  );
}
