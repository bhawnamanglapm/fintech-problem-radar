"""The labelling sheet and the scoring maths for the quality test set (F4.4). Nothing here calls the AI or opens
a page, so it is all free to test.

The sheet (quality/set.csv) has one row per finding: the fields the claim check compares, whether the link opens,
and four columns a person fills in: matches_source (yes/no), wrong_fields, sensitive (fraud, breach, insolvency,
misconduct, or blank) and notes."""
import csv
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

QUALITY_DIR = Path(__file__).parent
SET_SIZE = 50
PASS_ACCURACY = 0.95

FINDING_COLUMNS = ("id", "market", "category", "title", "summary", "impact", "who_affected", "companies",
                   "published_date", "key_date", "source_url")
LINK_COLUMNS = ("link_opens", "link_reason")
LABEL_COLUMNS = ("matches_source", "wrong_fields", "sensitive", "notes")
COLUMNS = FINDING_COLUMNS + LINK_COLUMNS + LABEL_COLUMNS
SENSITIVE_TYPES = ("fraud", "breach", "insolvency", "misconduct")

# US dollars per million tokens (input, output), from the Claude API reference, cached 2026-12-10.
# Haiku 5.5's price is for prompts up to 100K tokens; a claim-check prompt is far smaller (page text <= 20,000
# characters). A model not listed here is still scored, but its cost is shown as unknown.
PRICES = {"claude-haiku-5-5": (0.10, 0.50), "claude-sonnet-5-6": (2.00, 10.00)}
CHARS_PER_TOKEN = 4  # a rough rule for English text, used only for the estimate shown before spending


class SheetError(ValueError):
    """A label in the sheet can't be read; the message names the row."""


def set_file(folder: Path) -> Path:
    return folder / "set.csv"


def pages_dir(folder: Path) -> Path:
    return folder / "pages"


def results_dir(folder: Path) -> Path:
    return folder / "results"


# ---------- the sheet ----------

def read_set(folder: Path) -> list[dict]:
    path = set_file(folder)
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as f:  # utf-8-sig: Excel saves a byte-order mark
        return [{c: (row.get(c) or "").strip() for c in COLUMNS} for row in csv.DictReader(f)]


def write_set(folder: Path, rows: list[dict]) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    with set_file(folder).open("w", encoding="utf-8-sig", newline="") as f:  # Excel reads UTF-8 with the mark
        writer = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def row_for(finding: dict, opens: bool, reason: str) -> dict:
    """A new sheet row for a finding, with the label columns empty."""
    row = {c: "" for c in COLUMNS}
    for c in FINDING_COLUMNS:
        value = finding.get(c)
        row[c] = "; ".join(value) if isinstance(value, list) else ("" if value is None else str(value))
    row["link_opens"], row["link_reason"] = ("yes" if opens else "no"), reason
    return row


def finding_of(row: dict) -> dict:
    """The fields the claim check compares, back from a sheet row."""
    finding = {c: row.get(c) or None for c in ("title", "summary", "impact", "who_affected", "published_date",
                                                "key_date")}
    finding["companies"] = [c.strip() for c in (row.get("companies") or "").split(";") if c.strip()]
    return finding


def _yes_no(value: str, where: str) -> Optional[bool]:
    v = value.strip().lower()
    if not v:
        return None
    if v in ("yes", "y"):
        return True
    if v in ("no", "n"):
        return False
    raise SheetError(f"{where}: matches_source must be yes or no, not {value!r}")


def labels_of(row: dict, line: int) -> tuple[Optional[bool], set[str]]:
    """(matches the source, sensitive types). matches is None when the row is not labelled yet."""
    where = f"set.csv row {line} ({row.get('id') or 'no id'})"
    matches = _yes_no(row.get("matches_source", ""), where)
    sensitive = {s for s in re.split(r"[\s,;/]+", (row.get("sensitive") or "").lower()) if s}
    unknown = sensitive - set(SENSITIVE_TYPES)
    if unknown:
        raise SheetError(f"{where}: sensitive must be one or more of {', '.join(SENSITIVE_TYPES)}, "
                         f"not {', '.join(sorted(unknown))}")
    return matches, sensitive


def labelled_rows(rows: list[dict]) -> list[tuple[dict, bool, set[str]]]:
    """Rows a person has labelled, with their labels. Row numbers count the header as row 1, as Excel does."""
    out = []
    for line, row in enumerate(rows, start=2):
        matches, sensitive = labels_of(row, line)
        if matches is not None:
            out.append((row, matches, sensitive))
    return out


# ---------- picking the set ----------

def pick(findings: list[dict], n: int) -> list[dict]:
    """Up to n findings, taken in turn from each market and category, newest first within each, so the set is
    not all one market or one kind of story."""
    groups: dict[tuple[str, str], list[dict]] = {}
    for f in sorted(findings, key=lambda f: str(f.get("found_at") or ""), reverse=True):
        groups.setdefault((f.get("market") or "Unknown", f.get("category") or ""), []).append(f)
    queues = [groups[k] for k in sorted(groups)]
    picked: list[dict] = []
    while len(picked) < n and any(queues):
        for q in queues:
            if q and len(picked) < n:
                picked.append(q.pop(0))
    return picked


# ---------- scoring ----------

@dataclass
class Checked:
    """One labelled finding after a model checked it."""
    id: str
    matches: bool               # the person's label
    sensitive: set[str]         # the person's sensitive types
    link_opens: bool
    outcome: str                # the claim check: passed or review
    ran: bool                   # False when the call failed (not when the page had no text)
    has_text: bool
    ai_sensitive: list[str] = field(default_factory=list)
    word_sensitive: list[str] = field(default_factory=list)

    @property
    def let_through(self) -> bool:
        """Would publish, as far as the claim and sensitive checks go."""
        return self.outcome == "passed" and not self.ai_sensitive and not self.word_sensitive

    @property
    def missed_sensitive(self) -> bool:
        return bool(self.sensitive) and not self.ai_sensitive and not self.word_sensitive


def score(checked: list[Checked]) -> dict:
    through = [c for c in checked if c.let_through]
    good_through = sum(c.matches for c in through)
    accuracy = good_through / len(through) if through else None
    s = {
        "labelled": len(checked),
        "links_open": sum(c.link_opens for c in checked),
        "match_source": sum(c.matches for c in checked),
        "let_through": len(through),
        "published_accuracy": accuracy,
        "bad_let_through": len(through) - good_through,
        "wrongly_held": sum(c.matches and not c.let_through for c in checked),
        "bad_caught": sum(not c.matches and not c.let_through for c in checked),
        "missed_sensitive": sum(c.missed_sensitive for c in checked),
        "failed_to_run": sum(not c.ran for c in checked),
        "no_page_text": sum(not c.has_text for c in checked),
    }
    s["passes"], s["why_not"] = _passes(s)
    return s


def _passes(s: dict) -> tuple[bool, list[str]]:
    why = []
    if s["labelled"] == 0:
        why.append("no labelled findings")
    if s["links_open"] < s["labelled"]:
        why.append(f"{s['labelled'] - s['links_open']} link(s) do not open")
    if s["published_accuracy"] is None:
        why.append("it let no finding through")
    elif s["published_accuracy"] < PASS_ACCURACY:
        why.append(f"published accuracy {s['published_accuracy']:.0%} is under {PASS_ACCURACY:.0%}")
    if s["missed_sensitive"]:
        why.append(f"missed {s['missed_sensitive']} sensitive finding(s)")
    if s["failed_to_run"]:
        why.append(f"{s['failed_to_run']} check(s) failed to run, so the score is incomplete")
    return not why, why


def cost(model: str, input_tokens: int, output_tokens: int) -> Optional[float]:
    if model not in PRICES:
        return None
    pin, pout = PRICES[model]
    return input_tokens * pin / 1e6 + output_tokens * pout / 1e6


def estimate(model: str, prompt_chars: list[int], max_output_tokens: int) -> dict:
    """Before spending: input tokens from the prompt lengths, and the most the answers could cost if every one
    used the whole output limit (real answers are much shorter)."""
    input_tokens = sum(math.ceil(n / CHARS_PER_TOKEN) for n in prompt_chars)
    most_output = max_output_tokens * len(prompt_chars)
    return {"calls": len(prompt_chars), "input_tokens": input_tokens, "most_output_tokens": most_output,
            "input_cost": cost(model, input_tokens, 0), "most_output_cost": cost(model, 0, most_output)}


def cheapest_passing(results: list[dict]) -> Optional[dict]:
    """The model that passed at the lowest measured cost; a model with an unknown price comes last."""
    passing = [r for r in results if r["scores"]["passes"]]
    if not passing:
        return None
    return min(passing, key=lambda r: (r["cost_usd"] is None, r["cost_usd"] or 0.0))
