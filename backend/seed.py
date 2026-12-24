"""Seeds the public sample demo board (is_demo=True). Idempotent: replaces only demo findings and demo problem groups.
Run: cd backend && python seed.py

The stories are made-up examples of common fintech problems. Every company and regulator is a
placeholder ("Sample ..."), so no real organisation is tied to an event that did not happen.
existing_solutions and extra_sources stay empty: filling them would mean naming real products."""

import asyncio
import logging
from datetime import datetime, timedelta

from lib.db import db, ensure_indexes
from models.schemas import Finding, ProblemGroup, utcnow

logger = logging.getLogger(__name__)

# key_in_days: a regulation's key date, counted from the day the seed runs, so it never goes stale.
DEMO = [
    # --- Outages & app failures ---
    dict(title="UPI payments fail for hours at a large wallet during a festive sale; money debited but orders not placed",
         category="outage", severity=5, market="India", confidence="user_complaint", companies=["Sample Wallet", "Sample Shop"],
         summary="Shoppers reported UPI payments timing out at a popular wallet during the evening peak of a festive sale. Money left their bank accounts, but the orders were never confirmed.",
         impact="Thousands of customers wait for automatic reversals, support queues explode, and merchants lose sales at their busiest hour.",
         who_affected="Wallet users paying by UPI during peak hours, and the merchants selling through the sale.",
         buyer="Payment apps and online merchants (head of payments or customer support)",
         product_idea="Debited-but-not-confirmed tracker that tells customers exactly when their money comes back",
         product_idea_detail="Matches bank debits with failed orders, shows each customer the expected reversal date and files the dispute automatically when that date passes. Payment apps pay per resolved case. First feature: a status page per stuck payment, sent by SMS."),
    dict(title="Neobank app login loop locks customers out on payday",
         category="outage", severity=4, market="UK", confidence="reported", companies=["Sample Neobank"],
         summary="After an app update, customers of a digital bank were sent back to the login screen again and again, on the morning their salaries arrived.",
         impact="Customers could not pay rent or move money for most of the day; complaints and account closures followed.",
         who_affected="App-only bank customers with no branch or web banking to fall back on.",
         buyer="Digital banks (head of engineering or operations)",
         product_idea="Release safety net that rolls back a bad mobile update before most customers see it",
         product_idea_detail="Watches login success and payment errors per app version and stops a rollout or switches on a safe fallback flow when they drop. Priced per monthly active user. First feature: a login-failure alarm per app version."),
    dict(title="Card processor outage declines online payments for merchants on three continents",
         category="outage", severity=5, market="Global", confidence="official", companies=["Sample Card Processor"],
         summary="A card processing provider confirmed a two-hour outage in which most online card payments were declined, across merchants in several regions.",
         impact="Merchants lost sales and saw customers try again with other cards; some were charged twice when the service came back.",
         who_affected="Online merchants with a single card processor, and their customers.",
         buyer="Online merchants and payment platforms (head of payments)",
         product_idea="Automatic failover between card processors for mid-sized merchants",
         product_idea_detail="Routes each payment to a second processor when the first one's decline rate jumps, and stops duplicate charges on retries. Charged per payment routed. First feature: a decline-rate alert per processor."),
    # --- Regulation ---
    dict(title="Central bank tightens rules for digital lending apps: loans must be paid straight from the lender's account",
         category="regulation", severity=4, market="India", confidence="official", companies=["Sample Central Bank", "Sample Lending App"],
         key_in_days=45, key_date_label="takes_effect",
         summary="New rules say loan money must go straight from the regulated lender to the borrower, and repayments straight back, with no app's own account in between. Fees must be shown up front.",
         impact="Lending apps must rebuild their money flows and fee screens before the deadline or stop lending.",
         who_affected="Lending apps, their partner lenders, and borrowers who take small loans through apps.",
         buyer="Lending apps and their partner lenders (compliance and product teams)",
         product_idea="Compliance kit that checks a lending app's money flow and fee screens against the new rules",
         product_idea_detail="Maps how money moves between lender, app and borrower, flags any step that breaks the rules, and produces the fee statement borrowers must see. Priced per app. First feature: a money-flow checklist with pass or fail per step."),
    dict(title="New instant-payment rule makes banks check the payee's name before every transfer",
         category="regulation", severity=3, market="EU", confidence="official", companies=["Sample Payments Authority"],
         key_in_days=90, key_date_label="takes_effect",
         summary="Banks and payment firms must check that the name a customer types matches the account holder before sending a transfer, and show the result to the customer.",
         impact="Smaller payment firms need a name-checking service and new screens; transfers may be held when names do not match.",
         who_affected="Banks, payment firms and businesses that send many transfers.",
         buyer="Smaller banks and payment firms (head of payments)",
         product_idea="Payee name checking as a ready-made service for small payment firms",
         product_idea_detail="One connection that checks payee names across banks and returns match, close match or no match, with suggested wording for the customer. Priced per check. First feature: a bulk name check for business payment files."),
    dict(title="Consumer regulator proposes letting people move their bank data to any app",
         category="regulation", severity=3, market="US", confidence="official", companies=["Sample Consumer Regulator"],
         key_in_days=30, key_date_label="comments_close",
         summary="A proposed rule would require banks to share a customer's account data with any app the customer chooses, through a secure connection and free of charge.",
         impact="Banks would need data-sharing connections; apps that copy data by logging in as the customer would have to switch.",
         who_affected="Banks, budgeting and lending apps, and customers who connect their accounts to apps.",
         buyer="Mid-sized banks and credit unions (technology and compliance teams)",
         product_idea="Data-sharing connection that a small bank can switch on without building it",
         product_idea_detail="A hosted connection that meets the proposed standard, with customer consent screens and an audit log. Priced per account connected. First feature: a consent dashboard showing which apps each customer has allowed."),
    # --- Customer pain ---
    dict(title="Customers wait weeks for refunds on failed card payments while bank and merchant blame each other",
         category="customer_pain", severity=3, market="India", confidence="user_complaint", companies=["Sample Bank", "Sample Shop"],
         summary="Complaint forums show many customers whose card was charged for a failed order. The bank tells them to ask the merchant, and the merchant tells them to ask the bank.",
         impact="Money stays stuck for weeks, trust in online card payments drops, and complaints reach the banking ombudsman.",
         who_affected="Card users shopping online, especially for large purchases.",
         buyer="Banks (customer experience team) and online merchants",
         product_idea="Refund tracker that shows both bank and merchant the same payment record",
         product_idea_detail="Customers forward the charge; the tracker gets the payment's status from both sides, says who must act, and escalates to the ombudsman after the allowed time. Banks pay per case. First feature: a shared timeline for one disputed payment."),
    dict(title="Buy-now-pay-later late fees pile up because customers miss the reminders",
         category="customer_pain", severity=2, market="US", confidence="reported", companies=["Sample Pay Later"],
         summary="Users of a pay-later service say instalments were taken on dates they did not expect and reminders went to old email addresses, leading to repeated late fees.",
         impact="Small fees add up for customers on tight budgets, and complaints damage the provider's standing with regulators.",
         who_affected="Shoppers spreading payments across several pay-later plans.",
         buyer="Pay-later providers (head of collections or customer experience)",
         product_idea="One calendar of every pay-later instalment across providers",
         product_idea_detail="Collects instalment dates from all of a customer's plans, warns before each one and offers to move a date when the balance is low. Free for customers; providers pay to reduce late payments. First feature: a combined instalment calendar."),
    dict(title="Authorised push-payment scam victims struggle to get reimbursed by small payment firms",
         category="customer_pain", severity=4, market="UK", confidence="reported", companies=["Sample Payment Firm"],
         summary="Victims who were tricked into sending money say small payment firms take weeks to decide on reimbursement and ask for the same evidence again and again.",
         impact="Victims wait for large sums, and firms face complaints and growing reimbursement costs they did not plan for.",
         who_affected="Scam victims and the smaller firms that sent or received the money.",
         buyer="Small payment firms (fraud and complaints teams)",
         product_idea="Scam reimbursement case manager for small payment firms",
         product_idea_detail="Collects the victim's evidence once, splits the cost between sending and receiving firm by the rules, and tracks every deadline. Priced per case. First feature: a single evidence form shared by both firms."),
    # --- Industry ---
    dict(title="Digital bank pulls back from small-business lending as defaults rise",
         category="industry", severity=3, market="Singapore", confidence="reported", companies=["Sample Digital Bank"],
         summary="A digital bank is reported to have cut new loans to small businesses after more borrowers fell behind on repayments.",
         impact="Small businesses lose a fast source of credit and turn to costlier lenders.",
         who_affected="Small businesses that relied on quick online loans.",
         buyer="Digital banks and small-business lenders (credit risk team)",
         product_idea="Early-warning risk signals for small-business loans from live sales data",
         product_idea_detail="Reads a borrower's sales and payment data (with consent) and flags falling revenue months before a missed repayment. Priced per loan monitored. First feature: a weekly revenue-drop alert."),
    dict(title="Banking-as-a-service provider drops fintech clients after a compliance review; startups must move accounts within 60 days",
         category="industry", severity=4, market="EU", confidence="reported", companies=["Sample BaaS Provider"],
         summary="A provider that offers bank accounts to fintech startups told several clients it will close their programmes after a compliance review, giving them 60 days to move.",
         impact="Startups must find a new provider, move customer accounts and cards, and keep customers informed, all at short notice.",
         who_affected="Fintech startups built on a single banking provider, and their customers.",
         buyer="Fintech startups (founders and head of operations)",
         product_idea="Migration kit for moving customer accounts between banking providers",
         product_idea_detail="Maps customers, balances and cards from one provider to another, plans the switch date and drafts customer messages. Priced per migration. First feature: a checklist and timeline for a 60-day move."),
    dict(title="Payment aggregators face a squeeze as merchant fees on small UPI payments stay at zero",
         category="industry", severity=3, market="India", confidence="reported", companies=["Sample Aggregator"],
         summary="Payment aggregators say they earn nothing on most small UPI payments, while their costs for servers, fraud checks and support keep rising.",
         impact="Aggregators cut support and push merchants towards paid add-ons; small merchants get slower help when payments fail.",
         who_affected="Payment aggregators and the small merchants who use them.",
         buyer="Payment aggregators (strategy and product teams)",
         product_idea="Paid add-ons that small merchants actually want on top of free UPI",
         product_idea_detail="Bundles instant settlement, payment reconciliation and failed-payment alerts into a low monthly plan. Aggregators white-label it. First feature: a daily reconciliation report sent on WhatsApp."),
]


# Samples about the same underlying problem, so the demo shows "Seen before" (F13.1c): (group id, name, DEMO indexes).
DEMO_GROUPS = [("demo-failed-payments", "Failed payments that take money without completing", [0, 6])]


def build_groups(now: datetime) -> list[ProblemGroup]:
    return [ProblemGroup(id=gid, problem=name, is_demo=True, created_by="seed", created_at=now, updated_at=now)
            for gid, name, _ in DEMO_GROUPS]


def build_samples(now: datetime) -> list[Finding]:
    """The demo findings as they will be stored; no database needed."""
    group_of = {i: gid for gid, _, members in DEMO_GROUPS for i in members}
    out = []
    for i, raw in enumerate(DEMO):
        d = dict(raw)
        days = d.pop("key_in_days", None)
        if days is not None:
            d["key_date"] = (now + timedelta(days=days)).date().isoformat()
        found = now - timedelta(hours=3 * i)
        # Published, so the public demo board shows them (F5.1); they are our own made-up samples.
        out.append(Finding(**d, source_url="https://example.com/demo/", source_name="Sample sweep (demo data)",
                           published_date=None, found_at=found, is_demo=True,
                           status="published", published_at=found, check_result="passed", group_id=group_of.get(i)))
    return out


async def seed_if_empty() -> None:
    """Load the samples when the demo board has none, so a new live database needs no manual seed. The server runs
    this in the background at startup; a failure is logged and never stops the site."""
    try:
        if await db.findings.find_one({"is_demo": True}, {"_id": 1}) is None:
            await main()
    except Exception:
        logger.exception("Could not load the sample demo findings")


async def main() -> None:
    await ensure_indexes()
    await db.findings.delete_many({"is_demo": True})  # demo replay only; live findings untouched
    await db.problem_groups.delete_many({"is_demo": True})
    now = utcnow()
    docs = [f.model_dump() for f in build_samples(now)]
    await db.findings.insert_many(docs)
    await db.problem_groups.insert_many([g.model_dump() for g in build_groups(now)])
    print(f"Seeded {len(docs)} demo findings")


if __name__ == "__main__":
    asyncio.run(main())
