"""Pydantic models. Every model here has a hand-written twin in frontend/src/lib/types.ts."""

import re
import uuid
from datetime import date, datetime, timezone
from typing import Literal, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

Category = Literal["customer_pain", "regulation", "outage", "industry"]
CATEGORIES: list[str] = ["customer_pain", "regulation", "outage", "industry"]
# The rest of a finding's fixed choices; plan/finding-fields.md describes every field.
Market = Literal["India", "US", "UK", "EU", "Singapore", "Global"]
MARKETS: list[str] = ["India", "US", "UK", "EU", "Singapore", "Global"]
# The markets a person chooses from (F7). A Global finding spans several markets, so every market choice
# includes it.
CHOOSABLE_MARKETS: list[str] = ["India", "US", "UK", "EU", "Singapore"]
ChoosableMarket = Literal["India", "US", "UK", "EU", "Singapore"]
Confidence = Literal["official", "reported", "user_complaint"]
KeyDateLabel = Literal["takes_effect", "comments_close", "other"]
Status = Literal["pending", "published", "rejected", "withdrawn"]

_ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def split_choices(value: str, allowed: list[str], name: str) -> list[str]:
    """A comma-separated filter ("outage,regulation") as a list in the allowed order, without repeats.
    Empty means no filter. An unknown value raises ValueError naming it."""
    given = {v.strip() for v in value.split(",") if v.strip()}
    unknown = sorted(given - set(allowed))
    if unknown:
        raise ValueError(f"unknown {name}: {', '.join(unknown)}")
    return [a for a in allowed if a in given]


def is_iso_date(value: str) -> bool:
    """True for a real calendar date written YYYY-MM-DD (so 2026-02-30 is False)."""
    if not _ISO_DATE.match(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Link(BaseModel):
    """A named web page: an existing solution or another publisher covering the same story."""
    name: str
    url: str

    @field_validator("url")
    @classmethod
    def _http(cls, v: str) -> str:
        if not v.startswith(("http://", "https://")):
            raise ValueError("must be an http(s) address")
        return v


class FindingPublic(BaseModel):
    """What readers get. The new fields are optional here: until the sweep asks for them (F3.1) a finding
    can lack them, and the publish checks (F4, F5) decide what must be present before it is shown."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    category: Category
    severity: int = Field(ge=1, le=5)
    companies: list[str] = []
    summary: str
    impact: str = ""
    who_affected: str = ""
    product_idea: str
    product_idea_detail: str = ""
    source_url: str
    source_name: str = ""
    published_date: Optional[str] = None
    found_at: datetime = Field(default_factory=utcnow)
    sweep_id: Optional[str] = None
    is_demo: bool = False
    market: Optional[Market] = None
    confidence: Optional[Confidence] = None
    key_date: Optional[str] = None
    key_date_label: Optional[KeyDateLabel] = None
    buyer: Optional[str] = None
    existing_solutions: list[Link] = []
    extra_sources: list[Link] = []
    correction_note: Optional[str] = None  # public: what an editor corrected after publishing (F5.4)
    corrected_at: Optional[datetime] = None

    @field_validator("published_date", "key_date")
    @classmethod
    def _real_date(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and not is_iso_date(v):
            raise ValueError("must be a real date written YYYY-MM-DD")
        return v

    @model_validator(mode="after")
    def _key_date_has_label(self):
        if (self.key_date is None) != (self.key_date_label is None):
            raise ValueError("key_date and key_date_label go together")
        return self


class SourceCheck(BaseModel):
    """The result of opening a finding's source page (F4.1). Rejected items are never saved, so a stored
    check either passed or asks an editor to review it, with the reason."""
    outcome: Literal["passed", "review"]
    reason: str
    http_status: Optional[int] = None
    page_date: Optional[str] = None
    checked_at: datetime = Field(default_factory=utcnow)


SensitiveType = Literal["fraud", "breach", "insolvency", "misconduct"]
ClaimField = Literal["title", "summary", "impact", "who_affected", "companies", "published_date", "key_date"]


class ClaimProblem(BaseModel):
    """One claim in a finding that its source page does not support (F4.2)."""
    field: ClaimField
    claim: str
    why: str


class SourceReview(BaseModel):
    """What Claude found when it compared a researched finding with its source page (research.py). It is advice for
    the editor: it never publishes anything."""
    verdict: Literal["safe", "fix", "reject"]
    note: str = Field("", max_length=600)
    at: datetime = Field(default_factory=utcnow)


class ClaimCheck(BaseModel):
    """The result of comparing a finding's claims with its page text (F4.2). 'review' means an editor should
    look before it is published: a claim is unsupported, the page could not be compared, or the check failed."""
    outcome: Literal["passed", "review"]
    reason: str
    problems: list[ClaimProblem] = []
    sensitive: list[SensitiveType] = []  # what the same AI call saw about a named company (F4.3a)
    model: Optional[str] = None
    checked_at: datetime = Field(default_factory=utcnow)


class Sensitive(BaseModel):
    """Why a finding about a named company never publishes automatically (F4.3): the claim types found, who found
    them (the claim-check AI, the word list in code, or both) and the words that matched."""
    types: list[SensitiveType]
    found_by: list[Literal["ai", "words"]]
    words: list[str] = []


class Finding(FindingPublic):
    """What is stored: the public fields plus the editor's. Never return this from a public route."""
    status: Status = "pending"
    check_result: Optional[str] = None
    source_check: Optional[SourceCheck] = None
    claim_check: Optional[ClaimCheck] = None
    source_review: Optional[SourceReview] = None
    sensitive: Optional[Sensitive] = None
    check_reasons: list[str] = []  # why check_result is "review": each check that did not pass (F4.3)
    published_at: Optional[datetime] = None
    reviewed_by: Optional[str] = None
    review_reason: Optional[str] = None
    group_id: Optional[str] = None  # the problem group this finding belongs to (F13); None when it stands alone

    @model_validator(mode="after")
    def _status_rules(self):
        if self.status == "published" and self.published_at is None:
            raise ValueError("a published finding needs published_at")
        if self.status in ("rejected", "withdrawn") and not (self.review_reason or "").strip():
            raise ValueError(f"a {self.status} finding needs review_reason")
        return self


class FindingTeaser(BaseModel):
    """A finding on the homepage (F6.1): enough to judge it, with its source to check it."""
    id: str
    title: str
    category: Category
    severity: int
    found_at: datetime
    market: Optional[Market] = None
    source_url: str = ""
    source_name: str = ""
    published_date: Optional[str] = None
    published_at: Optional[datetime] = None
    product_idea: str = ""


class FindingList(BaseModel):
    items: list[FindingPublic]
    total: int
    page: int = 1
    page_size: int = 50
    has_more: bool = False


class PublicConfig(BaseModel):
    """What the pages need to know before anyone signs in (F6.2)."""
    pro_gate: bool
    contact_email: Optional[str] = None  # CONTACT_EMAIL, shown on the contact and privacy pages (F9.4)


class Facets(BaseModel):
    brands: list[str]


class PublicStats(BaseModel):
    last_sweep_at: Optional[datetime] = None
    findings_today: int
    findings_total: int
    sweeps_total: int
    subscribers: int
    sources_scanned: int
    category_counts: dict[str, int]


class Prefs(BaseModel):
    """What a member's one email a day holds (F8). Everyone starts with every category and all five markets
    (F7.2a); an account saved before F7.2 has no markets and gets all five. Email starts off: it turns on only
    when the person ticks the consent box (F9.1a)."""
    categories: list[Category] = Field(default_factory=lambda: list(CATEGORIES))
    markets: list[ChoosableMarket] = Field(default_factory=lambda: list(CHOOSABLE_MARKETS))
    email_on: bool = False

    @field_validator("categories")
    @classmethod
    def _tidy_categories(cls, v: list[str]) -> list[str]:
        return [c for c in CATEGORIES if c in v]

    @field_validator("markets")
    @classmethod
    def _tidy_markets(cls, v: list[str]) -> list[str]:
        return [m for m in CHOOSABLE_MARKETS if m in v]


class PrefsIn(Prefs):
    """Saving preferences (F9.1). Turning email on needs consent_version: the wording version the page showed
    next to the box. consent_source says which screen the box was on."""
    consent_version: Optional[str] = Field(None, max_length=40)
    consent_source: Literal["first screen", "account page"] = "account page"


class EmailConsent(BaseModel):
    """The member's latest choice about the daily email (F9.1c, F9.2b)."""
    given: bool
    at: datetime
    source: str
    version: str


class Me(BaseModel):
    user_id: str
    email: str
    role: str
    is_pro: bool  # has Pro access: true for everyone while the Pro gate is off
    pro_gate: bool = False
    plan: Optional[str] = None
    subscription_status: Optional[str] = None
    pro_ends_at: Optional[datetime] = None  # set once Pro is cancelled: it stays on until this time (F16.1d)
    prefs: Prefs
    email_blocked: Optional[str] = None  # why email stopped: "bounced" or "marked as spam" (F8.3b)
    email_consent: Optional[EmailConsent] = None  # None: never asked, so the first screen asks (F9.1b)
    consent_text: str = ""     # the wording next to the box, recorded with the choice
    consent_version: str = ""


class DeleteAccountIn(BaseModel):
    """Deleting an account (F9.3): the person types their email address to confirm."""
    confirm_email: str = Field(min_length=3, max_length=320)


class ViewFilters(BaseModel):
    """A saved view's filters, as the board's page address holds them. category and market are
    comma-separated lists (F7.1); an old view's region is ignored."""
    q: str = ""
    category: str = ""
    severity_min: int = Field(0, ge=0, le=5)
    market: str = ""
    brand: str = ""
    sort: Literal["newest", "severity"] = "newest"

    @field_validator("category")
    @classmethod
    def _categories(cls, v: str) -> str:
        return ",".join(split_choices(v, CATEGORIES, "category"))

    @field_validator("market")
    @classmethod
    def _markets(cls, v: str) -> str:
        return ",".join(split_choices(v, MARKETS, "market"))


class SavedViewIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    filters: ViewFilters


class SavedView(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    name: str
    filters: ViewFilters
    created_at: datetime = Field(default_factory=utcnow)
    alert: bool = False  # F15.2: new published findings that match go in the daily email


class ViewAlertIn(BaseModel):
    alert: bool


class AlertsOff(BaseModel):
    turned_off: int


class EmailRun(BaseModel):
    """One daily email run (F8.3a): how many people were sent to, skipped, failed, or already had theirs."""
    day: str
    at: datetime
    sent: int = 0
    skipped: int = 0
    failed: int = 0
    already: int = 0
    stopped: Optional[str] = None
    sweep_fresh: bool = True


class EmailProblem(BaseModel):
    """A person who didn't get their email on `day`, and why."""
    email: str
    day: str
    status: str
    reason: str = ""
    attempts: int = 1


class EmailReport(BaseModel):
    runs: list[EmailRun]
    problems: list[EmailProblem]
    blocked: int  # addresses email stopped for after a bounce or spam complaint


class CountItem(BaseModel):
    name: str
    count: int


class DailyPoint(BaseModel):
    date: str
    total: int = 0
    by_category: dict[str, int] = Field(default_factory=dict)  # every key in CATEGORIES, 0 when none


class SweepPoint(BaseModel):
    date: str
    count: int


class Trends(BaseModel):
    is_full: bool
    total: int
    by_category: list[CountItem]
    severity: list[CountItem]
    daily: list[DailyPoint] = []
    sweeps_daily: list[SweepPoint] = []
    top_brands: list[CountItem] = []
    markets: list[CountItem] = []  # "Unknown" when a finding has no market
    repeated: list["RepeatedProblem"] = []           # F13.2: problems seen more than once, most often first
    repeated_by_market: list[CountItem] = []         # how many repeated problems touched each market
    repeated_by_category: list[CountItem] = []       # ... and each category


class MarketCount(BaseModel):
    found: int = 0
    added: int = 0


class AIUsage(BaseModel):
    """What one kind of AI call used during a sweep (F11.2a): "search" is the sweep's web-search call, "claims" the
    claim checks, "grouping" the call that links new findings to earlier problems (F13.1a). cost_usd comes from the price table in lib/costs.py; estimated is true when a price had to be
    guessed (a model not in the table, or prompt-cache tokens, which the app does not use)."""
    purpose: Literal["search", "claims", "grouping"]
    model: str
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cache_tokens: int = 0
    searches: int = 0
    cost_usd: float = 0.0
    estimated: bool = False


class CategoryRun(BaseModel):
    """One category's search within a sweep. skipped = not valid, a duplicate, or labelled another category;
    merged = the same story from another publisher, added to an earlier finding's extra_sources (F3.4);
    rejected = the source page check found a dead link or a story older than 14 days (F4.1); not saved;
    published = added findings that passed every check and went live automatically (F4.3); the rest of
    `added` waits for an editor."""
    status: Literal["ok", "failed"] = "ok"
    attempts: int = 0
    found: int = 0
    added: int = 0
    skipped: int = 0
    merged: int = 0
    rejected: int = 0
    published: int = 0
    error: Optional[str] = None
    by_market: dict[str, MarketCount] = {}  # "Unknown" when the AI gave no market
    usage: list[AIUsage] = []  # F11.2a; empty on sweeps before it
    cost_usd: float = 0.0


class GroupingRun(BaseModel):
    """Linking a sweep's new findings to earlier findings about the same underlying problem (F13.1a).
    skipped: nothing to compare, or no AI key; failed: the AI call or its answer failed, and nothing was linked."""
    status: Literal["done", "skipped", "failed"] = "skipped"
    reason: str = ""
    linked: int = 0          # new findings put in a group
    groups_created: int = 0
    usage: list[AIUsage] = []
    cost_usd: float = 0.0


class SweepRun(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    status: Literal["running", "completed", "failed"] = "running"
    trigger: Literal["manual", "schedule"] = "manual"
    started_at: datetime = Field(default_factory=utcnow)
    finished_at: Optional[datetime] = None
    found: int = 0  # totals across categories
    added: int = 0
    error: Optional[str] = None
    categories: dict[str, CategoryRun] = {}  # one entry per category; empty on sweeps before F3.2
    cost_usd: float = 0.0  # all categories and the grouping call (F11.2, F13.1a); 0 on sweeps before F11.2
    searches: int = 0
    cost_estimated: bool = False
    grouping: Optional[GroupingRun] = None  # None on sweeps before F13


class Spend(BaseModel):
    """This calendar month's sweep cost against the limit (F11.2b). Months are UTC."""
    month: str
    spent_usd: float
    limit_usd: float
    sweeps: int
    estimated: bool  # at least one sweep's cost was partly guessed
    reached: bool


AlertKind = Literal["sweep_failed", "sweep_problem", "email_failed", "no_sweep", "limit_reached"]


class Alert(BaseModel):
    """A problem the editors are told about (F11.1a), by email when it is set up and always on the admin page."""
    key: str  # one alert per key: the same problem is never sent twice
    kind: AlertKind
    subject: str
    lines: list[str]
    at: datetime
    emailed: bool = False
    email_error: Optional[str] = None


class Health(BaseModel):
    """GET /api/health (F11.1b). The reply is 503 only when the database does not answer; a late sweep is
    reported in the body, so a host's health check doesn't restart a working server over it."""
    status: Literal["ok", "degraded", "down"]
    database: Literal["ok", "down"]
    last_sweep_at: Optional[datetime] = None
    last_sweep_status: Optional[str] = None
    sweep_overdue: bool = False


class AdminUser(BaseModel):
    user_id: str
    email: str = ""
    role: str
    is_pro: bool = False
    created_at: Optional[datetime] = None


class AdminUsers(BaseModel):
    roles: list[str]
    users: list[AdminUser]


class RoleIn(BaseModel):
    role: str


# ---------- editor review (F5.2) ----------

ReviewActionName = Literal["approve", "reject", "withdraw", "edit", "link", "unlink", "rename"]


class ReviewIn(BaseModel):
    """Approve, reject or withdraw. A reason is required to reject or withdraw (it is kept, never shown publicly)."""
    reason: str = Field("", max_length=1000)


class BulkReviewIn(ReviewIn):
    """Approve or reject several pending findings at once."""
    ids: list[str] = Field(min_length=1, max_length=50)
    action: Literal["approve", "reject"]


class FindingEdit(BaseModel):
    """An editor's change to a finding's text or fields. Only the fields given change; `reason` is required and
    recorded with the change."""
    reason: str = Field(min_length=3, max_length=1000)
    title: Optional[str] = Field(None, min_length=3, max_length=300)
    category: Optional[Category] = None
    severity: Optional[int] = Field(None, ge=1, le=5)
    summary: Optional[str] = Field(None, min_length=3, max_length=3000)
    impact: Optional[str] = Field(None, max_length=3000)
    who_affected: Optional[str] = Field(None, max_length=1000)
    companies: Optional[list[str]] = None
    product_idea: Optional[str] = Field(None, min_length=3, max_length=1000)
    product_idea_detail: Optional[str] = Field(None, max_length=3000)
    market: Optional[Market] = None
    confidence: Optional[Confidence] = None
    buyer: Optional[str] = Field(None, max_length=300)
    published_date: Optional[str] = None
    key_date: Optional[str] = None
    key_date_label: Optional[KeyDateLabel] = None
    existing_solutions: Optional[list[Link]] = None
    clear_key_date: bool = False  # remove the key date and its label
    # Required when the finding has been public: shown to readers on the finding and the corrections page (F5.4a)
    correction: Optional[str] = Field(None, max_length=1000)


class ReviewEntry(BaseModel):
    """One recorded change to a finding (F5.2c): who, what, when and why."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    finding_id: str
    action: ReviewActionName
    by: str
    at: datetime = Field(default_factory=utcnow)
    reason: str = ""
    from_status: Status
    to_status: Status
    changes: dict[str, list] = {}  # field -> [before, after], for edits


class ReviewItem(Finding):
    """A finding as the editor sees it, with every editor field."""


class ReviewQueue(BaseModel):
    items: list[ReviewItem]
    counts: dict[str, int]  # findings per status, live only


class ErrorReportIn(BaseModel):
    """A reader's "Report an error" (F5.4c). The email is optional, only for a reply, and never shown publicly."""
    message: str = Field(min_length=10, max_length=2000)
    email: Optional[EmailStr] = None


class ErrorReport(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    finding_id: str
    is_demo: bool = False
    message: str
    email: Optional[str] = None
    user_id: Optional[str] = None
    at: datetime = Field(default_factory=utcnow)
    status: Literal["open", "resolved"] = "open"
    resolved_by: Optional[str] = None
    resolved_note: Optional[str] = None
    resolved_at: Optional[datetime] = None


class ReportItem(ErrorReport):
    finding_title: str = ""


class ResolveIn(BaseModel):
    note: str = Field("", max_length=1000)


class CorrectionItem(BaseModel):
    """One corrected finding on the public corrections page (F5.4b)."""
    id: str
    title: str
    correction_note: str
    corrected_at: datetime


class ReviewDetail(BaseModel):
    finding: ReviewItem
    history: list[ReviewEntry]
    reports: list[ErrorReport] = []


class SubscribeIn(BaseModel):
    plan: Literal["monthly", "yearly"]


class SubscribeOut(BaseModel):
    subscription_id: str
    key_id: str
    plan: str


class VerifyIn(BaseModel):
    subscription_id: str
    razorpay_payment_id: str
    razorpay_signature: str


class StatusOut(BaseModel):
    ok: bool
    status: str
    ends_at: Optional[datetime] = None  # cancel: when Pro stops


class PlanOut(BaseModel):
    plan: Literal["monthly", "yearly"]
    amount: int  # paise
    currency: str
    period: str


class PlansOut(BaseModel):
    plans: list[PlanOut]


class UnsubscribeIn(BaseModel):
    token: str = Field(min_length=8)


# ---------- sign-in (F1.6) ----------

class LinkIn(BaseModel):
    email: EmailStr


class LinkVerifyIn(BaseModel):
    token: str = Field(min_length=20, max_length=200)


class PasswordSignInIn(BaseModel):
    email: EmailStr
    password: str = Field(max_length=200)


class PasswordSetIn(BaseModel):
    password: str = Field(max_length=200)


class AuthSession(BaseModel):
    signed_in: bool
    email: Optional[str] = None
    google_enabled: bool = False


# ---------- problem history (F13) ----------

PROBLEM_MAX = 80  # characters in a problem group's name


class ProblemGroup(BaseModel):
    """Findings that describe the same underlying problem (F13.1). Members point to it with Finding.group_id.
    created_by is "ai" when the sweep made it (F13.1a), or the editor who did (F13.1b)."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    problem: str = Field(min_length=1, max_length=PROBLEM_MAX)
    is_demo: bool = False
    created_by: str = "ai"
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class RelatedFinding(BaseModel):
    """Another finding about the same problem, as a reader sees it in "Seen before" (F13.1c)."""
    id: str
    title: str
    category: Category
    market: Optional[Market] = None
    found_at: datetime
    published_date: Optional[str] = None


class SeenBefore(BaseModel):
    """The published findings that share a finding's problem (F13.1c). problem is None when it has none."""
    problem: Optional[str] = None
    total: int = 0                                  # published findings in the group, this one included
    markets: list[Market] = []                      # every market they affected, in MARKETS order
    earlier: list[RelatedFinding] = []              # found before this one, newest first
    later: list[RelatedFinding] = []                # found after it, oldest first


class GroupMember(RelatedFinding):
    """A finding in the editor's group panel (F13.1b): any status."""
    status: Status


class FindingGroup(BaseModel):
    """The editor's view of a finding's group: its members (this finding included) and findings that look
    similar but are not in it, to link."""
    group: Optional[ProblemGroup] = None
    members: list[GroupMember] = []
    suggestions: list[GroupMember] = []


class GroupLinkIn(BaseModel):
    """Put two findings in one group (F13.1b). problem names the group when a new one is made; when both are in
    groups already, the other finding's group joins this one's."""
    other_id: str = Field(min_length=1, max_length=100)
    reason: str = Field(min_length=3, max_length=1000)
    problem: Optional[str] = Field(None, max_length=PROBLEM_MAX)


class GroupReasonIn(BaseModel):
    reason: str = Field(min_length=3, max_length=1000)


class RenameGroupIn(BaseModel):
    problem: str = Field(min_length=3, max_length=PROBLEM_MAX)
    reason: str = Field(min_length=3, max_length=1000)


class RepeatedProblem(BaseModel):
    """A problem seen in more than one published finding (F13.2)."""
    group_id: str
    problem: str
    count: int
    markets: list[str]      # in MARKETS order, "Unknown" last
    categories: list[Category]
    first_seen: datetime
    last_seen: datetime
    latest_id: str
    latest_title: str


Trends.model_rebuild()


class PrdDraft(BaseModel):
    """A PRD draft made from one published finding (F14): Markdown built from its saved fields only."""
    finding_id: str
    title: str
    filename: str
    markdown: str


class SavedItem(BaseModel):
    """A finding someone saved (F15.1), as their saved list shows it."""
    finding: FindingPublic
    saved_at: datetime


class SavedList(BaseModel):
    items: list[SavedItem] = []
    unavailable: int = 0  # saved findings no longer published, or on the live board while it is Pro-only


class SavedState(BaseModel):
    finding_id: str
    saved: bool
