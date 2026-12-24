import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bookmark, Trash2, Plus } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { apiDelete, apiGet, apiPost } from "@/lib/api";
import { CATEGORY_META, filtersToQuery, listOf } from "@/lib/constants";
import type { Category, SavedView, ViewFilters } from "@/lib/types";

function describe(f: ViewFilters): string {
  const parts = [
    listOf(f.category).map((c) => CATEGORY_META[c as Category]?.label ?? c).join(", "),
    f.severity_min ? `${f.severity_min}+ severity` : "",
    listOf(f.market ?? "").join(", "), f.brand, f.q ? `"${f.q}"` : "", f.sort === "severity" ? "most severe" : "",
  ].filter(Boolean);
  return parts.join(" · ") || "Everything";
}

export function SavedViews({ current, apply }: { current: ViewFilters; apply: (f: ViewFilters) => void }) {
  const qc = useQueryClient();
  const [name, setName] = useState("");
  const views = useQuery({ queryKey: ["views"], queryFn: () => apiGet<SavedView[]>("/views") });
  const save = useMutation({
    mutationFn: () => apiPost<SavedView>("/views", { name: name.trim(), filters: current }),
    onSuccess: () => {
      setName("");
      toast.success("View saved");
      qc.invalidateQueries({ queryKey: ["views"] });
    },
    onError: () => toast.error("Could not save this view"),
  });
  const remove = useMutation({
    mutationFn: (id: string) => apiDelete(`/views/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["views"] }),
  });
  const currentQs = filtersToQuery(current);

  return (
    <div className="rounded-lg border border-slate-800 bg-panel p-4" data-testid="saved-views-panel">
      <p className="flex items-center gap-2 font-mono text-xs uppercase tracking-[0.2em] text-emerald-400">
        <Bookmark className="size-3.5" /> Saved views
      </p>
      <form
        className="mt-3 flex gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          if (name.trim()) save.mutate();
        }}
      >
        <Input data-testid="saved-view-name-input" value={name} onChange={(e) => setName(e.target.value)} placeholder="Name this filter" maxLength={60} className="bg-[#0B0F17]" />
        <Button type="submit" size="icon" disabled={!name.trim() || save.isPending} data-testid="saved-view-save-button" aria-label="Save view">
          <Plus className="size-4" />
        </Button>
      </form>
      <ul className="mt-3 flex flex-col gap-1.5">
        {views.data?.length === 0 && <li className="text-xs text-slate-500" data-testid="saved-views-empty">Set some filters, give them a name and save.</li>}
        {views.data?.map((v) => {
          const isActive = filtersToQuery(v.filters) === currentQs;
          return (
            <li key={v.id} className="group flex items-center gap-1">
              <button
                onClick={() => apply(v.filters)}
                data-testid={`saved-view-apply-${v.id}`}
                className={`flex-1 rounded-md px-2.5 py-2 text-left transition-colors duration-150 ${isActive ? "bg-sky-500/10 text-sky-200" : "hover:bg-slate-800/70 text-slate-300"}`}
              >
                <span className="block text-sm font-medium">{v.name}</span>
                <span className="block truncate text-[11px] text-slate-500">{describe(v.filters)}</span>
              </button>
              <Button variant="ghost" size="icon-sm" onClick={() => remove.mutate(v.id)} data-testid={`saved-view-delete-${v.id}`} aria-label={`Delete ${v.name}`}>
                <Trash2 className="size-3.5 text-slate-500" />
              </Button>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
