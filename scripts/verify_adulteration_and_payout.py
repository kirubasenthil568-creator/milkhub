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
    context.add_cookies([{'name': 'session', 'value': cookie_val, 'domain': '127.0.0.1', 'path': '/'}])
    page = context.new_page()

    page.on("dialog", lambda d: (print(f"[DIALOG] {d.type}: {d.message}"), d.accept()))
    page.on("pageerror", lambda err: print(f"[PAGEERROR] {err}"))

    # Seed localStorage on index first
    page.goto(f"{base_url}/index.html")
    page.evaluate("""() => {
        localStorage.clear();
        sessionStorage.clear();
        localStorage.setItem("author_id", "8371834D");
        localStorage.setItem("author_name", "kiruba");
        localStorage.setItem("milk_center_name", "Kiruba Dairy Collection Center");
        localStorage.setItem("role", "admin");
    }""")

    page.goto(f"{base_url}/author.html")
    page.wait_for_timeout(1000)

    # ==============================================================
    # 1. VERIFY AMCU DIRECT ENTRY: NO ARROWS, SHORTFORMS N, P, AM, PM
    # ==============================================================
    print("\n--- Verifying AMCU Direct Entry ---")
    page.evaluate("showSection('amcu')")
    page.wait_for_timeout(1000)

    # Check shift options
    shift_options = page.eval_on_selector_all("#amcuShift option", "opts => opts.map(o => ({ value: o.value, text: o.text, selected: o.selected }))")
    print("AMCU Shift Options:", shift_options)

    # Check adulteration options
    urea_options = page.eval_on_selector_all("#amcuUrea option", "opts => opts.map(o => ({ value: o.value, text: o.text, selected: o.selected }))")
    starch_options = page.eval_on_selector_all("#amcuStarch option", "opts => opts.map(o => ({ value: o.value, text: o.text, selected: o.selected }))")
    detergent_options = page.eval_on_selector_all("#amcuDetergent option", "opts => opts.map(o => ({ value: o.value, text: o.text, selected: o.selected }))")
    print("Urea Options:", urea_options)
    print("Starch Options:", starch_options)
    print("Detergent Options:", detergent_options)

    # Check Added Water input
    water_val = page.locator("#amcuWater").input_value()
    print("Added Water Initial Value:", water_val)

    # Capture close-up screenshot of Adulteration Tests Row
    adulteration_row = page.locator("tr.quality-row")
    row_screenshot = os.path.join(out_dir, "06_adulteration_row_clean.png")
    adulteration_row.screenshot(path=row_screenshot)
    print(f"Saved Adulteration Row Screenshot: {row_screenshot}")

    # Capture whole AMCU Entry Table
    amcu_screenshot = os.path.join(out_dir, "07_amcu_direct_entry_clean.png")
    page.screenshot(path=amcu_screenshot, full_page=False)
    print(f"Saved AMCU Full Screenshot: {amcu_screenshot}")

    # ==============================================================
    # 2. VERIFY PAYOUT SETTLEMENT TOGGLE & OVERALL REPORT REFLECTION
    # ==============================================================
    print("\n--- Verifying Payout Portal Settlement Status ---")
    page.evaluate("showSection('authorPassbookSection'); initAuthorPassbook(); switchPortalTab('ledger');")
    page.wait_for_timeout(1000)

    page.fill("#authorPassbookFromDate", "2026-10-13")
    page.fill("#authorPassbookToDate", "2026-10-27")
    
    page.wait_for_selector("#authorPassbookSupplierSelect option[value='1001']", state="attached")
    page.select_option("#authorPassbookSupplierSelect", "1001")
    page.evaluate("onPassbookMemberChange()")
    page.wait_for_timeout(1500)

    # Initial state (Not Settled)
    p_badge_text = page.locator("#payoutSettlementBadge").inner_text()
    p_banner_text = page.locator("#payoutStatusBannerBadge").inner_text()
    print(f"Payout Top Bar Badge (Initial): {p_badge_text.strip()}")
    print(f"Payout Banner Badge (Initial): {p_banner_text.strip()}")

    # Check Overall Report Tab
    page.click("#tabBtnOverallReport")
    page.wait_for_selector("#ovReportTableBody tr:has-text('1001')", timeout=10000)
    page.wait_for_timeout(800)

    ov_1001_initial = page.locator("#ovReportTableBody tr:has-text('1001')").inner_text()
    kpi_ratio_initial = page.locator("#ovReportSettledRatio").inner_text()
    print(f"Overall Report 1001 Row (Initial):\n{ov_1001_initial.strip()}")
    print(f"Overall Report Ratio (Initial): {kpi_ratio_initial.strip()}")

    # Settle Member 1001 via setMemberSettlementStatus or 1-click button
    print("\nToggling Member 1001 to SETTLED via API / JS...")
    page.evaluate("setMemberSettlementStatus('1001', 'SETTLED')")
    page.wait_for_timeout(2000)

    # Check Overall Report Tab after settling
    ov_1001_settled = page.locator("#ovReportTableBody tr:has-text('1001')").inner_text()
    kpi_ratio_settled = page.locator("#ovReportSettledRatio").inner_text()
    print(f"Overall Report 1001 Row (After Settling):\n{ov_1001_settled.strip()}")
    print(f"Overall Report Ratio (After Settling): {kpi_ratio_settled.strip()}")

    ov_settled_screenshot = os.path.join(out_dir, "08_overall_report_settled_verified.png")
    page.screenshot(path=ov_settled_screenshot, full_page=True)
    print(f"Saved Overall Report Settled: {ov_settled_screenshot}")

    # Check Payout Portal Tab after settling
    page.click("#tabBtnPassbookLedger")
    page.wait_for_timeout(1000)
    p_badge_settled = page.locator("#payoutSettlementBadge").inner_text()
    p_banner_settled = page.locator("#payoutStatusBannerBadge").inner_text()
    print(f"Payout Top Bar Badge (After Settling): {p_badge_settled.strip()}")
    print(f"Payout Banner Badge (After Settling): {p_banner_settled.strip()}")

    payout_settled_screenshot = os.path.join(out_dir, "09_payout_settled_verified.png")
    page.screenshot(path=payout_settled_screenshot, full_page=True)
    print(f"Saved Payout Settled: {payout_settled_screenshot}")

    # ==============================================================
    # 3. VERIFY 15-DAY MILK COLLECTION REPORT (BOTH AM & PM)
    # ==============================================================
    print("\n--- Verifying 15-Day Milk Collection Report ---")
    page.evaluate("showSection('reportSection')")
    page.wait_for_timeout(1000)

    page.fill("#fromDate", "2026-10-13")
    page.fill("#toDate", "2026-10-27")
    page.select_option("#reportShift", "both")
    page.click("button:has-text('Milk Report')")
    page.wait_for_timeout(2000)

    milk_tfoot_text = page.locator("#milkReportTfoot").inner_text()
    print(f"15-Day Milk Report Footer Table Summary:\n{milk_tfoot_text}")

    milk_report_screenshot = os.path.join(out_dir, "10_15days_milk_collection_verified.png")
    page.screenshot(path=milk_report_screenshot, full_page=True)
    print(f"Saved Milk Report: {milk_report_screenshot}")

    browser.close()

print("\nVerification script finished cleanly!")
