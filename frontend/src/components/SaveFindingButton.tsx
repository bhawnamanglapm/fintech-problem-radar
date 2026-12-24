import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bookmark, BookmarkCheck } from "lucide-react";
import { toast } from "sonner";
import { Button, buttonVariants } from "@/components/ui/button";
import { apiDelete, apiGet, apiPut } from "@/lib/api";
import { errorDetail, useAuth } from "@/lib/auth";
import type { SavedState } from "@/lib/types";

/** Save or remove a finding (F15.1b). Signed-out readers get a link to sign in instead. */
export function SaveFindingButton({ findingId }: { findingId: string }) {
  const { isSignedIn } = useAuth();
  const qc = useQueryClient();
  const key = ["saved", findingId];
  const state = useQuery({ queryKey: key, queryFn: () => apiGet<SavedState>(`/saved/${findingId}`), enabled: !!isSignedIn });
  const toggle = useMutation({
    mutationFn: (save: boolean) => (save ? apiPut<SavedState>(`/saved/${findingId}`) : apiDelete<SavedState>(`/saved/${findingId}`)),
    onSuccess: (data) => {
      qc.setQueryData(key, data);
      qc.invalidateQueries({ queryKey: ["saved-list"] });
      toast.success(data.saved ? "Saved. Find it under Saved findings." : "Removed from your saved findings");
    },
    onError: (e) => toast.error(errorDetail(e, "Could not save this finding")),
  });

  if (!isSignedIn) {
    return (
      <Link to="/sign-in" className={buttonVariants({ variant: "outline" })} data-testid="finding-save-sign-in">
        <Bookmark className="size-4" /> Sign in to save
      </Link>
    );
  }
  const saved = toggle.isPending ? toggle.variables : state.data?.saved;
  return (
    <Button
      variant="outline"
      className="gap-2"
      aria-pressed={!!saved}
      disabled={state.isPending || toggle.isPending}
      onClick={() => toggle.mutate(!saved)}
      data-testid="finding-save-button"
    >
      {saved ? <BookmarkCheck className="size-4 text-emerald-400" /> : <Bookmark className="size-4" />}
      {saved ? "Saved" : "Save"}
    </Button>
  );
}
