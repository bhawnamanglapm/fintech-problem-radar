import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2, Radar } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { ApiError, apiGet, apiPost } from "@/lib/api";
import type { SweepRun } from "@/lib/types";

export function useSweeps() {
  return useQuery({
    queryKey: ["sweeps"],
    queryFn: () => apiGet<SweepRun[]>("/admin/sweeps"),
    refetchInterval: (q) => (q.state.data?.some((s) => s.status === "running") ? 5000 : false),
  });
}

function conflictText(e: ApiError): string {
  const detail = (e.body as { detail?: unknown } | null)?.detail;
  return typeof detail === "string" ? detail : "A sweep is already running";
}

export function RunSweepButton() {
  const qc = useQueryClient();
  const sweeps = useSweeps();
  const running = sweeps.data?.some((s) => s.status === "running");
  const run = useMutation({
    mutationFn: () => apiPost<SweepRun>("/admin/sweeps"),
    onSuccess: () => {
      toast.success("Sweep started — this takes 1 to 3 minutes");
      qc.invalidateQueries({ queryKey: ["sweeps"] });
      qc.invalidateQueries({ queryKey: ["admin-spend"] });
    },
    // 409: a sweep is already running, or this month's AI limit is reached (the reply says which)
    onError: (e) => {
      toast.error(e instanceof ApiError && e.status === 409 ? conflictText(e) : "Could not start the sweep");
      qc.invalidateQueries({ queryKey: ["admin-spend"] });  // a refusal at the limit also raised an alert
      qc.invalidateQueries({ queryKey: ["admin-alerts"] });
    },
  });
  return (
    <Button onClick={() => run.mutate()} disabled={running || run.isPending} data-testid="run-sweep-button" className="gap-2">
      {running ? <Loader2 className="size-4 animate-spin" /> : <Radar className="size-4" />}
      {running ? "Sweeping the web…" : "Run sweep now"}
    </Button>
  );
}
