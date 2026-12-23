"""Pydantic models. Every model here has a hand-written twin in frontend/src/lib/types.ts."""

import uuid
from datetime import datetime, timezone
from typing import Literal, Optional

from pydantic import BaseModel, EmailStr, Field

Category = Literal["traveler_pain", "gov_policy", "website_app", "industry"]
CATEGORIES: list[str] = ["traveler_pain", "gov_policy", "website_app", "industry"]


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Finding(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    category: Category
    severity: int = Field(ge=1, le=5)
    region: str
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


class FindingTeaser(BaseModel):
    id: str
    title: str
    category: Category
    severity: int
    region: str
    found_at: datetime


class FindingList(BaseModel):
    items: list[Finding]
    total: int


class Facets(BaseModel):
    regions: list[str]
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
    digest_per_day: int = Field(1, ge=1, le=5)
    categories: list[Category] = Field(default_factory=lambda: list(CATEGORIES))
    email_on: bool = True


class Me(BaseModel):
    user_id: str
    email: str
    role: str
    is_pro: bool
    plan: Optional[str] = None
    subscription_status: Optional[str] = None
    prefs: Prefs


class ViewFilters(BaseModel):
    q: str = ""
    category: str = ""
    severity_min: int = Field(0, ge=0, le=5)
    region: str = ""
    brand: str = ""
    sort: Literal["newest", "severity"] = "newest"


class SavedViewIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    filters: ViewFilters


class SavedView(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    name: str
    filters: ViewFilters
    created_at: datetime = Field(default_factory=utcnow)


class CountItem(BaseModel):
    name: str
    count: int


class DailyPoint(BaseModel):
    date: str
    traveler_pain: int = 0
    gov_policy: int = 0
    website_app: int = 0
    industry: int = 0
    total: int = 0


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
    regions: list[CountItem] = []


class SweepRun(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    status: Literal["running", "completed", "failed"] = "running"
    trigger: Literal["manual", "schedule"] = "manual"
    started_at: datetime = Field(default_factory=utcnow)
    finished_at: Optional[datetime] = None
    found: int = 0
    added: int = 0
    error: Optional[str] = None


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


class UnsubscribeIn(BaseModel):
    token: str = Field(min_length=8)


# ---------- sign-in (F1.6) ----------

class LinkIn(BaseModel):
    email: EmailStr


class VerifyIn(BaseModel):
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
