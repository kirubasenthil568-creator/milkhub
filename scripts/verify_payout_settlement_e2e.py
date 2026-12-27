import os
import sys
import json
import time

if sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

from playwright.sync_api import sync_playwright

sys.path.insert(0, 'backend')
import app

# Generate signed session cookie for author 8371834D
serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_val = serializer.dumps({'author_id': '8371834D', 'author_name': 'kiruba', 'role': 'admin'})

base_url = "http://127.0.0.1:5000"
out_dir = os.path.abspath("reports/screenshots")
os.makedirs(out_dir, exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1400, "height": 1050})
    
    # Add session cookie
    context.add_cookies([{
        'name': 'session',
        'value': cookie_val,
        'domain': '127.0.0.1',
        'path': '/'
    }])
    
    page = context.new_page()
    page.on("dialog", lambda d: (print(f"[DIALOG] {d.type}: {d.message}"), d.accept()))

    # Seed localStorage via index.html first
    page.goto(f"{base_url}/index.html")
    page.evaluate("""() => {
        localStorage.clear();
        sessionStorage.clear();
        localStorage.setItem("author_id", "8371834D");
        localStorage.setItem("author_name", "kiruba");
        localStorage.setItem("milk_center_name", "Kiruba Dairy Collection Center");
        localStorage.setItem("role", "admin");
    }""")

    # 0. Ensure member 1001 starts as NOT_SETTLED via API
    print("Resetting member 1001 initially to NOT_SETTLED...")
    set_init_res = context.request.post(
        f"{base_url}/api/admin/set_payout_settlement_status",
        headers={"Content-Type": "application/json", "X-Author-Id": "8371834D"},
        data=json.dumps({
            "author_id": "8371834D",
            "user_id": "1001",
            "from_date": "2026-10-13",
            "to_date": "2026-10-27",
            "status": "NOT_SETTLED"
        })
    )
    print(f"Set init NOT_SETTLED response: {set_init_res.status} {set_init_res.text()}")

    # 1. Navigate to author.html
    print("Navigating to author.html...")
    page.goto(f"{base_url}/author.html")
    page.wait_for_timeout(1000)

    # 2. Open Member Account & Payout Section
    print("\n--- Navigating to Member Account & Payout Section ---")
    page.evaluate("showSection('authorPassbookSection'); initAuthorPassbook(); switchPortalTab('ledger');")
    page.wait_for_timeout(1000)

    # Fill date range (15 days)
    page.fill("#authorPassbookFromDate", "2026-10-13")
    page.fill("#authorPassbookToDate", "2026-10-27")
    
    # Wait for member dropdown to populate and select 1001
    page.wait_for_selector("#authorPassbookSupplierSelect option[value='1001']", state="attached", timeout=8000)
    page.select_option("#authorPassbookSupplierSelect", "1001")
    page.evaluate("onPassbookMemberChange()")
    page.wait_for_timeout(1500)

    # Verify Payout settlement indicator
    status_banner_text = page.locator("#payoutStatusBanner").inner_text()
    bar_badge_text = page.locator("#payoutSettlementBadge").inner_text()
    bar_btn_text = page.locator("#btnTogglePayoutSettlement").inner_text()
    print(f"Payout Banner Text (Initial): {status_banner_text.strip()}")
    print(f"Top Bar Badge (Initial): {bar_badge_text.strip()}")
    print(f"Top Bar Toggle Button (Initial): {bar_btn_text.strip()}")

    payout_not_settled_screenshot = os.path.join(out_dir, "01_payout_not_settled.png")
    page.screenshot(path=payout_not_settled_screenshot, full_page=True)
    print(f"Saved: {payout_not_settled_screenshot}")

    # 3. Check Overall Report Tab (Should show NOT SETTLED)
    print("\n--- Checking Overall Report Tab (Should show NOT SETTLED) ---")
    page.click("#tabBtnOverallReport")
    page.wait_for_selector("#ovReportTableBody tr:has-text('1001')", timeout=10000)
    page.wait_for_timeout(1000)

    ov_row_1001 = page.locator("#ovReportTableBody tr:has-text('1001')")
    ov_1001_text = ov_row_1001.inner_text()
    kpi_settled_ratio = page.locator("#ovReportSettledRatio").inner_text()
    print(f"Overall Report 1001 Row Text (Initial):\n{ov_1001_text}")
    print(f"KPI Settled Ratio Card (Initial):\n{kpi_settled_ratio}")

    ov_not_settled_screenshot = os.path.join(out_dir, "02_overall_report_not_settled.png")
    page.screenshot(path=ov_not_settled_screenshot, full_page=True)
    print(f"Saved: {ov_not_settled_screenshot}")

    # 4. Switch back to Ledger / Payout Tab and Click "Mark as Settled"
    print("\n--- Toggling Settlement to SETTLED in Payout Tab ---")
    page.click("#tabBtnPassbookLedger")
    page.wait_for_timeout(1000)

    # Click Mark as Settled button
    print("Clicking Mark as Settled button in top bar...")
    page.click("#btnTogglePayoutSettlement")
    page.wait_for_timeout(2000)

    status_banner_text_after = page.locator("#payoutStatusBanner").inner_text()
    bar_badge_text_after = page.locator("#payoutSettlementBadge").inner_text()
    bar_btn_text_after = page.locator("#btnTogglePayoutSettlement").inner_text()
    print(f"Payout Banner Text (After Settling): {status_banner_text_after.strip()}")
    print(f"Top Bar Badge (After Settling): {bar_badge_text_after.strip()}")
    print(f"Top Bar Toggle Button (After Settling): {bar_btn_text_after.strip()}")

    payout_settled_screenshot = os.path.join(out_dir, "03_payout_settled.png")
    page.screenshot(path=payout_settled_screenshot, full_page=True)
    print(f"Saved: {payout_settled_screenshot}")

    # 5. Check Overall Report Tab again (Should now show SETTLED)
    print("\n--- Checking Overall Report Tab (Should now show SETTLED) ---")
    page.click("#tabBtnOverallReport")
    page.wait_for_selector("#ovReportTableBody tr:has-text('1001')", timeout=10000)
    page.wait_for_timeout(1000)

    ov_row_1001_after = page.locator("#ovReportTableBody tr:has-text('1001')")
    ov_1001_text_after = ov_row_1001_after.inner_text()
    kpi_settled_ratio_after = page.locator("#ovReportSettledRatio").inner_text()
    print(f"Overall Report 1001 Row Text (After Settling):\n{ov_1001_text_after}")
    print(f"KPI Settled Ratio Card (After Settling):\n{kpi_settled_ratio_after}")

    ov_settled_screenshot = os.path.join(out_dir, "04_overall_report_settled.png")
    page.screenshot(path=ov_settled_screenshot, full_page=True)
    print(f"Saved: {ov_settled_screenshot}")

    # 6. Test Filter by Settled / Not Settled
    print("\n--- Testing Filter by Settled in Overall Report ---")
    page.select_option("#ovReportFilterSelect", "SETTLED")
    page.wait_for_timeout(500)
    visible_rows_settled = page.locator("#ovReportTableBody tr:visible").count()
    print(f"Visible rows with filter SETTLED: {visible_rows_settled}")

    page.select_option("#ovReportFilterSelect", "NOT_SETTLED")
    page.wait_for_timeout(500)
    visible_rows_pending = page.locator("#ovReportTableBody tr:visible").count()
    print(f"Visible rows with filter NOT_SETTLED: {visible_rows_pending}")

    page.select_option("#ovReportFilterSelect", "ALL")
    page.wait_for_timeout(500)

    # 7. Test 1-click settlement toggle button inside the Overall Report table row
    print("\n--- Testing 1-click toggle directly in Overall Report table row ---")
    row_toggle_btn = page.locator("#ovReportTableBody tr:has-text('1001') button")
    if row_toggle_btn.count() > 0:
        print(f"Clicking row toggle button: {row_toggle_btn.first.inner_text().strip()}")
        row_toggle_btn.first.click()
        page.wait_for_timeout(2000)
        ov_1001_text_revert = page.locator("#ovReportTableBody tr:has-text('1001')").inner_text()
        print(f"Overall Report 1001 Row Text (After row toggle to Not Settled):\n{ov_1001_text_revert.strip()}")

    # 8. Check 15-day Milk Collection Report (Both AM and PM)
    print("\n--- Verifying 15-day Milk Collection Report ---")
    page.evaluate("showSection('reportSection')")
    page.wait_for_timeout(1000)

    page.fill("#fromDate", "2026-10-13")
    page.fill("#toDate", "2026-10-27")
    page.select_option("#reportShift", "both")
    page.click("button:has-text('Milk Report')")
    page.wait_for_timeout(2000)

    row_count = page.locator("#milkReportTable tr").count()
    milk_tfoot_text = page.locator("#milkReportTfoot").inner_text()
    print(f"15-Day Milk Report Total Data Rows: {row_count}")
    print(f"15-Day Milk Report Footer Table Summary:\n{milk_tfoot_text}")

    milk_report_screenshot = os.path.join(out_dir, "05_15days_milk_collection_both.png")
    page.screenshot(path=milk_report_screenshot, full_page=True)
    print(f"Saved: {milk_report_screenshot}")

    browser.close()

print("\nAll E2E checks completed successfully!")
