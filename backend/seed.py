"""Seeds the public sample demo board (is_demo=True). Idempotent: replaces only demo findings.
Run: cd /app/backend && python seed.py"""

import asyncio
from datetime import timedelta

from lib.db import db, ensure_indexes
from models.schemas import Finding, utcnow

DEMO = [
    dict(title="Passengers stuck for hours as airline app crashes during Diwali check-in rush", category="website_app", severity=4,
         region="India", companies=["Sample Air", "Sample Airport"],
         summary="A major carrier's mobile app and web check-in returned errors for several hours during the festive peak, pushing thousands of travelers into airport counter queues.",
         impact="Missed flights, crowded terminals and social-media backlash; counter staff were overwhelmed and rebooking fees piled up for travelers.",
         who_affected="Domestic flyers checking in online during peak festival travel.",
         product_idea="Offline-ready boarding pass wallet with automatic fallback when airline systems fail",
         product_idea_detail="A wallet app that caches boarding passes and PNR status, detects airline outages from crowd signals and tells travelers exactly which counter to go to. Airports pay for queue analytics; travelers get it free. First feature: outage alert + cached boarding pass."),
    dict(title="New e-visa fee hike and photo rule confuse first-time applicants", category="gov_policy", severity=3,
         region="Southeast Asia", companies=["Sample Immigration Dept"],
         summary="A popular holiday destination raised its e-visa fee and introduced strict photo-background rules without a grace period; many applications were rejected in the first week.",
         impact="Rejected applications delay trips and trigger last-minute ticket changes; agents absorb support load.",
         who_affected="Leisure travelers and small travel agents filing e-visas.",
         product_idea="Visa photo and form pre-checker that flags rejections before submitting",
         product_idea_detail="A web tool that validates photos, passport scans and form answers against each country's latest rules. Travel agents pay per check or monthly. First feature: photo compliance checker for 10 top destinations."),
    dict(title="Refund delays: travelers wait months for cancelled-flight refunds via online agencies", category="traveler_pain", severity=4,
         region="India", companies=["Sample OTA", "Sample Air"],
         summary="Consumer forums show a spike in complaints about refunds for cancelled flights stuck between airlines and online travel agencies, each blaming the other.",
         impact="Cash stuck for months erodes trust in OTAs; regulators are taking note of rising complaint volumes.",
         who_affected="Travelers who booked through OTAs for flights later cancelled.",
         product_idea="Refund tracker that escalates automatically to the right party and regulator",
         product_idea_detail="Users forward booking emails; the tracker knows refund rules, timelines and escalation paths, and files complaints automatically. Monetize via success fee. First feature: refund timeline tracker with reminders."),
    dict(title="Ground-handling strike threatens weekend flights across European hubs", category="industry", severity=5,
         region="Europe", companies=["Sample Handling Co", "Sample Hub Airport"],
         summary="Unions announced a 48-hour ground-handling strike at several hubs, with airlines warning of mass cancellations and baggage delays.",
         impact="Hundreds of cancellations, stranded connecting passengers and compensation liabilities for carriers.",
         who_affected="Connecting passengers through European hubs and the airlines serving them.",
         product_idea="Disruption-aware rebooking assistant for connecting passengers",
         product_idea_detail="Monitors strike notices and flight status, and pre-books protected alternatives before the queue forms. Sold to corporate travel managers. First feature: strike calendar with per-itinerary risk score."),
    dict(title="Hotel booking site exposes guest data through misconfigured cloud bucket", category="website_app", severity=5,
         region="Global", companies=["Sample Hotel Booking"],
         summary="Security researchers found an open storage bucket containing booking records, names and phone numbers of hotel guests.",
         impact="Privacy exposure for guests, regulatory penalties and phishing risk using real booking details.",
         who_affected="Guests who booked through the platform over the past year.",
         product_idea="Continuous data-exposure scanner built for travel SMEs",
         product_idea_detail="Scans cloud storage, APIs and booking engines for exposed PII and alerts in plain language. Priced per property. First feature: weekly public-bucket scan with a fix checklist."),
    dict(title="Overtourism: hill station caps daily vehicle entries, homestays report cancellations", category="gov_policy", severity=3,
         region="India", companies=["Sample District Administration"],
         summary="Local authorities introduced a daily cap on tourist vehicles and an online permit, announced days before a long weekend.",
         impact="Unprepared tourists turned back at checkpoints; homestays lose bookings and face refund disputes.",
         who_affected="Road-trippers and small homestay owners.",
         product_idea="Destination permit and capacity alerts integrated into booking flows",
         product_idea_detail="An API and app that tracks entry permits, caps and closures by destination and plugs into homestay booking engines. First feature: permit reminder for upcoming bookings."),
    dict(title="Railway ticketing site slows to a crawl during Tatkal booking window", category="website_app", severity=4,
         region="India", companies=["Sample Rail Ticketing"],
         summary="Users reported timeouts and payment failures during the daily quick-booking window, with money deducted but tickets not issued.",
         impact="Failed payments and lost confirmed seats push travelers to touts and costlier options.",
         who_affected="Daily rail travelers booking last-minute tickets.",
         product_idea="Payment-failure reconciliation assistant for ticketing platforms",
         product_idea_detail="Detects deducted-but-not-booked transactions and auto-files reversal requests with the bank and the platform. First feature: failed-payment tracker with expected refund date."),
    dict(title="Low-cost carrier cuts routes after aircraft groundings over engine issues", category="industry", severity=4,
         region="South Asia", companies=["Sample Air"],
         summary="A low-cost airline grounded part of its fleet for engine inspections and trimmed several regional routes for the season.",
         impact="Fewer seats push fares up on affected routes; travel agents must rebook group tours.",
         who_affected="Regional flyers and tour operators with group bookings.",
         product_idea="Fare and capacity shock monitor for tour operators",
         product_idea_detail="Alerts operators when capacity on their routes drops and suggests alternatives before fares spike. Monthly subscription per operator. First feature: route capacity watchlist."),
    dict(title="Loyalty programme devaluation angers frequent flyers overnight", category="traveler_pain", severity=2,
         region="Middle East", companies=["Sample Airways"],
         summary="An airline raised award prices by up to 40% with no notice, triggering backlash across frequent-flyer communities.",
         impact="Points lose value instantly; loyal customers reconsider their carrier.",
         who_affected="Frequent flyers holding large point balances.",
         product_idea="Points value tracker that warns before devaluations and suggests burns",
         product_idea_detail="Tracks award charts and community signals to warn members and recommend the best redemptions. Freemium consumer app. First feature: points value dashboard."),
    dict(title="Tourist tax introduced for short stays in a historic city centre", category="gov_policy", severity=2,
         region="Europe", companies=["Sample City Council"],
         summary="A city introduced a per-night tourist levy collected by hosts, effective next month, with new reporting duties for rentals.",
         impact="Short-let hosts need new tax collection and reporting; prices rise modestly.",
         who_affected="Short-stay hosts and budget travelers.",
         product_idea="Automated tourist-tax collection and filing for short-let hosts",
         product_idea_detail="Calculates, collects and files local tourist taxes from booking data. Priced per listing. First feature: tax calculator synced to calendars."),
    dict(title="Bus aggregator app shows phantom seats, travelers stranded at boarding points", category="traveler_pain", severity=3,
         region="India", companies=["Sample Bus App"],
         summary="Travelers report confirmed tickets on seats that did not exist on the bus, with operators denying boarding.",
         impact="Stranded travelers at night, refund disputes and safety concerns.",
         who_affected="Intercity bus travelers booking via aggregators.",
         product_idea="Operator inventory verification layer for bus aggregators",
         product_idea_detail="Real-time seat inventory sync and conductor-side verification app. Aggregators pay per booking verified. First feature: seat confirmation ping to operator."),
    dict(title="Cruise line cancels sailings after port congestion and fuel price jump", category="industry", severity=3,
         region="Global", companies=["Sample Cruises"],
         summary="A cruise operator cancelled several itineraries citing port congestion and rising fuel costs, offering credits instead of refunds.",
         impact="Travelers lose non-refundable add-ons; agents handle complex rebookings.",
         who_affected="Cruise passengers and specialist agents.",
         product_idea="Travel credit wallet that tracks expiries and converts credits to cash where allowed",
         product_idea_detail="Aggregates vouchers and credits from airlines, cruises and hotels with expiry alerts and cash-out rules. First feature: credit inbox scanner."),
]


async def main() -> None:
    await ensure_indexes()
    await db.findings.delete_many({"is_demo": True})  # demo replay only; live findings untouched
    base = utcnow()
    docs = []
    for i, d in enumerate(DEMO):
        f = Finding(**d, source_url="https://radar.pehchanthetraveller.com/demo/", source_name="Sample sweep (demo data)",
                    published_date=None, found_at=base - timedelta(hours=3 * i), is_demo=True)
        docs.append(f.model_dump())
    await db.findings.insert_many(docs)
    print(f"Seeded {len(docs)} demo findings")


if __name__ == "__main__":
    asyncio.run(main())
