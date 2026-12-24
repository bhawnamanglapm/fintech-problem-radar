import { useQuery } from "@tanstack/react-query";
import { useAuth } from "./auth";
import { apiGet } from "./api";
import type { Me, Plan, PlanKey, PublicConfig, PublicStats } from "./types";

export function useMe() {
  const { isSignedIn } = useAuth();
  return useQuery({ queryKey: ["me"], queryFn: () => apiGet<Me>("/me"), enabled: !!isSignedIn, retry: 1 });
}

/** Pro prices, set on the server (F16.1b). */
export function usePlans() {
  const q = useQuery({ queryKey: ["plans"], queryFn: () => apiGet<{ plans: Plan[] }>("/billing/plans"), staleTime: 10 * 60_000 });
  const find = (key: PlanKey) => q.data?.plans.find((p) => p.plan === key);
  return { ...q, price: (key: PlanKey) => formatPrice(find(key)) };
}

/** 100 paise → "₹1", 19950 → "₹199.50". */
export function formatPrice(p?: Plan): string {
  if (!p) return "…";
  const whole = p.amount % 100 === 0;
  return new Intl.NumberFormat("en-IN", { style: "currency", currency: p.currency, minimumFractionDigits: whole ? 0 : 2, maximumFractionDigits: 2 }).format(p.amount / 100);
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

/** Whether the Pro gate is on (F6.2a). Off while the product is free. */
export function usePublicConfig() {
  return useQuery({ queryKey: ["public-config"], queryFn: () => apiGet<PublicConfig>("/public/config"), staleTime: 5 * 60_000 });
}

/** Can this visitor open the live board and finding pages? Everyone can while the gate is off. If the setting
 * cannot be read, the page tries anyway: the API still enforces the gate. */
export function useBoardAccess() {
  const { isSignedIn } = useAuth();
  const cfg = usePublicConfig();
  const me = useMe();
  const gate = cfg.isError ? false : cfg.data?.pro_gate;
  const checking = gate === undefined || (gate && !!isSignedIn && me.isPending);
  return { checking, gate: !!gate, allowed: gate === false || !!me.data?.is_pro };
}

export function useStats() {
  return useQuery({ queryKey: ["public-stats"], queryFn: () => apiGet<PublicStats>("/public/stats"), refetchInterval: 60000 });
}
