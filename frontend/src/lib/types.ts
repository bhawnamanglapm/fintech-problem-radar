// Hand-written mirrors of backend/models/schemas.py — keep in sync.
export type Category = "customer_pain" | "regulation" | "outage" | "industry";
export type Market = "India" | "US" | "UK" | "EU" | "Singapore" | "Global";
export type Confidence = "official" | "reported" | "user_complaint";
export type KeyDateLabel = "takes_effect" | "comments_close" | "other";

/** A named web page: an existing solution or another publisher covering the same story. */
export interface Link {
  name: string;
  url: string;
}

/** Mirrors FindingPublic: what public routes return. The editor's fields (status, reviewed_by, ...) never reach the browser. */
export interface Finding {
  id: string;
  title: string;
  category: Category;
  severity: number;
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
  // Filled by the sweep from F3.1 on; null or empty until then. Shown on the finding page in F6.3.
  market: Market | null;
  confidence: Confidence | null;
  /** YYYY-MM-DD; always comes with key_date_label. */
  key_date: string | null;
  key_date_label: KeyDateLabel | null;
  buyer: string | null;
  existing_solutions: Link[];
  extra_sources: Link[];
  correction_note: string | null;
  corrected_at: string | null;
}

export interface FindingTeaser {
  market: Market | null;
  source_url: string;
  source_name: string;
  published_date: string | null;
  published_at: string | null;
  product_idea: string;
  id: string;
  title: string;
  category: Category;
  severity: number;
  found_at: string;
}

export interface FindingList {
  items: Finding[];
  total: number;
  page: number;
  page_size: number;
  has_more: boolean;
}

export interface PublicConfig {
  pro_gate: boolean;
  /** CONTACT_EMAIL on the server, for the contact and privacy pages (F9.4). */
  contact_email: string | null;
}

export interface Facets {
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
  categories: Category[];
  /** The five markets a member can choose (F7.2); Global findings come with any of them. */
  markets: Exclude<Market, "Global">[];
  email_on: boolean;
}

export interface Me {
  user_id: string;
  email: string;
  role: string;
  is_pro: boolean;
  pro_gate: boolean;
  plan: string | null;
  subscription_status: string | null;
  /** Set once Pro is cancelled: it stays on until then (F16.1d). */
  pro_ends_at?: string | null;
  prefs: Prefs;
  /** Why the daily email stopped: "bounced" or "marked as spam" (F8.3b). */
  email_blocked: string | null;
  /** The latest choice about the daily email; null until the person answers (F9.1). */
  email_consent: EmailConsent | null;
  /** The wording next to the consent box, and its version, recorded with the choice. */
  consent_text: string;
  consent_version: string;
}

export interface EmailConsent {
  given: boolean;
  at: string;
  source: string;
  version: string;
}

export interface EmailRun {
  day: string;
  at: string;
  sent: number;
  skipped: number;
  failed: number;
  already: number;
  stopped: string | null;
  sweep_fresh: boolean;
}

export interface EmailProblem {
  email: string;
  day: string;
  status: string;
  reason: string;
  attempts: number;
}

/** The admin metrics (F10.3): one value per week, oldest first; the last week is still running. */
export interface MetricRow {
  key: string;
  label: string;
  unit: "count" | "percent";
  definition: string;
  values: (number | null)[];
}

export interface Metrics {
  weeks: string[];
  rows: MetricRow[];
  accounts: number;
  subscribers: number;
}

export interface EmailReport {
  runs: EmailRun[];
  problems: EmailProblem[];
  blocked: number;
}

export interface ViewFilters {
  q: string;
  category: string;
  severity_min: number;
  /** Comma-separated, like category (F7.1). */
  market: string;
  brand: string;
  sort: "newest" | "severity";
}

export interface SavedView {
  id: string;
  user_id: string;
  name: string;
  filters: ViewFilters;
  created_at: string;
  alert: boolean; // F15.2: matches go in the daily email
}

export interface CountItem {
  name: string;
  count: number;
}

export interface DailyPoint {
  date: string;
  total: number;
  /** Every category, 0 when none that day. */
  by_category: Record<string, number>;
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
  /** "Unknown" when a finding has no market. */
  markets: CountItem[];
  /** F13.2: problems seen more than once, most often first; and how many touched each market and category. */
  repeated: RepeatedProblem[];
  repeated_by_market: CountItem[];
  repeated_by_category: CountItem[];
}

export interface MarketCount {
  found: number;
  added: number;
}

/** One category's search within a sweep; skipped = not valid, a duplicate, or another category;
 *  merged = the same story from another publisher, added to an earlier finding's extra sources;
 *  rejected = the source page check found a dead link or a story older than 14 days; not saved;
 *  published = added findings that passed every check and went live automatically; the rest wait for an editor. */
export interface CategoryRun {
  status: "ok" | "failed";
  attempts: number;
  found: number;
  added: number;
  skipped: number;
  merged: number;
  rejected: number;
  published: number;
  error: string | null;
  /** Keyed by market; "Unknown" when the AI gave none. */
  by_market: Record<string, MarketCount>;
  /** The AI calls this category made, with their cost (F11.2a); empty on older sweeps. */
  usage: AIUsage[];
  cost_usd: number;
}

/** What one kind of AI call used: "search" is the web-search call, "claims" the claim checks, "grouping" the call
 *  linking new findings to earlier problems (F13.1a). estimated is true
 *  when a price had to be guessed (a model not in the price table, or prompt-cache tokens). */
export interface AIUsage {
  purpose: "search" | "claims" | "grouping";
  model: string;
  calls: number;
  input_tokens: number;
  output_tokens: number;
  cache_tokens: number;
  searches: number;
  cost_usd: number;
  estimated: boolean;
}

/** This UTC month's sweep cost against the monthly limit (F11.2b). */
export interface Spend {
  month: string;
  spent_usd: number;
  limit_usd: number;
  sweeps: number;
  estimated: boolean;
  reached: boolean;
}

/** A problem the editors were told about (F11.1a). */
export interface Alert {
  key: string;
  kind: "sweep_failed" | "sweep_problem" | "email_failed" | "no_sweep" | "limit_reached";
  subject: string;
  lines: string[];
  at: string;
  emailed: boolean;
  email_error: string | null;
}

export interface SweepRun {
  id: string;
  status: "running" | "completed" | "failed";
  trigger: "manual" | "schedule";
  started_at: string;
  finished_at: string | null;
  /** Totals across categories. */
  found: number;
  added: number;
  /** Names the failed categories, if any. */
  error: string | null;
  /** One entry per category; empty on sweeps before F3.2. */
  categories: Partial<Record<Category, CategoryRun>>;
  /** All categories' and the grouping call's AI cost in US dollars (F11.2, F13.1a); 0 on sweeps before F11.2. */
  cost_usd: number;
  searches: number;
  cost_estimated: boolean;
  /** Linking new findings to earlier problems (F13.1a); null on sweeps before F13. */
  grouping: GroupingRun | null;
}

export interface GroupingRun {
  status: "done" | "skipped" | "failed";
  reason: string;
  linked: number;
  groups_created: number;
  usage: AIUsage[];
  cost_usd: number;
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
  ends_at?: string | null;
}

export type PlanKey = "monthly" | "yearly";

export interface Plan {
  plan: PlanKey;
  amount: number; // paise
  currency: string;
  period: string;
}

// ---------- editor review (F5.2, F5.3): admin only ----------

export type Status = "pending" | "published" | "rejected" | "withdrawn";
export type SensitiveType = "fraud" | "breach" | "insolvency" | "misconduct";

export interface SourceCheck {
  outcome: "passed" | "review";
  reason: string;
  http_status: number | null;
  page_date: string | null;
  checked_at: string;
}

export interface ClaimProblem {
  field: string;
  claim: string;
  why: string;
}

/** What Claude found comparing a researched finding with its source page. Advice for the editor. */
export interface SourceReview {
  verdict: "safe" | "fix" | "reject";
  note: string;
  at: string;
}

export interface BulkResult {
  results: { id: string; ok: boolean; title: string | null; detail: string }[];
}

export interface ClaimCheck {
  outcome: "passed" | "review";
  reason: string;
  problems: ClaimProblem[];
  sensitive: SensitiveType[];
  model: string | null;
  checked_at: string;
}

export interface Sensitive {
  types: SensitiveType[];
  found_by: ("ai" | "words")[];
  words: string[];
}

/** A finding as the editor sees it: the public fields plus every editor field. */
export interface ReviewItem extends Finding {
  status: Status;
  check_result: string | null;
  source_check: SourceCheck | null;
  claim_check: ClaimCheck | null;
  source_review?: SourceReview | null;
  sensitive: Sensitive | null;
  check_reasons: string[];
  published_at: string | null;
  reviewed_by: string | null;
  review_reason: string | null;
  /** The problem group it belongs to (F13), or null. */
  group_id: string | null;
}

export interface ReviewEntry {
  id: string;
  finding_id: string;
  action: "approve" | "reject" | "withdraw" | "edit" | "link" | "unlink" | "rename";
  by: string;
  at: string;
  reason: string;
  from_status: Status;
  to_status: Status;
  /** field -> [before, after], for edits */
  changes: Record<string, [unknown, unknown]>;
}

export interface ReviewQueue {
  items: ReviewItem[];
  counts: Record<Status, number>;
}

export interface ErrorReport {
  id: string;
  finding_id: string;
  is_demo: boolean;
  message: string;
  email: string | null;
  at: string;
  status: "open" | "resolved";
  resolved_by: string | null;
  resolved_note: string | null;
  resolved_at: string | null;
}

export interface CorrectionItem {
  id: string;
  title: string;
  correction_note: string;
  corrected_at: string;
}

export interface ReviewDetail {
  finding: ReviewItem;
  history: ReviewEntry[];
  reports: ErrorReport[];
}

/** The fields an editor can change; reason is required. */
export interface FindingEdit {
  reason: string;
  title?: string;
  category?: Category;
  severity?: number;
  summary?: string;
  impact?: string;
  who_affected?: string;
  companies?: string[];
  product_idea?: string;
  product_idea_detail?: string;
  market?: Market;
  confidence?: Confidence;
  buyer?: string;
  /** YYYY-MM-DD; the finding must end up with both key_date and key_date_label, or neither. */
  key_date?: string;
  key_date_label?: KeyDateLabel;
  /** Remove the key date and its label. */
  clear_key_date?: boolean;
  correction?: string;
}

// ---------- problem history (F13) ----------

/** Findings about the same underlying problem. created_by is "ai" (the sweep), "seed", or the editor's email. */
export interface ProblemGroup {
  id: string;
  problem: string;
  is_demo: boolean;
  created_by: string;
  created_at: string;
  updated_at: string;
}

/** Another finding about the same problem (F13.1c). */
export interface RelatedFinding {
  id: string;
  title: string;
  category: Category;
  market: Market | null;
  found_at: string;
  published_date: string | null;
}

/** The other published findings that share a finding's problem. problem is null when it has none. */
export interface SeenBefore {
  problem: string | null;
  /** Published findings in the group, this one included. */
  total: number;
  markets: Market[];
  /** Found before this one, newest first. */
  earlier: RelatedFinding[];
  /** Found after it, oldest first. */
  later: RelatedFinding[];
}

export interface GroupMember extends RelatedFinding {
  status: Status;
}

/** The editor's view of a finding's group (F13.1b). */
export interface FindingGroup {
  group: ProblemGroup | null;
  members: GroupMember[];
  suggestions: GroupMember[];
}

/** A problem seen in more than one published finding (F13.2). */
export interface RepeatedProblem {
  group_id: string;
  problem: string;
  count: number;
  /** In market order, "Unknown" last. */
  markets: string[];
  categories: Category[];
  first_seen: string;
  last_seen: string;
  latest_id: string;
  latest_title: string;
}

/** F14.1: a PRD draft made from one published finding's saved fields. */
export interface PrdDraft {
  finding_id: string;
  title: string;
  filename: string;
  markdown: string;
}

/** F15.1: a finding someone saved, and their list. */
export interface SavedItem {
  finding: Finding;
  saved_at: string;
}

export interface SavedList {
  items: SavedItem[];
  unavailable: number; // saved findings no longer published, or on the live board while it is Pro-only
}

export interface SavedState {
  finding_id: string;
  saved: boolean;
}
