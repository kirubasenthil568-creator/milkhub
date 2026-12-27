# scripts/verify_feed_record_tab.py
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
screenshot_tab = os.path.join(artifact_dir, "feed_record_tab_opened_verified.png")
screenshot_export = os.path.join(artifact_dir, "feed_record_export_modal_verified.png")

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

    # Show Feed section
    page.evaluate("if (typeof showSection === 'function') showSection('feed');")
    page.wait_for_timeout(1000)

    # 1. Verify existence of the Record tab button
    btn_record = page.locator("#btnFeedRecord")
    assert btn_record.is_visible(), "Record tab button (#btnFeedRecord) should be visible in Tab Switcher"
    print("Record tab button is visible beside Upload Feed Excel!")

    # Check button text and siblings
    tabs_text = page.locator("#btnFeedRecord").locator("..").inner_text()
    print("All Tab Switcher Buttons:\n", tabs_text)
    assert "Record" in tabs_text, "Record tab should be listed in tab switcher"

    # 2. Click the Record tab button
    btn_record.click()
    page.wait_for_timeout(1000)

    # Verify that feedRecordCard is visible
    record_card = page.locator("#feedRecordCard")
    assert record_card.is_visible(), "feedRecordCard should be visible after clicking Record tab"
    print("feedRecordCard is successfully displayed!")

    # Verify Accounting & Compliance Export card inside Record tab
    export_title = page.locator("#feedRecordCard .erp-card-title:has-text('Accounting & Compliance Export')")
    assert export_title.is_visible(), "Accounting & Compliance Export card should be inside Record tab"
    print("Accounting & Compliance Export card verified inside Record tab!")

    # Verify dates are auto-filled
    from_date = page.locator("#exportFromDate").input_value()
    to_date = page.locator("#exportToDate").input_value()
    print(f"Auto-filled dates: From {from_date} To {to_date}")
    assert from_date and to_date, "Dates should be auto-filled"

    # Verify Feed & Sales Records table inside Record tab
    rec_table = page.locator("#feedRecordHistoryTable")
    assert rec_table.is_visible(), "Feed & Sales Records table should be visible"
    print("Feed & Sales Records table is visible!")

    page.screenshot(path=screenshot_tab)
    print(f"Saved screenshot: {screenshot_tab}")

    # 3. Click the Export button inside the Accounting card
    export_btn = page.locator("#feedRecordCard button:has-text('Export')")
    export_btn.click()
    page.wait_for_timeout(500)

    # Verify Universal Export modal opens for accounting
    modal = page.locator("#universalExportModal")
    assert modal.is_visible(), "Universal Export modal should open"
    modal_text = modal.inner_text()
    print("Modal text snippet:\n", modal_text[:200])
    assert "Zoho Books" in modal_text or "Tally ERP" in modal_text, "Accounting export options should be in modal"

    page.screenshot(path=screenshot_export)
    print(f"Saved screenshot: {screenshot_export}")

    browser.close()
    print("ALL VERIFICATIONS PASSED SUCCESSFULLY!")
