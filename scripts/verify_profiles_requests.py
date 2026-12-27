import os
import sys
from playwright.sync_api import sync_playwright

sys.path.insert(0, "backend")
import app

serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_admin = serializer.dumps({
    "author_id": "4FE3E10A",
    "author_name": "kiruba",
    "role": "admin",
    "_fresh": True
})

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1400, "height": 900})
    context.add_cookies([
        {"name": "session", "value": cookie_admin, "domain": "127.0.0.1", "path": "/"}
    ])
    context.add_init_script("""
        (() => {
            localStorage.setItem('author_id', '4FE3E10A');
            localStorage.setItem('author_name', 'kiruba');
            localStorage.setItem('role', 'admin');
        })();
    """)
    page = context.new_page()

    page.goto("http://127.0.0.1:5000/author.html")
    page.wait_for_timeout(1500)
    print("Current URL:", page.url)

    # Show Member & Cattle Profiles section
    page.evaluate("""() => {
        showSection('authorProfilesSection');
    }""")
    page.wait_for_timeout(500)

    # Click Update Requests / KYC subnav pill
    page.click("#btnProfilesRequests")
    page.wait_for_timeout(1000)

    # Verify authorRequestsTable does NOT exist
    has_member_req_table = page.evaluate("() => !!document.getElementById('authorRequestsTable')")
    print(f"Has authorRequestsTable (should be False): {has_member_req_table}")

    # Verify adminKycRequestsTable exists
    has_kyc_table = page.evaluate("() => !!document.getElementById('adminKycRequestsTable')")
    print(f"Has adminKycRequestsTable (should be True): {has_kyc_table}")

    kyc_row_count = page.evaluate("() => document.querySelectorAll('#adminKycRequestsTable tr').length")
    print(f"adminKycRequestsTable row count: {kyc_row_count}")

    # Take screenshot
    os.makedirs("reports", exist_ok=True)
    screenshot_path = "reports/verify_no_member_requests_card.png"
    page.screenshot(path=screenshot_path)
    print(f"Screenshot saved to {screenshot_path}")

    artifact_path = r"C:\Users\kirub\.gemini\antigravity\brain\697f2d09-1bc5-4cfb-abad-f6f2b535690e\verify_no_member_requests_card.png"
    page.screenshot(path=artifact_path)
    print(f"Artifact screenshot saved to {artifact_path}")

    browser.close()
