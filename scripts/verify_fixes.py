import os
import sys
from playwright.sync_api import sync_playwright

sys.path.insert(0, "backend")
import app

serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_admin = serializer.dumps({
    "author_id": "8371834D",
    "author_name": "kiruba",
    "role": "admin"
})

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1400, "height": 900})
    context.add_cookies([
        {"name": "session", "value": cookie_admin, "domain": "127.0.0.1", "path": "/"}
    ])
    page = context.new_page()

    console_logs = []
    page_errors = []
    page.on("console", lambda m: console_logs.append(f"[{m.type}] {m.text}"))
    page.on("pageerror", lambda e: page_errors.append(str(e)))

    page.goto("http://127.0.0.1:5000/author.html")
    page.evaluate("""() => {
        localStorage.setItem("author_id", "8371834D");
        localStorage.setItem("author_name", "kiruba");
        localStorage.setItem("role", "admin");
    }""")
    page.goto("http://127.0.0.1:5000/author.html")
    page.wait_for_timeout(1000)

    # 1. Test Feed Section - verify "+ Issue New Feed" is REMOVED
    page.evaluate("showSection('feedSection')")
    page.wait_for_timeout(500)
    feed_issue_btn = page.query_selector(".btn-feed-issue-top")
    print("Feed '+ Issue New Feed' button present:", feed_issue_btn is not None)
    page.screenshot(path="reports/verify_feed_no_issue_btn.png")

    # 2. Test Profiles Section - verify "Export Master List" and "Issue Smart Milk Card" are REMOVED
    page.evaluate("showSection('authorProfilesSection'); switchProfilesTab('members');")
    page.wait_for_timeout(600)
    export_btn = page.query_selector(".btn-outline-subnav")
    issue_card_btn = page.query_selector(".btn-primary-subnav")
    print("Profiles 'Export Master List' button present:", export_btn is not None)
    print("Profiles 'Issue Smart Milk Card' button present:", issue_card_btn is not None)
    page.screenshot(path="reports/verify_profiles_members_clean.png")

    # 3. Test Cattle Register tab
    page.click("#btnProfilesCattle")
    page.wait_for_timeout(1000)
    cattle_cards = page.query_selector_all(".animal-card")
    print(f"Cattle cards rendered: {len(cattle_cards)}")
    page.screenshot(path="reports/verify_profiles_cattle_register.png")

    # 4. Test Update Requests / KYC tab
    page.click("#btnProfilesRequests")
    page.wait_for_timeout(1000)
    req_rows = page.query_selector_all("#authorRequestsTable tr")
    kyc_rows = page.query_selector_all("#adminKycRequestsTable tr")
    print(f"Requests rows: {len(req_rows)}, KYC rows: {len(kyc_rows)}")
    page.screenshot(path="reports/verify_profiles_update_requests.png")

    browser.close()

print("Page errors (should be empty):", page_errors)
