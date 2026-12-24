import { useEffect, useState } from "react";
import { Globe2, Search, X } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { CATEGORIES, CATEGORY_META, EMPTY_FILTERS, MARKETS, SEVERITY_META, listOf, toggleIn } from "@/lib/constants";
import { cn } from "@/lib/utils";
import type { Facets, ViewFilters } from "@/lib/types";

const ALL = "__all";

function Chip({ on, onClick, testId, children }: { on: boolean; onClick: () => void; testId: string; children: React.ReactNode }) {
  return (
    <button
      type="button"
      aria-pressed={on}
      data-testid={testId}
      onClick={onClick}
      className={cn("inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs transition-colors duration-150",
        on ? "border-sky-500/60 bg-sky-500/10 text-sky-200" : "border-slate-700 text-slate-400 hover:text-white")}
    >
      {children}
    </button>
  );
}

// Categories and markets each take several choices, and work together (F7.1). Every filter is in the page
// address, so a filtered board can be shared by link.
export function FilterBar({ value, onChange, facets }: { value: ViewFilters; onChange: (f: ViewFilters) => void; facets?: Facets }) {
  const [q, setQ] = useState(value.q);
  useEffect(() => setQ(value.q), [value.q]);
  useEffect(() => {
    const t = setTimeout(() => {
      if (q !== value.q) onChange({ ...value, q });
    }, 350);
    return () => clearTimeout(t);
  }, [q, value, onChange]);

  const set = (patch: Partial<ViewFilters>) => onChange({ ...value, ...patch });
  const active = JSON.stringify({ ...value, sort: "newest" }) !== JSON.stringify({ ...EMPTY_FILTERS });
  const categories = listOf(value.category);
  const markets = listOf(value.market);

  return (
    <div className="flex flex-col gap-3" data-testid="filter-bar">
      <div className="flex flex-wrap gap-2" role="group" aria-label="Categories">
        <Chip on={categories.length === 0} onClick={() => set({ category: "" })} testId="filter-category-all">All categories</Chip>
        {CATEGORIES.map((c) => {
          const M = CATEGORY_META[c];
          const Icon = M.icon;
          return (
            <Chip key={c} on={categories.includes(c)} onClick={() => set({ category: toggleIn(value.category, c, CATEGORIES) })}
                  testId={`filter-category-${c}`}>
              <Icon className="size-3" /> {M.label}
            </Chip>
          );
        })}
      </div>
      <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Markets">
        <Chip on={markets.length === 0} onClick={() => set({ market: "" })} testId="filter-market-all">All markets</Chip>
        {MARKETS.map((m) => (
          <Chip key={m} on={markets.includes(m)} onClick={() => set({ market: toggleIn(value.market, m, MARKETS) })}
                testId={`filter-market-${m}`}>
            {m}
          </Chip>
        ))}
        {markets.length > 0 && (
          <span className="inline-flex items-center gap-1 text-xs text-slate-500" data-testid="filter-market-global-note">
            <Globe2 className="size-3" /> Global findings are included
          </span>
        )}
      </div>
      <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-[1.6fr_1fr_1fr_1fr_auto]">
        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-slate-500" />
          <Input aria-label="Search findings" data-testid="filter-search-input" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search problems, brands, ideas…" className="pl-9 bg-[#0B0F17]" />
        </div>
        <Select value={value.severity_min ? String(value.severity_min) : ALL} onValueChange={(v: string) => set({ severity_min: v === ALL ? 0 : Number(v) })}>
          <SelectTrigger aria-label="Minimum severity" data-testid="filter-severity-select" className="w-full bg-[#0B0F17]">
            <SelectValue>{(v) => (v === ALL || !v ? "Any severity" : `${v}+ · ${SEVERITY_META[Number(v)]?.label ?? ""}`)}</SelectValue>
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ALL}>Any severity</SelectItem>
            {[5, 4, 3, 2].map((s) => (
              <SelectItem key={s} value={String(s)} data-testid={`filter-severity-option-${s}`}>{s}+ · {SEVERITY_META[s].label}</SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Select value={value.brand || ALL} onValueChange={(v: string) => set({ brand: v === ALL ? "" : v })}>
          <SelectTrigger aria-label="Brand" data-testid="filter-brand-select" className="w-full bg-[#0B0F17]">
            <SelectValue>{(v) => (v === ALL || !v ? "Any brand" : String(v))}</SelectValue>
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ALL}>Any brand</SelectItem>
            {(facets?.brands ?? []).map((b) => <SelectItem key={b} value={b}>{b}</SelectItem>)}
          </SelectContent>
        </Select>
        <Select value={value.sort} onValueChange={(v: string) => set({ sort: v === "severity" ? "severity" : "newest" })}>
          <SelectTrigger aria-label="Sort order" data-testid="filter-sort-select" className="w-full bg-[#0B0F17]">
            <SelectValue>{(v) => (v === "severity" ? "Most severe" : "Newest first")}</SelectValue>
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="newest">Newest first</SelectItem>
            <SelectItem value="severity">Most severe</SelectItem>
          </SelectContent>
        </Select>
        <Button variant="ghost" size="sm" disabled={!active} onClick={() => onChange(EMPTY_FILTERS)} data-testid="filter-clear-button" className="h-9">
          <X className="size-4" /> Clear all
        </Button>
      </div>
    </div>
  );
}
