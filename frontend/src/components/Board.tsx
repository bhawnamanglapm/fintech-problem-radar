import { useCallback } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { useInfiniteQuery, useQuery } from "@tanstack/react-query";
import { SearchX } from "lucide-react";
import { Button } from "@/components/ui/button";
import { apiGet } from "@/lib/api";
import { filtersFromParams, filtersToQuery } from "@/lib/constants";
import { FilterBar } from "@/components/FilterBar";
import { FindingCard, FindingCardSkeleton } from "@/components/FindingCard";
import type { Facets, FindingList, ViewFilters } from "@/lib/types";

// Shared board for the demo and the live board; filters live in the URL so views are shareable. Results load
// a page at a time (F6.2b).
export function Board({ demo, aside }: { demo: boolean; aside?: (f: ViewFilters, set: (f: ViewFilters) => void) => React.ReactNode }) {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const filters = filtersFromParams(params);
  const qs = filtersToQuery(filters);
  // The address is written as is, so a shared link keeps readable commas (market=India,UK).
  const setFilters = useCallback((f: ViewFilters) => {
    const next = filtersToQuery(f);
    navigate({ search: next ? `?${next}` : "" }, { replace: true });
  }, [navigate]);

  const list = useInfiniteQuery({
    queryKey: ["findings", demo ? "demo" : "live", qs],
    queryFn: ({ pageParam }) => apiGet<FindingList>(`${demo ? "/demo/findings" : "/findings"}?${qs ? `${qs}&` : ""}page=${pageParam}`),
    initialPageParam: 1,
    getNextPageParam: (last) => (last.has_more ? last.page + 1 : undefined),
  });
  const items = list.data?.pages.flatMap((p) => p.items) ?? [];
  const total = list.data?.pages[0]?.total ?? 0;
  const facets = useQuery({ queryKey: ["facets", demo], queryFn: () => apiGet<Facets>(`/facets?demo=${demo}`) });

  return (
    <div className="grid gap-6 lg:grid-cols-[1fr_260px]">
      <div className="min-w-0">
        <div className="sticky top-16 z-30 -mx-1 rounded-b-lg bg-[#0B0F17]/90 px-1 py-4 backdrop-blur-xl">
          <FilterBar value={filters} onChange={setFilters} facets={facets.data} />
        </div>
        <p className="mt-2 mb-4 font-mono text-xs text-slate-500" data-testid="board-result-count">
          {list.isError && !list.data ? "" : list.data ? `${total} finding${total === 1 ? "" : "s"}${items.length < total ? ` · showing ${items.length}` : ""}` : "Loading…"}
        </p>
        <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3" data-testid="board-grid">
          {list.isPending && Array.from({ length: 6 }).map((_, i) => <FindingCardSkeleton key={i} />)}
          {items.map((f) => <FindingCard key={f.id} f={f} demo={demo} />)}
        </div>
        {list.isError && !list.data && (
          <div className="mt-10 flex flex-col items-center rounded-lg border border-dashed border-slate-800 py-14 text-center" data-testid="board-error-state">
            <p className="text-slate-300">Findings could not be loaded right now.</p>
            <Button variant="outline" className="mt-4" onClick={() => list.refetch()} data-testid="board-retry-button">Try again</Button>
          </div>
        )}
        {list.hasNextPage && (
          <div className="mt-8 flex justify-center">
            <Button variant="outline" onClick={() => list.fetchNextPage()} disabled={list.isFetchingNextPage} data-testid="board-load-more-button">
              {list.isFetchingNextPage ? "Loading…" : "Load more"}
            </Button>
          </div>
        )}
        {list.isFetchNextPageError && <p className="mt-3 text-center text-sm text-slate-400">More findings could not be loaded. Try again.</p>}
        {list.data && total === 0 && (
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
