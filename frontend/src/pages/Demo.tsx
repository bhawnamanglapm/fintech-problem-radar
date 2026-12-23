import { Link } from "react-router-dom";
import { FlaskConical } from "lucide-react";
import { buttonVariants } from "@/components/ui/button";
import { PageShell } from "@/components/Layout";
import { Board } from "@/components/Board";
import { MonoLabel } from "@/components/Radar";

export default function Demo() {
  return (
    <PageShell>
      <div className="mx-auto max-w-7xl px-5 pt-10 lg:px-8">
        <div className="flex flex-wrap items-start justify-between gap-4 rounded-lg border border-amber-400/25 bg-amber-400/5 p-4" data-testid="demo-banner">
          <div className="flex gap-3">
            <FlaskConical className="mt-0.5 size-5 text-amber-300" />
            <div>
              <p className="font-medium text-amber-100">Sample demo — a replay of a saved sweep with example data</p>
              <p className="text-sm text-amber-100/70">Brands are placeholders. The live board has today's real, sourced findings.</p>
            </div>
          </div>
          <Link to="/pricing" className={buttonVariants({ size: "sm" })} data-testid="demo-get-pro-button">Get the live board</Link>
        </div>
        <MonoLabel className="mt-10">Demo board</MonoLabel>
        <h1 className="mt-2 text-4xl font-bold tracking-tight">What a sweep looks like</h1>
        <p className="mt-2 max-w-2xl text-slate-400">Search, filter by category, severity, region or brand, and open any card for the full problem story and product idea.</p>
        <div className="mt-4">
          <Board demo />
        </div>
      </div>
    </PageShell>
  );
}
