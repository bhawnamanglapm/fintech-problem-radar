"""F4.4: the quality test set's export, labelling sheet and scorer. Free: no AI call, no real web page."""
import json
import os
import uuid
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
from dotenv import dotenv_values
from pymongo import MongoClient

import lib.checks as checks
from lib.checks import ClaimReport, ClaimResult, check_claims, prompt_version
from quality import export_set, score as scorer
from quality.scoring import (COLUMNS, Checked, SheetError, cheapest_passing, cost, estimate, finding_of,
                             labelled_rows, pick, read_set, row_for, score, write_set)
from tests.test_checks import html, network, ok

ENV = {**dotenv_values(Path(__file__).parent.parent / ".env"), **os.environ}
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
SESSION_LOOP = pytest.mark.asyncio(loop_scope="session")


def _f(n: int, market="India", category="outage", **over) -> dict:
    return {"id": f"q{n}", "market": market, "category": category, "title": f"Sample Quill story {n}",
            "summary": "s", "impact": "i", "who_affected": "w", "companies": ["Sample Quill", "Other Co"],
            "published_date": "2026-12-20", "key_date": None, "source_url": f"https://quill.example/{n}",
            "found_at": f"2026-12-{10 + n % 10:02d}", **over}


# ---------- picking the set ----------

def test_pick_takes_turns_across_markets_and_categories():
    findings = [_f(i, "India") for i in range(6)] + [_f(10, "UK"), _f(11, "US", "regulation")]
    picked = pick(findings, 4)
    assert {(f["market"], f["category"]) for f in picked} == {("India", "outage"), ("UK", "outage"), ("US", "regulation")}
    assert len(picked) == 4


def test_pick_stops_at_the_size_and_takes_the_newest_first():
    findings = [_f(i) for i in range(8)]
    assert [f["id"] for f in pick(findings, 3)] == ["q7", "q6", "q5"]
    assert len(pick(findings, 50)) == 8


# ---------- the sheet ----------

async def _opener(url, robots):
    n = url.rsplit("/", 1)[-1]
    if n == "0":
        return False, "dead link: the page is gone (404)", ""
    if n == "1":
        return True, "page opened", ""  # a PDF: opens, but no text
    return True, "page opened", f"page text {n}"


async def test_export_writes_the_sheet_and_keeps_page_text_apart(tmp_path):
    summary = await export_set.export([_f(i) for i in range(4)], tmp_path, size=50, opener=_opener)
    assert summary == {"added": 4, "rows": 4, "links_dead": 1}
    rows = {r["id"]: r for r in read_set(tmp_path)}
    assert list(read_set(tmp_path)[0]) == list(COLUMNS)
    assert rows["q0"]["link_opens"] == "no" and "404" in rows["q0"]["link_reason"]
    assert rows["q2"]["companies"] == "Sample Quill; Other Co" and rows["q2"]["key_date"] == ""
    assert all(rows[i]["matches_source"] == "" for i in rows)
    assert sorted(p.name for p in (tmp_path / "pages").iterdir()) == ["q2.txt", "q3.txt"]
    assert "page text" not in (tmp_path / "set.csv").read_text(encoding="utf-8-sig")


async def test_rerunning_keeps_labels_and_only_fills_up_the_set(tmp_path):
    await export_set.export([_f(i) for i in range(2, 5)], tmp_path, size=4, opener=_opener)
    rows = read_set(tmp_path)
    rows[0].update(matches_source="yes", notes="checked by hand")
    write_set(tmp_path, rows)
    summary = await export_set.export([_f(i) for i in range(2, 9)], tmp_path, size=4, opener=_opener)
    after = read_set(tmp_path)
    assert summary["added"] == 1 and len(after) == 4
    assert (after[0]["matches_source"], after[0]["notes"]) == ("yes", "checked by hand")


def test_a_row_turns_back_into_the_finding():
    row = row_for(_f(3), True, "page opened")
    assert finding_of(row) == {"title": "Sample Quill story 3", "summary": "s", "impact": "i", "who_affected": "w",
                               "published_date": "2026-12-20", "key_date": None,
                               "companies": ["Sample Quill", "Other Co"]}


def test_labels_are_read_and_bad_ones_name_the_row():
    rows = [row_for(_f(i), True, "ok") for i in range(4)]
    rows[0].update(matches_source="Yes", sensitive="fraud, Breach")
    rows[1].update(matches_source="n")
    rows[2].update(matches_source="")  # not labelled yet
    rows[3].update(matches_source="no", sensitive="")
    got = [(r["id"], m, s) for r, m, s in labelled_rows(rows)]
    assert got == [("q0", True, {"fraud", "breach"}), ("q1", False, set()), ("q3", False, set())]
    with pytest.raises(SheetError, match="row 2 .*yes or no"):
        labelled_rows([{**rows[0], "matches_source": "maybe"}])
    with pytest.raises(SheetError, match="row 2 .*scandal"):
        labelled_rows([{**rows[0], "sensitive": "scandal"}])


# ---------- opening the link ----------

PAGE = html("2026-12-01", "<article>" + "Sample Quill said payments failed. " * 30 + "</article>")


async def test_open_link_keeps_the_page_text_whatever_its_age():
    fetch, _ = network({"quill.example/robots.txt": httpx.Response(404), "quill.example/a": ok(PAGE)})
    opens, reason, text = await export_set.open_link("https://quill.example/a", {}, fetch=fetch)
    assert (opens, reason) == (True, "page opened") and "Sample Quill said payments failed." in text


async def test_open_link_records_dead_links_and_pdfs():
    fetch, _ = network({"quill.example/robots.txt": httpx.Response(404),
                        "quill.example/pdf": ok("%PDF-1.7", "application/pdf")})
    assert (await export_set.open_link("https://quill.example/pdf", {}, fetch=fetch))[::2] == (True, "")
    opens, reason, text = await export_set.open_link("https://quill.example/gone", {}, fetch=fetch)
    assert (opens, text) == (False, "") and "404" in reason


async def test_open_link_never_opens_a_site_that_forbids_bots():
    fetch, seen = network({})
    opens, _, _ = await export_set.open_link("https://www.fca.org.uk/news/x", {}, fetch=fetch)
    assert opens is False and seen == []


@SESSION_LOOP
async def test_the_export_leaves_out_demo_findings():
    tag = f"qualitytest{uuid.uuid4().hex[:8]}"
    DB.findings.insert_many([{"id": f"{tag}-real", "sweep_id": tag, "is_demo": False},
                             {"id": f"{tag}-demo", "sweep_id": tag, "is_demo": True}])
    try:
        assert [f["id"] for f in await export_set.load_findings(tag)] == [f"{tag}-real"]
    finally:
        DB.findings.delete_many({"sweep_id": tag})


# ---------- scoring ----------

def _c(i, matches, outcome="passed", ai=(), words=(), human=(), opens=True, ran=True) -> Checked:
    return Checked(id=f"c{i}", matches=matches, sensitive=set(human), link_opens=opens, outcome=outcome, ran=ran,
                   has_text=True, ai_sensitive=list(ai), word_sensitive=list(words))


def test_the_scores():
    s = score([_c(0, True), _c(1, True), _c(2, False), _c(3, False, "review"), _c(4, True, "review"),
               _c(5, True, ai=["fraud"], human=["fraud"]), _c(6, False, human=["breach"])])
    assert {k: s[k] for k in ("labelled", "let_through", "bad_let_through", "wrongly_held", "bad_caught",
                              "missed_sensitive", "match_source")} == {
        "labelled": 7, "let_through": 4, "bad_let_through": 2, "wrongly_held": 2, "bad_caught": 1,
        "missed_sensitive": 1, "match_source": 4}
    assert s["published_accuracy"] == 0.5 and s["passes"] is False


def test_a_model_passes_only_when_everything_holds():
    good = [_c(i, True) for i in range(19)] + [_c(19, False, "review")]
    assert score(good)["passes"] is True
    assert score(good + [_c(20, False)])["published_accuracy"] == 19 / 20  # 95% still passes
    assert score(good + [_c(20, False), _c(21, False)])["why_not"] == ["published accuracy 90% is under 95%"]
    assert "1 link(s) do not open" in score(good + [_c(20, True, opens=False)])["why_not"]
    assert "missed 1 sensitive finding(s)" in score(good + [_c(20, True, human=["fraud"])])["why_not"]
    assert score(good + [_c(20, True, human=["fraud"], words=["fraud"], outcome="review")])["passes"] is True
    assert "1 check(s) failed to run" in score(good + [_c(20, True, "review", ran=False)])["why_not"][0]
    assert score([_c(0, True, "review")])["why_not"] == ["it let no finding through"]


def test_cost_and_estimate():
    assert cost("claude-haiku-5-5", 1_000_000, 1_000_000) == pytest.approx(0.60)
    assert cost("claude-sonnet-5-6", 1_000_000, 0) == pytest.approx(2.00)
    assert cost("some-other-model", 10, 10) is None
    e = estimate("claude-haiku-5-5", [4000, 4001], 8000)
    assert (e["calls"], e["input_tokens"], e["most_output_tokens"]) == (2, 2001, 16000)
    assert e["most_output_cost"] == pytest.approx(0.008)


def test_the_cheapest_passing_model_is_named():
    def r(model, passes, cost_usd):
        return {"model": model, "scores": {"passes": passes}, "cost_usd": cost_usd}
    assert cheapest_passing([r("a", True, 2.0), r("b", True, 0.1), r("c", False, 0.01)])["model"] == "b"
    assert cheapest_passing([r("a", True, None), r("b", True, 3.0)])["model"] == "b"
    assert cheapest_passing([r("a", False, 0.1)]) is None


# ---------- the scorer, end to end with a pretend checker ----------

def _labelled_set(folder: Path, n: int = 4):
    rows = [row_for(_f(i), True, "page opened") for i in range(n)]
    for i, row in enumerate(rows):
        row["matches_source"] = "no" if i == 0 else "yes"
    write_set(folder, rows)
    (folder / "pages").mkdir()
    for row in rows:
        (folder / "pages" / f"{row['id']}.txt").write_text(f"secret page text {row['id']}", encoding="utf-8")


def _pretend(calls):
    async def checker(finding, text, url, *, model, usage):
        calls.append((model, url, text))
        usage.append(SimpleNamespace(input_tokens=1000, output_tokens=100))
        if finding["title"].endswith(" 0"):
            return ClaimResult("review", "unsupported: summary: 'x' (y)", [], model)
        return ClaimResult("passed", "every checked claim is on the page", [], model)
    return checker


async def test_nothing_is_spent_without_yes(tmp_path):
    _labelled_set(tmp_path)
    calls, said = [], []
    out = await scorer.run(["claude-haiku-5-5"], tmp_path, yes=False, checker=_pretend(calls), say=said.append)
    assert out == {"spent": False, "results": []} and calls == []
    assert any("4 call(s)" in s for s in said) and said[-1] == "Nothing spent. Add --yes to run these calls."
    assert not (tmp_path / "results").exists()


async def test_no_labels_means_nothing_to_score(tmp_path):
    write_set(tmp_path, [row_for(_f(1), True, "ok")])
    said = []
    assert (await scorer.run(["m"], tmp_path, yes=True, checker=_pretend([]), say=said.append))["spent"] is False
    assert said[0].startswith("No labelled findings")


async def test_a_scored_run_saves_results_without_page_text(tmp_path):
    _labelled_set(tmp_path)
    calls, said = [], []
    out = await scorer.run(["claude-haiku-5-5", "claude-sonnet-5-6"], tmp_path, yes=True, checker=_pretend(calls),
                           today=date(2026, 12, 24), say=said.append)
    assert len(calls) == 8 and ("claude-haiku-5-5", "https://quill.example/1", "secret page text q1") in calls
    assert out["cheapest"] == "claude-haiku-5-5"
    saved = json.loads((tmp_path / "results" / "2026-12-24-claude-haiku-5-5.json").read_text(encoding="utf-8"))
    assert saved["prompt_version"] == prompt_version() and saved["scores"]["published_accuracy"] == 1.0
    assert saved["scores"]["bad_caught"] == 1 and saved["input_tokens"] == 4000
    assert saved["cost_usd"] == pytest.approx(4000 * 0.10 / 1e6 + 400 * 0.50 / 1e6)
    for f in (tmp_path / "results").iterdir():
        assert "secret page text" not in f.read_text(encoding="utf-8")
    assert any("PASSES" in s for s in said) and said[-1].endswith("claude-haiku-5-5.")


async def test_a_missing_page_is_opened_again(tmp_path):
    _labelled_set(tmp_path, 2)
    (tmp_path / "pages" / "q1.txt").unlink()
    opened = []

    async def opener(url, robots):
        opened.append(url)
        return True, "page opened", "fresh text"
    texts = await scorer.page_texts(read_set(tmp_path), tmp_path, opener)
    assert texts == {"q0": "secret page text q0", "q1": "fresh text"} and opened == ["https://quill.example/1"]


# ---------- the claim check's hooks for the scorer ----------

async def test_check_claims_takes_a_model_and_collects_usage(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    seen = []

    async def pretend_ask(prompt, model, usage=None):
        seen.append(model)
        if usage is not None:
            usage.append("u")
        return ClaimReport(verdict="supported", problems=[], sensitive=[])
    monkeypatch.setattr(checks, "_ask_claims", pretend_ask)
    usage = []
    await check_claims({"title": "t"}, "text", "https://x.example/a", model="claude-sonnet-5-6", usage=usage)
    await check_claims({"title": "t"}, "text", "https://x.example/a")
    assert seen == ["claude-sonnet-5-6", checks.check_model()] and usage == ["u"]


def test_the_prompt_fingerprint_follows_the_prompt(monkeypatch):
    before = prompt_version()
    assert len(before) == 12 and prompt_version() == before
    monkeypatch.setattr(checks, "CLAIM_SYSTEM", checks.CLAIM_SYSTEM + " Be brief.")
    assert prompt_version() != before


# ---------- the reminder to score before a prompt or model change (F4.4c) ----------

def test_the_reminder_fails_when_the_prompt_changed_since_the_last_score(tmp_path, monkeypatch):
    import tests.test_quality_set as reminder
    monkeypatch.setattr(reminder, "QUALITY_DIR", tmp_path)
    (tmp_path / "results").mkdir()
    (tmp_path / "results" / "2026-12-24-x.json").write_text(
        json.dumps({"prompt_version": prompt_version(), "model": checks.check_model()}), encoding="utf-8")
    reminder.test_the_current_claim_prompt_and_model_have_been_scored()  # scored: passes
    monkeypatch.setattr(checks, "CLAIM_SYSTEM", checks.CLAIM_SYSTEM + " Be brief.")
    with pytest.raises(AssertionError, match="Run quality/score.py"):
        reminder.test_the_current_claim_prompt_and_model_have_been_scored()
