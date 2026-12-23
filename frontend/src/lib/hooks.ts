import { useQuery } from "@tanstack/react-query";
import { useAuth } from "@clerk/react";
import { apiGet } from "./api";
import type { Me, PublicStats } from "./types";

export function useMe() {
  const { isSignedIn } = useAuth();
  return useQuery({ queryKey: ["me"], queryFn: () => apiGet<Me>("/me"), enabled: !!isSignedIn, retry: 1 });
}

export function useStats() {
  return useQuery({ queryKey: ["public-stats"], queryFn: () => apiGet<PublicStats>("/public/stats"), refetchInterval: 60000 });
}
