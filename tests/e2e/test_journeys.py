"""The main journeys in a real browser (F12.2): a visitor, a subscriber and an editor. Free: no AI call, no email
sent, no outside site opened."""

import time

import httpx
from playwright.sync_api import Page, expect

from conftest import API_URL, DB, follow_link, new_email


def wait_until(check, timeout: float = 10.0, what: str = "the change"):
    """Poll the database until `check()` is truthy; returns its value."""
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        value = check()
        if value:
            return value
        time.sleep(0.2)
    raise AssertionError(f"timed out waiting for {what}")


# ---------- F12.2a: a visitor ----------

def test_visitor_browses_filters_opens_a_finding_and_its_source(page: Page, findings):
    outage = findings("outage", demo=True)
    other = findings("industry", demo=True)

    page.goto("/")
    expect(page.get_by_test_id("hero-title")).to_be_visible()
    page.get_by_test_id("hero-try-demo-button").click()
    page.wait_for_url("**/demo**")

    page.get_by_test_id("filter-search-input").fill(findings.tag)
    expect(page.get_by_test_id(f"finding-card-{outage.id}")).to_be_visible()
    expect(page.get_by_test_id(f"finding-card-{other.id}")).to_be_visible()
    page.get_by_test_id("filter-category-outage").click()
    expect(page.get_by_test_id(f"finding-card-{other.id}")).to_have_count(0)
    expect(page.get_by_test_id(f"finding-card-{outage.id}")).to_be_visible()

    page.get_by_test_id(f"finding-card-{outage.id}").get_by_test_id("finding-card-title").click()
    page.wait_for_url(f"**/demo/finding/{outage.id}")
    expect(page.get_by_test_id("finding-title")).to_have_text(outage.title)

    source = page.get_by_test_id("finding-source-link")
    expect(source).to_have_attribute("href", outage.source_url)
    expect(source).to_have_attribute("target", "_blank")
    with page.context.expect_page() as opened:
        source.click()
    tab = opened.value
    tab.wait_for_load_state()
    assert tab.url == outage.source_url
    expect(tab.locator("h1")).to_have_text("Source")


# ---------- F12.2b: a subscriber ----------

def test_subscriber_signs_up_consents_sets_preferences_unsubscribes_and_deletes(page: Page, people):
    email = new_email("subscriber")
    people.append(email)

    # sign up: the form asks for a link by email; the test then follows the link the email would carry
    page.goto("/sign-up")
    page.get_by_test_id("auth-email-input").fill(email)
    page.get_by_test_id("auth-submit-button").click()
    expect(page.get_by_test_id("auth-check-email")).to_be_visible()
    follow_link(page, email)

    # consent: asked on the first screen, unticked until the person ticks it
    prompt = page.get_by_test_id("email-consent-prompt")
    expect(prompt).to_be_visible()
    page.get_by_test_id("email-consent-checkbox").click()
    page.get_by_test_id("email-consent-save-button").click()
    expect(prompt).to_be_hidden()
    user = wait_until(lambda: DB.users.find_one({"email": email, "email_consent.given": True}), what="consent")
    assert user["email_consent"]["source"] == "first screen" and user["prefs"]["email_on"] is True

    # preferences: drop one category and one market
    page.goto("/account")
    expect(page.get_by_test_id("account-email")).to_contain_text(email)
    assert "industry" in user["prefs"]["categories"] and "India" in user["prefs"]["markets"]
    page.get_by_test_id("account-category-industry").click()
    page.get_by_test_id("account-market-India").click()
    page.get_by_test_id("account-save-prefs-button").click()
    prefs = wait_until(lambda: (lambda p: p if "industry" not in p["categories"] else None)(
        DB.users.find_one({"email": email})["prefs"]), what="the saved preferences")
    assert "India" not in prefs["markets"] and "outage" in prefs["categories"] and prefs["email_on"] is True

    # unsubscribe from the link in an email: no sign-in needed
    page.goto(f"/unsubscribe?token={user['unsub_token']}")
    expect(page.get_by_test_id("unsubscribe-status")).to_have_text("You're unsubscribed")
    user = wait_until(lambda: DB.users.find_one({"email": email, "email_consent.given": False}), what="the withdrawal")
    assert user["email_consent"]["source"] == "unsubscribe link"

    # delete the account: the person types their email to confirm
    page.goto("/account")
    page.get_by_test_id("account-delete-button").click()
    page.get_by_test_id("account-delete-confirm-input").fill(email)
    page.get_by_test_id("account-delete-confirm-button").click()
    page.wait_for_url("**/?deleted=1")
    wait_until(lambda: DB.users.find_one({"email": email}) is None, what="the account to be deleted")
    assert httpx.get(f"{API_URL}/me", cookies={c["name"]: c["value"] for c in page.context.cookies()}).status_code == 401


# ---------- F12.2c: an editor (and F12.4b: a bad finding is down within five minutes) ----------

def _open(page: Page, tab: str, finding_id: str) -> None:
    page.get_by_test_id(f"review-tab-{tab}").click()
    page.get_by_test_id(f"review-item-{finding_id}").click()
    expect(page.get_by_test_id("review-detail")).to_be_visible()


def test_editor_approves_edits_and_withdraws_a_finding(page: Page, editor, findings):
    f = findings("outage", status="pending")
    public = f"{API_URL}/findings/{f.id}"
    assert httpx.get(public).status_code == 404  # pending: not public

    page.goto("/admin/review")
    _open(page, "pending", f.id)
    page.get_by_test_id("review-approve-button").click()
    page.get_by_test_id("review-reason-confirm").click()  # a note is optional when approving
    wait_until(lambda: DB.findings.find_one({"id": f.id, "status": "published"}), what="approval")
    assert httpx.get(public).status_code == 200

    # edit a public finding: it needs a reason and a public correction note
    _open(page, "published", f.id)
    new_title = f"{findings.tag} outage card payments declined for two days"
    page.get_by_test_id("review-edit-title").fill(new_title)
    page.get_by_test_id("review-edit-reason").fill("The source says two days")
    page.get_by_test_id("review-edit-correction").fill("The title said one day; the source says two days.")
    # a key date needs what happens on it: with the date alone, saving waits
    page.get_by_test_id("review-edit-key-date").fill("2027-01-18")
    expect(page.get_by_test_id("review-edit-key-date-hint")).to_be_visible()
    expect(page.get_by_test_id("review-edit-save")).to_be_disabled()
    page.get_by_test_id("review-edit-key-date-label").select_option("takes_effect")
    page.get_by_test_id("review-edit-save").click()
    doc = wait_until(lambda: DB.findings.find_one({"id": f.id, "title": new_title}), what="the edit")
    assert doc["correction_note"] == "The title said one day; the source says two days."
    assert (doc["key_date"], doc["key_date_label"]) == ("2027-01-18", "takes_effect")
    shown = httpx.get(public).json()
    assert (shown["title"], shown["key_date"], shown["key_date_label"]) == (new_title, "2027-01-18", "takes_effect")

    # withdraw it: timed from opening the review page to the finding leaving the public site
    started = time.monotonic()
    page.goto("/admin/review")
    _open(page, "published", f.id)
    page.get_by_test_id("review-withdraw-button").click()
    page.get_by_test_id("review-reason-input").fill("The source retracted the story")
    page.get_by_test_id("review-reason-confirm").click()
    wait_until(lambda: DB.findings.find_one({"id": f.id, "status": "withdrawn"}), what="the withdrawal")
    assert httpx.get(public).status_code == 404
    took = time.monotonic() - started
    print(f"\nwithdrawn and off the public site {took:.1f} seconds after opening the review page")
    assert took < 300, f"withdrawing took {took:.0f} seconds"

    actions = [r["action"] for r in DB.finding_reviews.find({"finding_id": f.id}).sort("at", 1)]
    assert actions == ["approve", "edit", "withdraw"], actions


def test_editor_approves_the_safe_findings_together(page: Page, editor, findings):
    safe = [findings("outage", status="pending") for _ in range(2)]
    unsure = findings("outage", status="pending")
    DB.findings.update_many({"id": {"$in": [f.id for f in safe]}}, {"$set": {"source_review": {
        "verdict": "safe", "note": "Matches", "at": safe[0].found_at}}})
    others = [d["id"] for d in DB.findings.find({"is_demo": False, "status": "pending", "source_review.verdict": "safe",
                                                 "id": {"$nin": [f.id for f in safe]}})]
    assert not others, "another test left a safe pending finding"

    page.goto("/admin/review")
    page.get_by_test_id("review-select-all").click()
    page.get_by_test_id("review-bulk-approve").click()
    expect(page.get_by_test_id("review-bulk-warning")).to_contain_text(unsure.title)  # not marked safe: say so
    page.keyboard.press("Escape")
    page.get_by_test_id("review-select-safe").click()
    page.get_by_test_id("review-bulk-approve").click()
    expect(page.get_by_test_id("review-bulk-warning")).to_have_count(0)
    page.get_by_test_id("review-bulk-confirm").click()
    wait_until(lambda: DB.findings.count_documents({"id": {"$in": [f.id for f in safe]}, "status": "published"}) == 2,
               what="both to be published")
    assert DB.findings.find_one({"id": unsure.id})["status"] == "pending"


# ---------- F13: an editor links two findings; readers see the problem was seen before ----------

def test_editor_links_findings_and_readers_see_the_problem_history(page: Page, editor, findings):
    from datetime import datetime, timedelta, timezone

    words = "UPI payments failing while money is debited"
    earlier = findings("outage", title=f"{findings.tag} {words} at a wallet", market="India",
                       found_at=datetime.now(timezone.utc) - timedelta(days=5))
    later = findings("outage", title=f"{findings.tag} {words} at a bank app", market="UK")
    problem = f"UPI failures {findings.tag}"

    page.goto("/admin/review")
    _open(page, "published", later.id)
    page.get_by_test_id("review-group-reason").fill("Same failure at another firm")
    page.get_by_test_id("review-group-name-input").fill(problem)
    page.get_by_test_id(f"review-group-link-{earlier.id}").click()
    expect(page.get_by_test_id("review-group-name")).to_have_text(problem)
    expect(page.get_by_test_id(f"review-group-member-{earlier.id}")).to_be_visible()
    group_id = wait_until(lambda: DB.findings.find_one({"id": later.id})["group_id"], what="the link")
    assert DB.findings.find_one({"id": earlier.id})["group_id"] == group_id

    page.goto(f"/finding/{later.id}")
    expect(page.get_by_test_id("finding-seen-before")).to_be_visible()
    expect(page.get_by_test_id("finding-seen-before-problem")).to_have_text(problem)
    expect(page.get_by_test_id("finding-seen-before-markets")).to_have_text("India, UK")
    page.get_by_test_id(f"finding-seen-before-item-{earlier.id}").click()
    page.wait_for_url(f"**/finding/{earlier.id}")
    expect(page.get_by_test_id("finding-title")).to_have_text(earlier.title)
    expect(page.get_by_test_id("finding-seen-before")).to_contain_text("Seen again since")

    page.goto("/trends")
    row = page.get_by_test_id(f"trends-repeated-{group_id}")
    expect(row).to_contain_text(problem)
    expect(row).to_contain_text("seen 2 times")


# ---------- F14: a reader turns a finding into a PRD draft ----------

def test_reader_downloads_and_copies_a_prd_draft(page: Page, findings, tmp_path):
    import json

    f = findings("regulation", product_idea=f"{findings.tag} Fee disclosure checker",
                 key_date="2027-04-01", key_date_label="takes_effect", buyer="Compliance teams at card issuers")
    sent = []
    page.on("request", lambda r: sent.append(json.loads(r.post_data or "{}")) if r.url.endswith("/api/events") else None)
    page.context.grant_permissions(["clipboard-read", "clipboard-write"])

    page.goto(f"/finding/{f.id}")
    expect(page.get_by_test_id("finding-prd")).to_contain_text("Assumption")
    with page.expect_download() as info:
        page.get_by_test_id("finding-prd-download").click()
    download = info.value
    assert download.suggested_filename == f"prd-draft-{findings.tag}-fee-disclosure-checker.md"
    saved = tmp_path / download.suggested_filename
    download.save_as(saved)
    markdown = saved.read_text(encoding="utf-8")
    assert markdown.startswith(f"# PRD draft: {findings.tag} Fee disclosure checker\n")
    assert f"/finding/{f.id})" in markdown and f"([source]({f.source_url}))" in markdown
    assert "- Who might pay: Compliance teams at card issuers. **Assumption:**" in markdown
    assert "What has to be ready before 2027-04-01 (takes effect)?" in markdown

    page.get_by_test_id("finding-prd-copy").click()
    expect(page.get_by_text("PRD draft copied as Markdown")).to_be_visible()
    # the Windows clipboard gives text back with \r\n line ends; the content is what matters
    assert page.evaluate("navigator.clipboard.readText()").replace("\r\n", "\n") == markdown
    wait_until(lambda: len([e for e in sent if e.get("name") == "prd_exported"]) == 2 or None, what="two events")
    assert all(e.get("finding_id") == f.id for e in sent if e.get("name") == "prd_exported")


# ---------- F15: a reader saves findings and sets an alert ----------

def test_reader_saves_a_finding_and_turns_an_alert_on_and_off(page: Page, people, findings):
    f = findings("outage")
    email = new_email("reader")
    people.append(email)
    follow_link(page, email)
    uid = DB.users.find_one({"email": email})["user_id"]

    # save from the finding page, find it on the saved page, open it, then remove it
    page.goto(f"/finding/{f.id}")
    save = page.get_by_test_id("finding-save-button")
    save.click()
    expect(save).to_have_attribute("aria-pressed", "true")
    wait_until(lambda: DB.saved_findings.find_one({"user_id": uid, "finding_id": f.id}), what="the save")
    page.goto("/saved")
    expect(page.get_by_test_id(f"saved-item-{f.id}")).to_contain_text(f.title)
    page.get_by_test_id(f"saved-link-{f.id}").click()
    page.wait_for_url(f"**/finding/{f.id}")
    expect(page.get_by_test_id("finding-save-button")).to_have_attribute("aria-pressed", "true")
    page.goto("/saved")
    page.get_by_test_id(f"saved-remove-{f.id}").click()
    expect(page.get_by_test_id("saved-empty")).to_be_visible()
    wait_until(lambda: DB.saved_findings.count_documents({"user_id": uid}) == 0 or None, what="the removal")

    # save a view of the board, turn its alert on, then use the off switch
    page.goto(f"/live?q={findings.tag}")
    page.get_by_test_id("saved-view-name-input").fill("Tagged outages")
    page.get_by_test_id("saved-view-save-button").click()
    view = wait_until(lambda: DB.saved_views.find_one({"user_id": uid, "name": "Tagged outages"}), what="the view")
    assert view["alert"] is False and view["filters"]["q"] == findings.tag
    bell = page.get_by_test_id(f"saved-view-alert-{view['id']}")
    bell.click()
    expect(bell).to_have_attribute("aria-pressed", "true")
    wait_until(lambda: DB.saved_views.find_one({"id": view["id"], "alert": True}), what="the alert")
    # this new account hasn't agreed to the daily email, so the panel says alerts can't arrive yet
    expect(page.get_by_test_id("saved-views-email-off")).to_be_visible()
    page.get_by_test_id("saved-views-alerts-off").click()
    expect(bell).to_have_attribute("aria-pressed", "false")
    wait_until(lambda: DB.saved_views.find_one({"id": view["id"], "alert": False}), what="the off switch")
    expect(page.get_by_test_id("saved-views-email-off")).to_be_hidden()
