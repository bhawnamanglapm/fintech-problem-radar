import { useCallback } from "react";
import { useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { SearchX } from "lucide-react";
import { apiGet } from "@/lib/api";
import { filtersFromParams, filtersToQuery } from "@/lib/constants";
import { FilterBar } from "@/components/FilterBar";
import { FindingCard, FindingCardSkeleton } from "@/components/FindingCard";
import type { Facets, FindingList, ViewFilters } from "@/lib/types";

// Shared board for the public demo and the Pro live board; filters live in the URL so views are shareable.
export function Board({ demo, aside }: { demo: boolean; aside?: (f: ViewFilters, set: (f: ViewFilters) => void) => React.ReactNode }) {
  const [params, setParams] = useSearchParams();
  const filters = filtersFromParams(params);
  const qs = filtersToQuery(filters);
  const setFilters = useCallback((f: ViewFilters) => setParams(new URLSearchParams(filtersToQuery(f)), { replace: true }), [setParams]);

  const list = useQuery({
    queryKey: ["findings", demo ? "demo" : "live", qs],
    queryFn: () => apiGet<FindingList>(`${demo ? "/demo/findings" : "/findings"}${qs ? `?${qs}` : ""}`),
  });
  const facets = useQuery({ queryKey: ["facets", demo], queryFn: () => apiGet<Facets>(`/facets?demo=${demo}`) });

  return (
    <div className="grid gap-6 lg:grid-cols-[1fr_260px]">
      <div className="min-w-0">
        <div className="sticky top-16 z-30 -mx-1 rounded-b-lg bg-[#0B0F17]/90 px-1 py-4 backdrop-blur-xl">
          <FilterBar value={filters} onChange={setFilters} facets={facets.data} />
        </div>
        <p className="mt-2 mb-4 font-mono text-xs text-slate-500" data-testid="board-result-count">
          {list.isError ? "Could not load findings right now." : list.data ? `${list.data.total} findings` : "Loading…"}
        </p>
        <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3" data-testid="board-grid">
          {list.isPending && Array.from({ length: 6 }).map((_, i) => <FindingCardSkeleton key={i} />)}
          {!list.isError && list.data?.items.map((f) => <FindingCard key={f.id} f={f} demo={demo} />)}
        </div>
        {!list.isError && list.data && list.data.items.length === 0 && (
          <div className="mt-10 flex flex-col items-center rounded-lg border border-dashed border-slate-800 py-14 text-center" data-testid="board-empty-state">
            <SearchX className="size-8 text-slate-600" />
            <p className="mt-3 text-slate-300">No findings match these filters.</p>
            <p className="text-sm text-slate-500">Try clearing a filter or a wider severity.</p>
          </div>
        )}
      </div>
      {aside && <aside className="lg:pt-4">{aside(filters, setFilters)}</aside>}
    </div>
  );
}
