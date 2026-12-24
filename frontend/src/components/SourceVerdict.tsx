import { Badge } from "@/components/ui/badge";
import type { SourceReview } from "@/lib/types";

const VERDICTS = {
  safe: { label: "Safe to approve", tone: "border-emerald-500/50 text-emerald-300" },
  fix: { label: "Needs a fix", tone: "border-amber-500/50 text-amber-300" },
  reject: { label: "Not supported by the source", tone: "border-red-500/50 text-red-300" },
};

/** Claude's comparison of a finding with its source page: advice, the editor still decides. */
export function SourceVerdict({ review, note = true }: { review?: SourceReview | null; note?: boolean }) {
  const v = review && VERDICTS[review.verdict];
  return (
    <div data-testid="source-verdict">
      <Badge variant="outline" className={v ? v.tone : "text-slate-400"}>{v ? v.label : "Not compared with the source"}</Badge>
      {note && review?.note && <p className="mt-1 text-sm text-slate-300">{review.note}</p>}
    </div>
  );
}
