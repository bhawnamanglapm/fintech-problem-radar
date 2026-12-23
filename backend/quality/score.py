"""Score the claim-check model and prompt against the labelled set (F4.4b, F4.4d).

    .venv/Scripts/python.exe -m quality.score --model claude-haiku-5-5 --model claude-sonnet-5-6
    .venv/Scripts/python.exe -m quality.score --model claude-haiku-5-5 --yes      # COSTS MONEY

Without --yes it only shows how many AI calls it would make and what they could cost, and spends nothing.
With --yes it runs the real claim check on every labelled finding, once per model, prints the scores, saves them
to quality/results/ (no page text) and names the cheapest model that passes. Changing CHECK_MODEL stays a person's
decision. Run it before every change to the claim prompt or model (F4.4c); see docs/quality-test-set.md."""
import argparse
import asyncio
import json
import os
from datetime import date
from pathlib import Path

from lib.checks import CLAIM_MAX_TOKENS, check_claims, check_model, claim_prompt, prompt_version, sensitive_words
from quality.export_set import open_link
from quality.scoring import (PASS_ACCURACY, QUALITY_DIR, SET_SIZE, Checked, cheapest_passing, cost, estimate,
                             finding_of, labelled_rows, pages_dir, read_set, results_dir, score)

NOT_RUN = ("the claim check failed to run", "the claim check did not run: ANTHROPIC_API_KEY")
CONCURRENT_CALLS = 4


async def page_texts(rows: list[dict], folder: Path, opener=open_link) -> dict[str, str]:
    """The saved text of each page, or the page opened again when the text is missing."""
    texts, robots = {}, {}
    for row in rows:
        path = pages_dir(folder) / f"{row['id']}.txt"
        if path.exists():
            texts[row["id"]] = path.read_text(encoding="utf-8")
        else:
            _, _, texts[row["id"]] = await opener(row["source_url"], robots)
    return texts


async def check_all(model: str, labelled, texts: dict[str, str], checker) -> tuple[list[Checked], dict]:
    usage: list = []
    gate = asyncio.Semaphore(CONCURRENT_CALLS)

    async def one(row, matches, sensitive) -> Checked:
        finding, text = finding_of(row), texts.get(row["id"], "")
        async with gate:
            r = await checker(finding, text, row["source_url"], model=model, usage=usage)
        return Checked(id=row["id"], matches=matches, sensitive=sensitive, link_opens=row["link_opens"] == "yes",
                       outcome=r.outcome, ran=not r.reason.startswith(NOT_RUN), has_text=bool(text.strip()),
                       ai_sensitive=list(r.sensitive), word_sensitive=sorted(sensitive_words(finding)))

    checked = await asyncio.gather(*(one(*item) for item in labelled))
    tokens = {"input_tokens": sum(getattr(u, "input_tokens", 0) or 0 for u in usage),
              "output_tokens": sum(getattr(u, "output_tokens", 0) or 0 for u in usage)}
    return list(checked), tokens


def save(folder: Path, model: str, scores: dict, tokens: dict, checked: list[Checked], today: date) -> dict:
    result = {"date": today.isoformat(), "model": model, "prompt_version": prompt_version(),
              "pass_accuracy": PASS_ACCURACY, "scores": scores, **tokens,
              "cost_usd": cost(model, tokens["input_tokens"], tokens["output_tokens"]),
              "rows": [{"id": c.id, "matches_source": c.matches, "sensitive": sorted(c.sensitive),
                        "link_opens": c.link_opens, "outcome": c.outcome, "ran": c.ran, "let_through": c.let_through,
                        "ai_sensitive": c.ai_sensitive, "word_sensitive": c.word_sensitive} for c in checked]}
    out = results_dir(folder)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{today.isoformat()}-{model}.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    return result


def _money(value) -> str:
    return "unknown (no price listed for this model)" if value is None else f"${value:.4f}"


def report(result: dict) -> str:
    s = result["scores"]
    acc = "n/a" if s["published_accuracy"] is None else f"{s['published_accuracy']:.0%}"
    lines = [f"\n{result['model']} (claim prompt {result['prompt_version']}): {'PASSES' if s['passes'] else 'does not pass'}",
             f"  links open:          {s['links_open']} of {s['labelled']}",
             f"  match their source:  {s['match_source']} of {s['labelled']} (your labels)",
             f"  let through:         {s['let_through']}, of which {s['bad_let_through']} wrong -> published accuracy {acc} "
             f"(needs {PASS_ACCURACY:.0%})",
             f"  wrongly held:        {s['wrongly_held']} good finding(s) sent to review",
             f"  bad ones caught:     {s['bad_caught']}",
             f"  missed sensitive:    {s['missed_sensitive']}",
             f"  failed to run:       {s['failed_to_run']}; no page text: {s['no_page_text']}",
             f"  tokens:              {result['input_tokens']} in, {result['output_tokens']} out; cost {_money(result['cost_usd'])}"]
    if s["why_not"]:
        lines.append("  why not: " + "; ".join(s["why_not"]))
    return "\n".join(lines)


async def run(models: list[str], folder: Path, yes: bool, checker=check_claims, opener=open_link,
              today: date | None = None, say=print) -> dict:
    labelled = labelled_rows(read_set(folder))
    if not labelled:
        say(f"No labelled findings in {folder / 'set.csv'} yet. Export with quality.export_set and label them first.")
        return {"spent": False, "results": []}
    if len(labelled) < SET_SIZE:
        say(f"Only {len(labelled)} labelled finding(s); the target is {SET_SIZE}. Scores on a small set are rough.")
    texts = await page_texts([row for row, _, _ in labelled], folder, opener)
    prompts = [len(claim_prompt(finding_of(row), texts.get(row["id"], ""), row["source_url"])) for row, _, _ in labelled]
    for model in models:
        e = estimate(model, prompts, CLAIM_MAX_TOKENS)
        say(f"{model}: {e['calls']} call(s), about {e['input_tokens']} input tokens ({_money(e['input_cost'])}); "
            f"answers at most {_money(e['most_output_cost'])} if every one used the full {CLAIM_MAX_TOKENS}-token limit.")
    if not yes:
        say("Nothing spent. Add --yes to run these calls.")
        return {"spent": False, "results": []}
    if checker is check_claims and not os.environ.get("ANTHROPIC_API_KEY", "").strip():
        say("ANTHROPIC_API_KEY is not set, so nothing was run.")
        return {"spent": False, "results": []}
    results = []
    for model in models:
        checked, tokens = await check_all(model, labelled, texts, checker)
        result = save(folder, model, score(checked), tokens, checked, today or date.today())
        results.append(result)
        say(report(result))
    best = cheapest_passing(results)
    say(f"\nCheapest model that passes: {best['model']}." if best else "\nNo model passes; keep findings in review.")
    return {"spent": True, "results": results, "cheapest": best["model"] if best else None}


async def main() -> None:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent.parent / ".env")
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--model", action="append", help="a model to score; repeat to compare (default: CHECK_MODEL)")
    parser.add_argument("--yes", action="store_true", help="run the paid AI calls")
    args = parser.parse_args()
    await run(args.model or [check_model()], QUALITY_DIR, args.yes)


if __name__ == "__main__":
    asyncio.run(main())
