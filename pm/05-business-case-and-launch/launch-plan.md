# Launch plan: going online and opening the beta

> **Stage 5 of 8.** The checklist for stage 0 to stage 1 of the [go-to-market plan](go-to-market.md). The state of
> each check is on 2026-12-24.

## Launch readiness checklist

### Product

| ID | Check | State |
| --- | --- | --- |
| LR-01 | All four categories and five markets come back from a real sweep | Not run (F3.1e) |
| LR-02 | Published accuracy 95% or more on 50 labelled findings | Not run (F4.4a) |
| LR-03 | Pending, rejected and withdrawn findings appear nowhere public | Pass: tests in [test_public_status.py](../../backend/tests/test_public_status.py) |
| LR-04 | Main pages pass the automated accessibility check | Pass (2026-12-24, [accessibility-check.md](../../docs/accessibility-check.md)) |
| LR-05 | Screen-reader pass | Not run (F6.4c) |

### Email

| ID | Check | State |
| --- | --- | --- |
| LR-06 | A sending domain is verified in Resend | Not done (F1.5e) |
| LR-07 | The email reads well in Gmail and Outlook, on phone and desktop | Not run (F8.1e) |
| LR-08 | Nobody gets two emails in a day; a failure is retried without duplicates | Pass: [test_daily_schedule.py](../../backend/tests/test_daily_schedule.py), [test_email_failures.py](../../backend/tests/test_email_failures.py) |

### Legal and privacy

| ID | Check | State |
| --- | --- | --- |
| LR-09 | Privacy, terms and contact pages reviewed by a lawyer | Not done (F9.4a) |
| LR-10 | Email only after an unticked box is ticked; consent recorded | Pass: [test_privacy.py](../../backend/tests/test_privacy.py), browser journey |
| LR-11 | Regulator link permissions requested | Not sent (F3.3e) |

### Cost safeguards

| ID | Check | State |
| --- | --- | --- |
| LR-12 | Claude Console spending limit set | Owner (F1.4c) |
| LR-13 | `MONTHLY_AI_LIMIT_USD` set from a real sweep's cost | Not done; default $30 |

### Operations

| ID | Check | State |
| --- | --- | --- |
| LR-14 | App online with its own database and keys | Not done (F1.3) |
| LR-15 | Backups taken and one restore tested | Not done (F11.3d) |
| LR-16 | Three scheduled sweeps in a row without an unnoticed failure | Not run (F12.4a) |
| LR-17 | A Render rollback tried once | Not run; the git revert was tested on 2026-12-24 ([release.md](../../docs/release.md)) |
| LR-18 | Branch protection on `main` | Not done (owner) |

## Order

LR-14, LR-12, then the first sweep (LR-01). Next LR-02 and LR-13 from its findings. Then LR-06 and LR-07, LR-15,
LR-16 and LR-17, and LR-09 and LR-11 in parallel. The beta opens when all are Pass.

## Go / no-go

**Go** when every LR row is Pass. **No-go** if any of these happens:
- a sensitive finding was published without review;
- published accuracy is under 95%;
- a sweep failed without an editor alert.

**State on 2026-12-24:** no-go. 4 of 18 checks pass, and the rest need the owner or a live site.

## Rollback

| Problem | What to do |
| --- | --- |
| A bad finding | Withdraw it in Review; it disappears everywhere at once |
| A bad release | Roll back on Render, then revert in git |
| Bad data | Restore a backup into a new database |

The steps are in [release.md](../../docs/release.md).
