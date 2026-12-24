import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bookmark, MapPin, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { PageShell } from "@/components/Layout";
import { CategoryBadge, MonoLabel, SeverityBadge } from "@/components/Radar";
import { Button } from "@/components/ui/button";
import { apiDelete, apiGet, apiPost } from "@/lib/api";
import { errorDetail, useAuth } from "@/lib/auth";
import { usePublicConfig } from "@/lib/hooks";
import type { SavedList } from "@/lib/types";

/** F15.1b: the findings this person saved, most recently saved first, each with a remove button. */
export default function Saved() {
  const { isSignedIn, isLoaded } = useAuth();
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["saved-list"], queryFn: () => apiGet<SavedList>("/saved"), enabled: !!isSignedIn });
  const remove = useMutation({
    mutationFn: (id: string) => apiDelete(`/saved/${id}`),
    onSuccess: (_, id) => {
      qc.setQueryData<SavedList>(["saved-list"], (old) => old && { ...old, items: old.items.filter((i) => i.finding.id !== id) });
      qc.invalidateQueries({ queryKey: ["saved", id] });
      toast.success("Removed from your saved findings");
    },
    onError: (e) => toast.error(errorDetail(e, "Could not remove it. Try again.")),
  });
  const clear = useMutation({
    mutationFn: () => apiPost<{ removed: number }>("/saved/clear-withdrawn"),
    onSuccess: (r) => {
      qc.invalidateQueries({ queryKey: ["saved-list"] });
      toast.success(r.removed ? `Removed ${r.removed} withdrawn finding${r.removed === 1 ? "" : "s"}` : "Nothing withdrawn to remove");
    },
    onError: (e) => toast.error(errorDetail(e, "Could not remove them. Try again.")),
  });
  const gate = !!usePublicConfig().data?.pro_gate;

  return (
    <PageShell>
      <div className="mx-auto max-w-3xl px-5 pt-10 lg:px-8">
        <MonoLabel className="flex items-center gap-2"><Bookmark className="size-3.5" /> Saved findings</MonoLabel>
        <h1 className="mt-3 text-3xl font-bold tracking-tight">Findings you saved</h1>
        <p className="mt-3 text-slate-400">Save a finding from its page to keep it here. Only you can see this list.</p>
        {isLoaded && !isSignedIn && (
          <p className="mt-8 text-slate-300" data-testid="saved-sign-in">
            <Link to="/sign-in" className="text-sky-400 underline underline-offset-2">Sign in</Link> to see the findings you saved.
          </p>
        )}
        {isSignedIn && q.isPending && <div className="mt-8 h-40 animate-pulse rounded-lg border border-slate-800 bg-panel" />}
        {q.isError && <p className="mt-8 text-slate-400">Your saved findings could not be loaded. Try again in a moment.</p>}
        {q.data && q.data.items.length === 0 && (
          <p className="mt-8 text-slate-500" data-testid="saved-empty">
            Nothing saved yet. Open a finding on the <Link to="/live" className="text-sky-400 hover:text-sky-300">live board</Link> and press Save.
          </p>
        )}
        {q.data && q.data.items.length > 0 && (
          <ul className="mt-8 space-y-3" data-testid="saved-list">
            {q.data.items.map(({ finding: f, saved_at }) => (
              <li key={f.id} className="flex items-start gap-3 rounded-lg border border-slate-800 bg-panel p-4" data-testid={`saved-item-${f.id}`}>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <CategoryBadge category={f.category} />
                    <SeverityBadge severity={f.severity} />
                    {f.market && <span className="inline-flex items-center gap-1 text-xs text-slate-400"><MapPin className="size-3" />{f.market}</span>}
                    {f.is_demo && <span className="rounded bg-amber-400/10 px-1.5 py-0.5 text-[11px] text-amber-200">Sample</span>}
                  </div>
                  <Link to={`${f.is_demo ? "/demo/finding" : "/finding"}/${f.id}`} className="mt-2 block font-semibold text-white hover:text-sky-300" data-testid={`saved-link-${f.id}`}>
                    {f.title}
                  </Link>
                  <p className="mt-1 font-mono text-xs text-slate-500">Saved {new Date(saved_at).toLocaleDateString()}</p>
                </div>
                <Button variant="ghost" size="icon-sm" disabled={remove.isPending} onClick={() => remove.mutate(f.id)} aria-label={`Remove ${f.title}`} data-testid={`saved-remove-${f.id}`}>
                  <Trash2 className="size-4 text-slate-400" />
                </Button>
              </li>
            ))}
          </ul>
        )}
        {q.data && q.data.unavailable > 0 && (
          <p className="mt-4 text-sm text-slate-500" data-testid="saved-unavailable">
            {q.data.unavailable === 1 ? "One finding you saved is" : `${q.data.unavailable} findings you saved are`} not shown:
            {gate ? " withdrawn by an editor, or on the live board, which needs Pro." : " withdrawn by an editor."}{" "}
            <button type="button" onClick={() => clear.mutate()} disabled={clear.isPending} className="text-sky-400 underline underline-offset-2 hover:text-sky-300" data-testid="saved-clear-withdrawn">
              Remove the withdrawn ones
            </button>
          </p>
        )}
      </div>
    </PageShell>
  );
}
