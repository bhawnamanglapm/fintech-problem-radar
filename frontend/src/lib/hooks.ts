import { useQuery } from "@tanstack/react-query";
import { useAuth } from "./auth";
import { apiGet } from "./api";
import type { Me, PublicStats } from "./types";

export function useMe() {
  const { isSignedIn } = useAuth();
  return useQuery({ queryKey: ["me"], queryFn: () => apiGet<Me>("/me"), enabled: !!isSignedIn, retry: 1 });
}

/** How many findings wait for an editor, for the admin menu (F5.3d). */
export function useReviewCount(enabled: boolean) {
  return useQuery({
    queryKey: ["review-count"],
    queryFn: () => apiGet<{ pending: number; reports: number }>("/admin/review/count"),
    enabled,
    refetchInterval: 60_000,
  });
}

export function useStats() {
  return useQuery({ queryKey: ["public-stats"], queryFn: () => apiGet<PublicStats>("/public/stats"), refetchInterval: 60000 });
}
