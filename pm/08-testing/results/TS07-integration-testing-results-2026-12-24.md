# TS07 results · Integration testing

| | |
|---|---|
| Task | [TS07](../TS07-integration-testing.md) |
| Run | 2026-12-24 |
| Environment | Local Windows computer and GitHub Actions CI. Not online, so nothing ran in production |
| Run by | Claude Code |

## Results

| ID | Check | Result | Evidence |
|---|---|---|---|
| IT-1 | App with MongoDB | Pass | CI run 51552695683 on `main` (`e470596`), 2026-12-24 |
| IT-2 | Claude API, real | Not run | F1.4c, F4.2d |
| IT-3 | Resend, real | Not run | Owner's key; F1.5e |
| IT-4 | Google sign-in, real | Not run | Owner's keys |
| IT-5 | Razorpay test mode | Not run | [payments.md](../../../docs/payments.md) |

**Totals:** 5 checks; 4 not run or not done.

## Left to do

- IT-2: Claude API, real (F1.4c, F4.2d)
- IT-3: Resend, real (Owner's key; F1.5e)
- IT-4: Google sign-in, real (Owner's keys)
- IT-5: Razorpay test mode ([payments.md](../../../docs/payments.md))
