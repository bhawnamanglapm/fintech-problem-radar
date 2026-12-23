"""Export sweep findings for hand-labelling (F4.4a). Free: no AI call.

    .venv/Scripts/python.exe -m quality.export_set [--sweep SWEEP_ID] [--size 50]

Picks real findings (not the demo samples) across markets and categories, opens each link once with the same
safe check the sweep uses (time and size limits, no private addresses, robots.txt, never sites that forbid bots),
and writes quality/set.csv for a person to label. Page text goes to quality/pages/, which is never committed:
the repo is public and the text belongs to its publishers.

Rerunning keeps every row and label already in the sheet; it only adds findings until the set is full."""
import argparse
import asyncio
from datetime import date
from pathlib import Path

from lib.checks import HTML_TYPES, check_source, fetch_page, page_text
from quality.scoring import (QUALITY_DIR, SET_SIZE, pages_dir, pick, read_set, row_for, set_file,
                             write_set)


async def open_link(url: str, robots: dict, fetch=fetch_page) -> tuple[bool, str, str]:
    """(opens, reason, page text). Only the link is checked, not the story's age: a set is labelled long after
    the sweep that found it."""
    seen = {}

    async def keep(u, **kw):
        seen["page"] = await fetch(u, **kw)
        return seen["page"]

    result = await check_source(url, None, date.today(), need_date=False, robots=robots, fetch=keep)
    page = seen.get("page")
    text = ""
    if result.outcome == "passed" and page and page.content_type.split(";")[0].strip().lower() in HTML_TYPES:
        text = page_text(page.text)
    return result.outcome == "passed", result.reason, text


async def load_findings(sweep_id: str | None = None) -> list[dict]:
    from lib.db import db  # only the command needs the database; the tests pass findings in
    query = {"is_demo": False, **({"sweep_id": sweep_id} if sweep_id else {})}
    return await db.findings.find(query, {"_id": 0}).to_list(None)


async def export(findings: list[dict], folder: Path, size: int = SET_SIZE, opener=open_link) -> dict:
    rows = read_set(folder)
    have = {r["id"] for r in rows}
    new = pick([f for f in findings if f.get("id") not in have], max(0, size - len(rows)))
    robots: dict = {}
    pages = pages_dir(folder)
    for f in new:
        opens, reason, text = await opener(f["source_url"], robots)
        if text:
            pages.mkdir(parents=True, exist_ok=True)
            (pages / f"{f['id']}.txt").write_text(text, encoding="utf-8")
        rows.append(row_for(f, opens, reason))
    if new or not set_file(folder).exists():
        write_set(folder, rows)
    return {"added": len(new), "rows": len(rows), "links_dead": sum(r["link_opens"] != "yes" for r in rows)}


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--sweep", help="only findings from this sweep id")
    parser.add_argument("--size", type=int, default=SET_SIZE, help=f"how many findings in the set (default {SET_SIZE})")
    args = parser.parse_args()
    findings = await load_findings(args.sweep)
    if not findings:
        print("No real findings in the database yet: run a sweep first (F4.4a). Nothing written.")
        return
    summary = await export(findings, QUALITY_DIR, args.size)
    print(f"Added {summary['added']} finding(s); the set has {summary['rows']} of {args.size}. "
          f"{summary['links_dead']} link(s) did not open.")
    print(f"Label them in {set_file(QUALITY_DIR)}: matches_source (yes/no), wrong_fields, sensitive, notes.")


if __name__ == "__main__":
    asyncio.run(main())
