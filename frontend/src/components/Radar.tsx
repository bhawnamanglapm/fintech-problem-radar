import { cn } from "@/lib/utils";
import { CATEGORY_META, SEVERITY_META } from "@/lib/constants";
import type { Category } from "@/lib/types";

export function RadarDot({ className }: { className?: string }) {
  return (
    <span className={cn("relative inline-flex size-2.5", className)} aria-hidden>
      <span className="absolute inset-0 rounded-full bg-radar animate-radar-ping" />
      <span className="relative inline-flex size-2.5 rounded-full bg-radar" />
    </span>
  );
}

export function RadarScope({ className }: { className?: string }) {
  return (
    <div className={cn("relative aspect-square rounded-full border border-emerald-500/20 overflow-hidden", className)} aria-hidden>
      <div className="absolute inset-[16%] rounded-full border border-emerald-500/15" />
      <div className="absolute inset-[33%] rounded-full border border-emerald-500/15" />
      <div className="absolute left-1/2 top-0 h-full w-px bg-emerald-500/10" />
      <div className="absolute top-1/2 left-0 w-full h-px bg-emerald-500/10" />
      <div
        className="absolute inset-0 rounded-full animate-radar-spin"
        style={{ background: "conic-gradient(from 0deg, rgba(16,185,129,0.35), rgba(16,185,129,0) 22%, transparent 100%)" }}
      />
      <span className="absolute left-[64%] top-[28%] size-2 rounded-full bg-red-400 shadow-[0_0_12px_#F87171]" />
      <span className="absolute left-[30%] top-[58%] size-1.5 rounded-full bg-amber-300 shadow-[0_0_10px_#FCD34D]" />
      <span className="absolute left-[72%] top-[66%] size-1.5 rounded-full bg-sky-300 shadow-[0_0_10px_#7DD3FC]" />
    </div>
  );
}

export function CategoryBadge({ category, testId }: { category: Category; testId?: string }) {
  const m = CATEGORY_META[category];
  const Icon = m.icon;
  return (
    <span data-testid={testId} className={cn("inline-flex items-center gap-1 rounded px-2 py-0.5 text-xs font-medium", m.cls)}>
      <Icon className="size-3" /> {m.label}
    </span>
  );
}

export function SeverityBadge({ severity, testId }: { severity: number; testId?: string }) {
  const m = SEVERITY_META[severity] ?? SEVERITY_META[1];
  return (
    <span data-testid={testId} className={cn("inline-flex items-center gap-1 rounded px-2 py-0.5 font-mono text-[11px] uppercase tracking-wider", m.cls)}>
      {severity}/5 · {m.label}
    </span>
  );
}

export function MonoLabel({ children, className }: { children: React.ReactNode; className?: string }) {
  return <p className={cn("font-mono text-xs uppercase tracking-[0.2em] text-emerald-400", className)}>{children}</p>;
}
