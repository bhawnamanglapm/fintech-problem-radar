import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { PageShell } from "@/components/Layout";
import { MonoLabel } from "@/components/Radar";
import { apiGet } from "@/lib/api";
import type { CorrectionItem } from "@/lib/types";

/** F5.4b: every published finding an editor corrected after publishing, newest first. Public, like the notes. */
export default function Corrections() {
  const q = useQuery({ queryKey: ["corrections"], queryFn: () => apiGet<CorrectionItem[]>("/public/corrections") });
  return (
    <PageShell>
      <div className="mx-auto max-w-3xl px-5 pt-10 lg:px-8">
        <MonoLabel>Corrections</MonoLabel>
        <h1 className="mt-3 text-3xl font-bold tracking-tight">What we corrected, and when</h1>
        <p className="mt-3 text-slate-400">
          When an editor changes a finding after it has been published, the change is noted here and on the finding itself.
          Spotted a mistake? Use "Report an error" on any finding.
        </p>
        {q.isPending && <div className="mt-8 h-40 animate-pulse rounded-lg border border-slate-800 bg-panel" />}
        {q.isError && <p className="mt-8 text-slate-400">Corrections could not be loaded. Try again in a moment.</p>}
        {q.data && q.data.length === 0 && <p className="mt-8 text-slate-500" data-testid="corrections-empty">No corrections yet.</p>}
        {q.data && q.data.length > 0 && (
          <ul className="mt-8 space-y-4" data-testid="corrections-list">
            {q.data.map((c) => (
              <li key={c.id} className="rounded-lg border border-slate-800 bg-panel p-5" data-testid={`correction-${c.id}`}>
                <p className="font-mono text-xs text-slate-500">{new Date(c.corrected_at).toLocaleDateString()}</p>
                <Link to={`/finding/${c.id}`} className="mt-1 block font-semibold text-white hover:text-sky-300">{c.title}</Link>
                <p className="mt-2 text-sm text-slate-300">{c.correction_note}</p>
              </li>
            ))}
          </ul>
        )}
      </div>
    </PageShell>
  );
}
