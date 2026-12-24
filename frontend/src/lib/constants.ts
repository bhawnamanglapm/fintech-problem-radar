import { UserX, Landmark, ServerCrash, Building2 } from "lucide-react";
import type { LucideIcon } from "lucide-react";
import type { Category, Confidence, KeyDateLabel, ViewFilters } from "./types";

export const CATEGORIES: Category[] = ["customer_pain", "regulation", "outage", "industry"];

export const CATEGORY_META: Record<Category, { label: string; blurb: string; icon: LucideIcon; cls: string; color: string }> = {
  customer_pain: { label: "Customer pain", blurb: "Failed payments, refund and chargeback fights, KYC lockouts, surprise fees, fraud and poor support", icon: UserX, cls: "bg-[#1E3A8A] text-[#BFDBFE]", color: "#60A5FA" },
  regulation: { label: "Regulation", blurb: "New rules, guidelines, licences, enforcement actions and fines from regulators", icon: Landmark, cls: "bg-[#4C1D95] text-[#E9D5FF]", color: "#C084FC" },
  outage: { label: "Outages & app failures", blurb: "Payment, banking and UPI downtime, app bugs, broken flows and data breaches", icon: ServerCrash, cls: "bg-[#134E4A] text-[#99F6E4]", color: "#2DD4BF" },
  industry: { label: "Industry", blurb: "Shutdowns, layoffs, funding crunches, partner bank exits and pricing shocks", icon: Building2, cls: "bg-[#312E81] text-[#C7D2FE]", color: "#818CF8" },
};

export const SEVERITY_META: Record<number, { label: string; cls: string; color: string }> = {
  5: { label: "Critical", cls: "bg-[#7F1D1D] text-[#FECACA]", color: "#F87171" },
  4: { label: "High", cls: "bg-[#7C2D12] text-[#FED7AA]", color: "#FB923C" },
  3: { label: "Medium", cls: "bg-[#713F12] text-[#FEF08A]", color: "#FACC15" },
  2: { label: "Low", cls: "bg-[#064E3B] text-[#A7F3D0]", color: "#34D399" },
  1: { label: "Minor", cls: "bg-[#1E293B] text-[#CBD5E1]", color: "#94A3B8" },
};

export const EMPTY_FILTERS: ViewFilters = { q: "", category: "", severity_min: 0, region: "", brand: "", sort: "newest" };

export function filtersFromParams(p: URLSearchParams): ViewFilters {
  const sort = p.get("sort") === "severity" ? "severity" : "newest";
  return {
    q: p.get("q") ?? "",
    category: p.get("category") ?? "",
    severity_min: Number(p.get("severity_min") ?? 0) || 0,
    region: p.get("region") ?? "",
    brand: p.get("brand") ?? "",
    sort,
  };
}

export function filtersToQuery(f: ViewFilters): string {
  const p = new URLSearchParams();
  if (f.q) p.set("q", f.q);
  if (f.category) p.set("category", f.category);
  if (f.severity_min) p.set("severity_min", String(f.severity_min));
  if (f.region) p.set("region", f.region);
  if (f.brand) p.set("brand", f.brand);
  if (f.sort !== "newest") p.set("sort", f.sort);
  return p.toString();
}

export function timeAgo(iso: string | null): string {
  if (!iso) return "—";
  const ms = Date.now() - new Date(iso).getTime();
  const m = Math.round(ms / 60000);
  if (m < 1) return "just now";
  if (m < 60) return `${m} min ago`;
  const h = Math.round(m / 60);
  if (h < 48) return `${h} h ago`;
  return `${Math.round(h / 24)} days ago`;
}

/** How sure a finding is, from the kind of source (F6.3b). */
export const CONFIDENCE_META: Record<Confidence, { label: string; help: string; className: string }> = {
  official: { label: "Official source", help: "From a regulator, court or the company itself", className: "border-emerald-500/40 bg-emerald-500/10 text-emerald-200" },
  reported: { label: "Reported", help: "Reported by a news or trade publication", className: "border-sky-500/40 bg-sky-500/10 text-sky-200" },
  user_complaint: { label: "User complaints", help: "From customers' complaints or posts; not confirmed by the company", className: "border-amber-500/40 bg-amber-500/10 text-amber-200" },
};

export const KEY_DATE_LABELS: Record<KeyDateLabel, string> = {
  takes_effect: "Takes effect",
  comments_close: "Comments close",
  other: "Key date",
};
