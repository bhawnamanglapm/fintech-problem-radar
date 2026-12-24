# Roadmap: Now, Next, Later

> **Stage 4 of 8.** State on 2026-12-24, from the open subtasks in [backlog.md](../02-product-definition/backlog.md).
> 151 of 178 subtasks were done before this case study. Every item below needs the owner: an account, a key, money, a
> person or a decision. The build rules left those for the owner.

## Now: go online and see real findings

| ID | Item | Backlog | Why first |
| --- | --- | --- | --- |
| RM-01 | Create the Render service and the Atlas database, set the keys and `APP_URL`, add `RADAR_URL` and `WEBHOOK_CRON_SECRET` to GitHub | F1.3a, F1.3b, F1.3d | Nothing else can run without it |
| RM-02 | Set a spending limit in the Claude Console and `MONTHLY_AI_LIMIT_USD`, then run one real sweep | F1.4c, F3.1e | DSC-02 is untested until then |
| RM-03 | Run the live claim test (4 Haiku calls) | F4.2d | Proves the claim check catches a made-up number |
| RM-04 | Verify a sending domain in Resend and set `EMAIL_FROM` | F1.5e | Until then, email reaches only the owner's Resend address |
| RM-05 | Set up backups and test one restore | F11.3d | Before any reader data exists |
| RM-06 | Turn on branch protection for `main` | F12.3 ([release.md](../../docs/release.md)) | So CI blocks a failing change instead of only reporting it |

## Next: measure quality and open to readers

| ID | Item | Backlog |
| --- | --- | --- |
| RM-07 | Label 50 real findings, then score Haiku against Sonnet for the claim check | F4.4a, F4.4d |
| RM-08 | Run three scheduled sweeps in a row with no unnoticed failure | F12.4a |
| RM-09 | Try one Render rollback on a quiet day | F12.4c |
| RM-10 | Send the link-permission requests to RBI, MAS, SEBI and the FCA | F3.3e |
| RM-11 | Get the privacy and terms pages reviewed, including whether the consent wording covers alerts | F9.4a |
| RM-12 | Screen-reader pass; email in Gmail and Outlook on phone and desktop | F6.4c, F8.1e |
| RM-13 | Set a target for each metric | F10.4a |
| RM-14 | Choose and invite beta readers, release to them, update the README | F12.5a, F12.5b, F12.4d, F12.4e |

## Later: only once people return

| ID | Item | Backlog |
| --- | --- | --- |
| RM-15 | Define the return rate that switches payments on | F10.4b |
| RM-16 | Decide price, currency and what Pro includes; check GST with a CA; run Razorpay in test mode | F16.1a, [payments.md](../../docs/payments.md) |
| RM-17 | Turn `PRO_GATE` on | EP-16 |

## Order

RM-01, RM-02, RM-04, RM-05 and RM-06 come first, in any order. RM-07 needs real findings from RM-02. The beta (RM-14)
waits for RM-07, RM-08 and RM-11. Payments (RM-15 to RM-17) wait for the beta's return rate. That follows the
backlog's own goal for F16: "Charge only after people return regularly".
