import os
import sys
from playwright.sync_api import sync_playwright

sys.path.insert(0, "backend")
import app

serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_admin = serializer.dumps({
    "author_id": "4FE3E10A",
    "author_name": "kiruba",
    "role": "admin"
})

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1400, "height": 900})
    context.add_cookies([
        {"name": "session", "value": cookie_admin, "domain": "127.0.0.1", "path": "/"}
    ])
    context.add_init_script("""() => {
        localStorage.setItem('author_id', '4FE3E10A');
        localStorage.setItem('author_name', 'kiruba');
        localStorage.setItem('role', 'admin');
    }""")
    page = context.new_page()

    page.goto("http://127.0.0.1:5000/author.html")
    page.wait_for_timeout(1000)
    print("Current URL:", page.url)

    page.evaluate("""() => {
        showSection('authorPassbookSection');
        initAuthorPassbook();
    }""")
    page.wait_for_timeout(1000)

    # 1. Click Ledger Tab
    page.click("#tabBtnPassbookLedger")
    page.wait_for_timeout(1000)
    ledger_active = page.evaluate("() => document.getElementById('tabBtnPassbookLedger').classList.contains('active')")
    ledger_display = page.evaluate("() => document.getElementById('portalTabLedger').style.display")
    ledger_rows = page.evaluate("() => document.querySelectorAll('#authorPbTableBody tr').length")
    print(f"Ledger tab active: {ledger_active}, display: {ledger_display}, rows: {ledger_rows}")
    page.screenshot(path="reports/payout_01_ledger.png")

    # 2. Click Member Report Tab
    page.click("#tabBtnMemberReport")
    page.wait_for_timeout(1000)
    report_active = page.evaluate("() => document.getElementById('tabBtnMemberReport').classList.contains('active')")
    report_display = page.evaluate("() => document.getElementById('portalTabMemberReport').style.display")
    report_rows = page.evaluate("() => document.querySelectorAll('#authorMemberReportTable tr').length")
    print(f"Member Report tab active: {report_active}, display: {report_display}, rows: {report_rows}")
    page.screenshot(path="reports/payout_02_member_report.png")

    # 3. Click Settlement & Billing Tab
    page.click("#tabBtnPaydaySettlement")
    page.wait_for_timeout(1000)
    settlement_active = page.evaluate("() => document.getElementById('tabBtnPaydaySettlement').classList.contains('active')")
    settlement_display = page.evaluate("() => document.getElementById('portalTabSettlement').style.display")
    settlement_rows = page.evaluate("() => document.querySelectorAll('#settlementTbody tr').length")
    print(f"Settlement tab active: {settlement_active}, display: {settlement_display}, rows: {settlement_rows}")
    page.screenshot(path="reports/payout_03_settlement.png")

    browser.close()
