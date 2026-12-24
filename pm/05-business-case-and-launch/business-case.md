# Business case

> **Stage 5 of 8. A cost floor, not a forecast.** No sweep has been paid for, no reader exists and no price is set,
> so there is no revenue or demand figure. Each number below comes from a file in the repository or a provider's
> page named there.

## Where it stands on 2026-12-24

- **Built and tested offline:** 683 backend tests and 6 browser journeys pass in CI.
- **Not online.** No real sweep has run, and there are no readers.
- **Payments are built but off.** The price is a ₹1 placeholder (F16.1a).

## The ask

1. A small, fixed monthly spend to go online and run daily sweeps.
2. The owner's time to review findings each morning.
3. Decisions on targets and price once readers return.

## Assumptions

| ID | Assumption | Source |
| --- | --- | --- |
| B-01 | One sweep a day, four categories, up to 5 web searches per category | `SWEEP_SEARCHES_PER_CATEGORY` default ([README](../../README.md)) |
| B-02 | Web search is billed at $10 per 1,000 searches, plus tokens | `backend/lib/costs.py`, from the web search tool page read 2026-12-24 |
| B-03 | Render's cheapest always-on plan is $7 a month | Render's pricing page, December 2026 ([README](../../README.md)) |
| B-04 | MongoDB Atlas and Resend start on their free plans | [README](../../README.md) |
| B-05 | AI spend is capped at `MONTHLY_AI_LIMIT_USD`, $30 by default | [operations.md](../../docs/operations.md) |

## Investment: the running cost

| Item | Per month | Basis |
| --- | --- | --- |
| Hosting (Render, always on) | $7 | B-03. The free plan costs $0 but sleeps and can stop a sweep (R-06) |
| Database (Atlas free) | $0 | B-04, up to 512 MB |
| Email (Resend free) | $0 | B-04, up to 100 a day |
| Web searches | Up to about $6 | B-01 and B-02: 4 × 5 = 20 searches a sweep = $0.20, × 30 days. A retried category adds up to 5 more |
| AI tokens (sweep model, claim checks, problem links) | **Not measured** | Read from the admin page after the first real sweeps (RM-02) |
| Ceiling on all AI spend | $30 | B-05, a limit the owner can change |

**Floor:** about $13 a month before tokens. **Ceiling:** $37 a month with the AI limit at its default.

**Not included:**
- Razorpay's fees, which were not read.
- A domain name.
- Any paid plan for Atlas or Resend.

## Break-even

Members needed = monthly running cost ÷ (price a member pays − payment fees).

- **At the ₹1 test price,** no number of members covers the cost.
- **No real price exists to put in the formula.** Choosing one is F16.1a.
- **The cost is in dollars and the price in rupees.** No exchange rate is assumed here.

## The downside

If nobody returns, the loss is the monthly floor to ceiling above, plus the owner's review time. Turning the
schedule off stops all AI spend at once.

## Options

| Option | Cost | Gives |
| --- | --- | --- |
| 1. Stay offline | $0 | Nothing learned |
| 2. Go online on free plans | AI spend only, up to the limit | Real findings; a sleeping server may stop sweeps |
| 3. Go online on Render's $7 plan (recommended by the roadmap's order) | About $13 a month plus tokens, at most $37 | Real findings, reliable sweeps, the beta |

## What would change the decision

- **The first real sweeps** show token costs that push the month past the limit.
- **The labelled test set** shows published accuracy under 95% (KPI-01).
- **Beta readers** don't return (KPI-12).
