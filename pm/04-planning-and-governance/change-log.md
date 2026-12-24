# Change log: decisions that were revised

> **Stage 4 of 8.** State on 2026-12-24. Each row is a decision that was changed while building, written as a change
> request. There was no change board: the owner set the backlog, and the changes were made task by task. Rows
> CR-01 to CR-04 compare the imported code (commit `b8cf8c0`) with this product; the rest changed during the
> build.

| ID | Task | Was | Now | Why, as recorded | Trade-off | Source |
| --- | --- | --- | --- | --- | --- | --- |
| CR-01 | F1.6 | Sign-in through Clerk | The app's own sign-in: emailed link, Google or password, sessions in MongoDB | The backlog task "Replace Clerk with the app's own sign-in" | More code to own and test (16 auth tests) | [README](../../README.md) |
| CR-02 | F1.5 | Emergent's email service, scheduler and AI package | Resend, GitHub Actions and Anthropic's own Python package | `emergentintegrations` is not on the public package index | A public repository's schedules stop after 60 days without activity (R-08) | [README](../../README.md) |
| CR-03 | F1.2 | 32 packages in `requirements.txt` | 12 the app imports; test tools in `requirements-dev.txt` | Render installs only what the app needs | – | [README](../../README.md) |
| CR-04 | F3.2 | One AI call for all categories | One call per category; a failed category is retried once and the others still save | One failure no longer loses the whole sweep | More calls per sweep | [README](../../README.md) |
| CR-05 | F6.2 | The board, finding pages and trends were Pro only | Open to everyone while `PRO_GATE` is off (the default) | Show the value before asking anyone to sign up (EP-6) | Nothing to sell until the gate is turned on | [README](../../README.md) |
| CR-06 | F7.1 | Region | Market everywhere; several markets at once; a market choice includes Global findings | Five launch markets | – | [README](../../README.md) |
| CR-07 | F8.2 | A setting for emails a day | One sweep and one email a day; the setting is gone | "Send one short, useful email a day" (EP-8); time for review between the two | Readers can't get more than one email | [README](../../README.md) |
| CR-08 | F5.1 | The email picked findings by when they were found | By when they were published | A finding an editor approves later must still go out | – | [README](../../README.md) |
| CR-09 | F16.1 | Cancelling stopped Pro at once | Pro stays on until the end of the paid period | The task's "keep access as promised" | A cancelled member keeps access for up to a period | [payments.md](../../docs/payments.md) |
| CR-10 | F16.1 | Pro ended at the first failed renewal | Pro stays on while Razorpay retries (status `pending`) | A failed card is often fixed during the retries | Up to about 3 days of unpaid access; owner may reverse (A-04) | [payments.md](../../docs/payments.md) |
| CR-11 | F16.1 | ₹1 written into the pages and the checkout | Prices and plan names from server settings, ₹1 by default | So the owner can set real prices without code | – | [payments.md](../../docs/payments.md) |
