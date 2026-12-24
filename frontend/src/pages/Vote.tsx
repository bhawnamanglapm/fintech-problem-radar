import { Link, useSearchParams } from "react-router-dom";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Loader2, ThumbsDown, ThumbsUp } from "lucide-react";
import { Button, buttonVariants } from "@/components/ui/button";
import { PageShell } from "@/components/Layout";
import { MonoLabel } from "@/components/Radar";
import { apiGet, apiPost } from "@/lib/api";
import { track } from "@/lib/analytics";

interface EmailVote {
  title: string;
  useful: boolean | null;
}

/** Where the Yes / No links in the daily email land (F10.1c). Opening the page records nothing: mail scanners
 * open every link, so the vote counts only when the person presses Confirm. */
export default function VotePage() {
  const [params] = useSearchParams();
  const f = params.get("f") ?? "";
  const u = params.get("u") ?? "";
  const s = params.get("s") ?? "";
  const useful = params.get("v") !== "no";
  const ok = !!(f && u && s);
  const page = useQuery({
    queryKey: ["email-vote", f, u, s],
    queryFn: () => apiGet<EmailVote>(`/votes/email?${new URLSearchParams({ f, u, s })}`),
    enabled: ok,
    retry: false,
  });
  const confirm = useMutation({
    mutationFn: () => apiPost<EmailVote>("/votes/email", { f, u, s, useful }),
    onSuccess: () => track("vote", { finding_id: f, useful }),
  });

  return (
    <PageShell>
      <div className="mx-auto max-w-lg px-5 py-20 text-center" data-testid="vote-page">
        <MonoLabel>Was this useful?</MonoLabel>
        {!ok || page.isError ? (
          <>
            <h1 className="mt-3 text-3xl font-bold" data-testid="vote-status">This vote link isn't valid</h1>
            <p className="mt-2 text-slate-400">It may be from an old email, or the finding was taken down.</p>
          </>
        ) : confirm.isSuccess ? (
          <>
            <h1 className="mt-3 text-3xl font-bold" data-testid="vote-status">Thanks — noted</h1>
            <p className="mt-2 text-slate-400">You said “{page.data?.title}” was {useful ? "useful" : "not useful"}.</p>
            <Link to={`/finding/${f}`} className={`${buttonVariants({ variant: "outline" })} mt-6`} data-testid="vote-finding-link">Open the finding</Link>
          </>
        ) : (
          <>
            <h1 className="mt-3 text-2xl font-bold" data-testid="vote-question">{page.data?.title ?? "Loading…"}</h1>
            <p className="mt-3 text-slate-400">
              Record that this finding was <strong className="text-slate-200">{useful ? "useful" : "not useful"}</strong> to you?
              {page.data?.useful != null && page.data.useful !== useful && " This changes your earlier vote."}
            </p>
            <Button className="mt-6" onClick={() => confirm.mutate()} disabled={!page.data || confirm.isPending} data-testid="vote-confirm-button">
              {confirm.isPending ? <Loader2 className="size-4 animate-spin" /> : useful ? <ThumbsUp className="size-4" /> : <ThumbsDown className="size-4" />} Confirm
            </Button>
            {confirm.isError && <p className="mt-3 text-sm text-red-300">Could not save your vote. Try again.</p>}
          </>
        )}
      </div>
    </PageShell>
  );
}
