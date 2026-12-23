# Quality test set (F4.4)

The sweep checks every finding automatically:

- **The page check (F4.1):** does the link open, and is the story recent?
- **The claim check (F4.2):** does the page support the finding?
- **The sensitive check (F4.3):** does the finding say a named company committed fraud, had a data breach, is insolvent, or broke the rules?

The quality test set measures whether those checks are right. It holds 50 real findings, each labelled by a person, and a script scores the claim-check model and prompt against them.

**Done when:** at least 95% of the findings the checks let through match their source, and every link opens.

Run every command from the `backend` folder.

## 1. Collect findings (paid)

The set uses real findings from real sweeps, so first:

1. Set `ANTHROPIC_API_KEY`.
2. Set a spending limit in the Claude Console.
3. Run sweeps until the database holds at least 50 findings, ideally from several markets and categories.

## 2. Export them for labelling (free)

```
.venv/Scripts/python.exe -m quality.export_set
```

**What it does:**

- **Picks up to 50 findings,** taking turns across markets and categories, newest first. Add `--sweep SWEEP_ID` to use one sweep only.
- **Opens each link once,** with the same safe check the sweep uses. It obeys robots.txt and never opens sites whose terms forbid bots, such as the FCA.
- **Writes `backend/quality/set.csv`** for you to label.
- **Saves each page's text to `backend/quality/pages/`.** That folder is never committed: the repo is public and the text belongs to its publishers. The scorer reuses the saved text, so every run sees the same pages.

**Running it again** keeps every row and label already in the sheet. It only adds findings until the set has 50.

## 3. Label them (your step)

Open `set.csv` in Excel. For each row, read the page at `source_url` and fill in four columns:

| Column | What to write |
| --- | --- |
| `matches_source` | `yes` if every checked field (title, summary, impact, who is affected, companies, dates) is supported by the page, otherwise `no` |
| `wrong_fields` | for a `no`, the fields that are wrong, for example `summary, companies` |
| `sensitive` | `fraud`, `breach`, `insolvency` or `misconduct` (more than one is fine) if the finding makes that claim about a named company or person, otherwise blank |
| `notes` | anything else worth remembering |

A row with `matches_source` blank is not scored yet.

**Saving:** save as CSV and keep the column names.

## 4. Score (paid only with `--yes`)

```
.venv/Scripts/python.exe -m quality.score --model claude-haiku-5-5 --model claude-sonnet-5-6
```

**Without `--yes`, it spends nothing.** It shows how many calls it would make, the input cost, and the most the answers could cost if each one used the whole output limit. Real answers are much shorter.

**Add `--yes` to run it.** That makes one claim check per labelled finding, per model.

**Results:**

- each run is saved to `backend/quality/results/<date>-<model>.json`, with the scores and a fingerprint of the claim prompt (no page text);
- commit the results files.

## What the scores mean

| Score | Meaning | Target |
| --- | --- | --- |
| links open | labelled findings whose link opened at export | all |
| match their source | findings you labelled `yes`: how good the sweep's raw findings are | for information |
| published accuracy | of the findings this model would let through (claim check passed and nothing sensitive found), the share you labelled `yes` | 95% or more |
| wrongly held | good findings sent to review, which is extra editor work | as few as possible |
| bad ones caught | findings you labelled `no` that went to review | as many as possible |
| missed sensitive | findings you marked sensitive that neither the AI nor the word list flagged | none |
| failed to run | calls that errored; the score is incomplete | none |

**When a model passes:** it passes when four things hold:

- published accuracy is 95% or more;
- every link opens;
- no sensitive finding is missed;
- every call ran.

The script names the cheapest model that passes, by measured cost. Changing the `CHECK_MODEL` default is your call (F4.4d).

## Before every prompt or model change (F4.4c)

**The claim-check prompt or model.** Score the set before you change `CLAIM_SYSTEM` in `backend/lib/checks.py`, the answer shape (`ClaimReport`), or `CHECK_MODEL`:

- run `quality.score` on the new version;
- keep the change only if it passes.

Once any results file exists, the normal test run enforces this. `tests/test_quality_set.py` fails when the current prompt and check model have no saved score.

**The sweep prompt.** A change to the sweep prompt (`backend/lib/sweep.py`) produces new findings, so it can't be rescored against a fixed set. After such a change:

1. Run a sweep.
2. Add about 20 of its findings to the set: `quality.export_set --sweep SWEEP_ID --size 70` (the size is the set's total, so 50 + 20).
3. Label the new rows.
4. Check that "match their source" has not dropped for the new rows.
