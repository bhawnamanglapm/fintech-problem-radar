// Hand-written mirrors of backend/models/schemas.py — keep in sync.
export type Category = "traveler_pain" | "gov_policy" | "website_app" | "industry";

export interface Finding {
  id: string;
  title: string;
  category: Category;
  severity: number;
  region: string;
  companies: string[];
  summary: string;
  impact: string;
  who_affected: string;
  product_idea: string;
  product_idea_detail: string;
  source_url: string;
  source_name: string;
  published_date: string | null;
  found_at: string;
  sweep_id: string | null;
  is_demo: boolean;
}

export interface FindingTeaser {
  id: string;
  title: string;
  category: Category;
  severity: number;
  region: string;
  found_at: string;
}

export interface FindingList {
  items: Finding[];
  total: number;
}

export interface Facets {
  regions: string[];
  brands: string[];
}

export interface PublicStats {
  last_sweep_at: string | null;
  findings_today: number;
  findings_total: number;
  sweeps_total: number;
  subscribers: number;
  sources_scanned: number;
  category_counts: Record<string, number>;
}

export interface Prefs {
  digest_per_day: number;
  categories: Category[];
  email_on: boolean;
}

export interface Me {
  user_id: string;
  email: string;
  role: string;
  is_pro: boolean;
  plan: string | null;
  subscription_status: string | null;
  prefs: Prefs;
}

export interface ViewFilters {
  q: string;
  category: string;
  severity_min: number;
  region: string;
  brand: string;
  sort: "newest" | "severity";
}

export interface SavedView {
  id: string;
  user_id: string;
  name: string;
  filters: ViewFilters;
  created_at: string;
}

export interface CountItem {
  name: string;
  count: number;
}

export interface DailyPoint {
  date: string;
  traveler_pain: number;
  gov_policy: number;
  website_app: number;
  industry: number;
  total: number;
}

export interface SweepPoint {
  date: string;
  count: number;
}

export interface Trends {
  is_full: boolean;
  total: number;
  by_category: CountItem[];
  severity: CountItem[];
  daily: DailyPoint[];
  sweeps_daily: SweepPoint[];
  top_brands: CountItem[];
  regions: CountItem[];
}

export interface SweepRun {
  id: string;
  status: "running" | "completed" | "failed";
  trigger: "manual" | "schedule";
  started_at: string;
  finished_at: string | null;
  found: number;
  added: number;
  error: string | null;
}

export interface AdminUser {
  user_id: string;
  email: string;
  role: string;
  is_pro: boolean;
  created_at: string | null;
}

export interface AdminUsers {
  roles: string[];
  users: AdminUser[];
}

export interface SubscribeOut {
  subscription_id: string;
  key_id: string;
  plan: string;
}

export interface StatusOut {
  ok: boolean;
  status: string;
}
