import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ThumbsDown, ThumbsUp } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { apiGet, apiPut } from "@/lib/api";
import { errorDetail, useAuth } from "@/lib/auth";
import { track } from "@/lib/analytics";

interface VoteOut {
  useful: boolean | null;
}

/** "Was this useful?" (F10.1b): one vote per person per finding; pressing the other answer changes it. */
export function VoteBox({ findingId }: { findingId: string }) {
  const { isSignedIn } = useAuth();
  const qc = useQueryClient();
  const key = ["vote", findingId];
  const current = useQuery({ queryKey: key, queryFn: () => apiGet<VoteOut>(`/findings/${findingId}/vote`), enabled: !!isSignedIn });
  const vote = useMutation({
    mutationFn: (useful: boolean) => apiPut<VoteOut>(`/findings/${findingId}/vote`, { useful }),
    onSuccess: (data) => {
      qc.setQueryData(key, data);
      track("vote", { finding_id: findingId, useful: !!data.useful });
      toast.success("Thanks — noted.");
    },
    onError: (e) => toast.error(errorDetail(e, "Could not save your vote")),
  });
  const value = vote.isPending ? vote.variables : current.data?.useful;

  return (
    <div className="mt-6 rounded-lg border border-slate-800 bg-panel p-5" data-testid="finding-vote">
      <p id={`vote-${findingId}`} className="font-medium text-slate-200">Was this useful?</p>
      {isSignedIn ? (
        <div className="mt-3 flex gap-2" role="group" aria-labelledby={`vote-${findingId}`}>
          {([true, false] as const).map((useful) => (
            <Button
              key={String(useful)}
              variant={value === useful ? "default" : "outline"}
              size="sm"
              aria-pressed={value === useful}
              disabled={vote.isPending}
              onClick={() => vote.mutate(useful)}
              data-testid={`finding-vote-${useful ? "yes" : "no"}`}
            >
              {useful ? <ThumbsUp className="size-4" /> : <ThumbsDown className="size-4" />} {useful ? "Yes" : "No"}
            </Button>
          ))}
        </div>
      ) : (
        <p className="mt-2 text-sm text-slate-400">
          <Link to="/sign-in" className="text-sky-400 underline underline-offset-2">Sign in</Link> to tell us. It helps us find better problems.
        </p>
      )}
    </div>
  );
}
