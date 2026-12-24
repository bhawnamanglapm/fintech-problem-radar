import { useState } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, BellOff, Bookmark, Trash2, Plus } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { apiDelete, apiGet, apiPost, apiPut } from "@/lib/api";
import { errorDetail } from "@/lib/auth";
import { useMe } from "@/lib/hooks";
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
  // F15.2c: an alert puts new matching findings in the daily email; one switch turns every alert off
  const setAlert = useMutation({
    mutationFn: ({ id, alert }: { id: string; alert: boolean }) => apiPut<SavedView>(`/views/${id}/alert`, { alert }),
    onSuccess: (v) => {
      qc.setQueryData<SavedView[]>(["views"], (old) => old?.map((o) => (o.id === v.id ? v : o)));
      toast.success(v.alert ? `Alert on: new matches for "${v.name}" come in your daily email` : `Alert off for "${v.name}"`);
    },
    onError: (e) => toast.error(errorDetail(e, "Could not change the alert")),
  });
  const allOff = useMutation({
    mutationFn: () => apiPost<{ turned_off: number }>("/views/alerts/off"),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["views"] });
      toast.success("All alerts are off");
    },
    onError: (e) => toast.error(errorDetail(e, "Could not turn the alerts off")),
  });
  const me = useMe();
  const anyAlert = !!views.data?.some((v) => v.alert);
  const emailOff = anyAlert && me.data && !me.data.prefs.email_on;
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
              <Button
                variant="ghost"
                size="icon-sm"
                aria-pressed={v.alert}
                disabled={setAlert.isPending}
                onClick={() => setAlert.mutate({ id: v.id, alert: !v.alert })}
                data-testid={`saved-view-alert-${v.id}`}
                aria-label={v.alert ? `Turn off the alert for ${v.name}` : `Alert me about new findings in ${v.name}`}
                title={v.alert ? "Alert on: new matches come in your daily email" : "Turn on an alert"}
              >
                {v.alert ? <Bell className="size-3.5 text-emerald-400" /> : <BellOff className="size-3.5 text-slate-500" />}
              </Button>
              <Button variant="ghost" size="icon-sm" onClick={() => remove.mutate(v.id)} data-testid={`saved-view-delete-${v.id}`} aria-label={`Delete ${v.name}`}>
                <Trash2 className="size-3.5 text-slate-500" />
              </Button>
            </li>
          );
        })}
      </ul>
      {!!views.data?.length && (
        <p className="mt-3 text-[11px] leading-relaxed text-slate-500" data-testid="saved-views-alert-help">
          The bell turns on an alert: new published findings that match come in your daily email, up to 5 a day across all alerts.
          {anyAlert && (
            <>
              {" "}
              <button type="button" onClick={() => allOff.mutate()} disabled={allOff.isPending} className="text-sky-400 underline underline-offset-2 hover:text-sky-300" data-testid="saved-views-alerts-off">
                Turn all alerts off
              </button>
            </>
          )}
        </p>
      )}
      {emailOff && (
        <p className="mt-2 rounded-md border border-amber-500/30 bg-amber-500/10 px-2.5 py-2 text-[11px] text-amber-100" data-testid="saved-views-email-off">
          Your daily email is off, so alerts can't reach you. <Link to="/account" className="underline underline-offset-2">Turn it on in Account</Link>.
        </p>
      )}
    </div>
  );
}
