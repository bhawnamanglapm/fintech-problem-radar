import { Link } from "react-router-dom";
import { ArrowUpRight, Building2, MapPin, Lightbulb } from "lucide-react";
import { CategoryBadge, SeverityBadge } from "@/components/Radar";
import { timeAgo } from "@/lib/constants";
import type { Finding } from "@/lib/types";
import { track } from "@/lib/analytics";

export function FindingCard({ f, demo }: { f: Finding; demo: boolean }) {
  const href = demo ? `/demo/finding/${f.id}` : `/finding/${f.id}`;
  return (
    <Link
      to={href}
      onClick={() => track("finding_clicked", { finding_id: f.id })}
      data-testid={`finding-card-${f.id}`}
      className="group flex flex-col rounded-lg border border-slate-800 bg-panel p-5 transition-[transform,border-color,background-color] duration-200 hover:-translate-y-0.5 hover:border-sky-500/50 hover:bg-[#151e2f] animate-fade-up"
    >
      <div className="flex flex-wrap items-center gap-2">
        <CategoryBadge category={f.category} />
        <SeverityBadge severity={f.severity} />
        <span className="ml-auto font-mono text-[11px] text-slate-500">{timeAgo(f.found_at)}</span>
      </div>
      <h2 className="mt-3 font-heading text-[17px] font-semibold leading-snug text-slate-100 group-hover:text-white" data-testid="finding-card-title">
        {f.title}
      </h2>
      <p className="mt-2 line-clamp-3 text-sm leading-relaxed text-slate-400">{f.summary}</p>
      <div className="mt-4 flex items-start gap-2 rounded-md border border-emerald-500/15 bg-emerald-500/5 p-3 text-sm text-emerald-100">
        <Lightbulb className="mt-0.5 size-4 shrink-0 text-emerald-400" />
        <span className="line-clamp-2">{f.product_idea}</span>
      </div>
      <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-500">
        {f.market && <span className="inline-flex items-center gap-1" data-testid="finding-card-market"><MapPin className="size-3" />{f.market}</span>}
        {f.companies.length > 0 && (
          <span className="inline-flex items-center gap-1 truncate max-w-[60%]"><Building2 className="size-3" />{f.companies.slice(0, 3).join(", ")}</span>
        )}
        <ArrowUpRight className="ml-auto size-4 text-slate-600 transition-colors group-hover:text-sky-400" />
      </div>
    </Link>
  );
}

export function FindingCardSkeleton() {
  return <div className="h-64 rounded-lg border border-slate-800 bg-panel/60 animate-pulse" />;
}
