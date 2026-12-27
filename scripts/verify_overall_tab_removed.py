# scripts/verify_overall_tab_removed.py
import os
import sys
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, "backend")
import app

serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_val = serializer.dumps({"author_id": "8371834D", "author_name": "kiruba", "role": "admin"})
base_url = "http://127.0.0.1:5000"

artifact_dir = r"C:\Users\kirub\.gemini\antigravity\brain\4f2ac092-1ae9-4955-8005-a7aac9a37e79"
os.makedirs(artifact_dir, exist_ok=True)
screenshot_path = os.path.join(artifact_dir, "redundant_overall_report_tab_removed_verified.png")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1400, "height": 950})
    context.add_cookies([
        {
            "name": "session",
            "value": cookie_val,
            "domain": "127.0.0.1",
            "path": "/",
        }
    ])
    page = context.new_page()

    page.goto(f"{base_url}/index.html")
    page.evaluate("""() => {
        localStorage.clear();
        localStorage.setItem("author_id", "8371834D");
        localStorage.setItem("author_name", "kiruba");
        localStorage.setItem("milk_center_name", "Kiruba Dairy Collection Center");
        localStorage.setItem("role", "admin");
    }""")

    page.goto(f"{base_url}/author.html")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1000)

    # Show Member Account & Payout Portal
    page.evaluate("""() => {
        if (typeof showSection === 'function') {
            showSection('authorPassbookSection');
        }
        if (typeof initAuthorPassbook === 'function') {
            initAuthorPassbook();
        }
    }""")
    page.wait_for_timeout(1000)

    # 1. Verify that the lower tab button #tabBtnOverallReport is GONE
    lower_overall_btn = page.locator("#tabBtnOverallReport")
    assert lower_overall_btn.count() == 0, "#tabBtnOverallReport should be completely removed from DOM"
    print("Verified: Lower tab button #tabBtnOverallReport is removed from portal-tabs-nav!")

    # Verify the remaining tabs in .portal-tabs-nav
    tabs_text = page.locator(".portal-tabs-nav").inner_text()
    print("Remaining portal tabs:\n", tabs_text)
    assert "Payout" in tabs_text
    assert "Member Report" in tabs_text
    assert "Payday Settlement" in tabs_text
    assert "Member Requests" in tabs_text
    assert "Overall Report" not in tabs_text, "Overall Report should not be in portal-tabs-nav"

    # 2. Verify that top action button #btnAuthorOverallReportTop remains visible beside Download PDF
    top_overall_btn = page.locator("#btnAuthorOverallReportTop")
    assert top_overall_btn.is_visible(), "Top Overall Report button near Download PDF should remain visible"
    print("Verified: Top Overall Report button near Download PDF is active and visible!")

    # 3. Click top Overall Report button and verify it displays overall report table
    top_overall_btn.click()
    page.wait_for_timeout(1000)

    ov_tab = page.locator("#portalTabOverallReport")
    assert ov_tab.is_visible(), "Center-wide Overall Report table should open upon clicking top button"
    print("Verified: Center-wide Overall Report opens successfully from top button!")

    # 4. Click Payout tab to verify switching back works cleanly
    page.locator("#tabBtnPassbookLedger").click()
    page.wait_for_timeout(500)
    assert page.locator("#portalTabLedger").is_visible(), "Payout tab should open"

    page.screenshot(path=screenshot_path)
    print(f"Saved screenshot: {screenshot_path}")

    browser.close()
    print("ALL CHECKS PASSED SUCCESSFULLY!")
