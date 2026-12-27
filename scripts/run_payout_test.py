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
    page = context.new_page()

    page.on("console", lambda m: print(f"[{m.type}] {m.text}"))
    page.on("pageerror", lambda e: print(f"[PAGE ERROR] {e}"))

    page.goto("http://127.0.0.1:5000/index.html")
    page.evaluate("""() => {
        localStorage.setItem("author_id", "4FE3E10A");
        localStorage.setItem("author_name", "kiruba");
        localStorage.setItem("role", "admin");
    }""")
    page.goto("http://127.0.0.1:5000/author.html")
    page.wait_for_timeout(1500)

    # Show passbook section
    page.evaluate("""() => {
        showSection('authorPassbookSection');
        initAuthorPassbook();
    }""")
    page.wait_for_timeout(1000)

    # 1. Click Ledger Tab
    page.click("#tabBtnPassbookLedger")
    page.wait_for_timeout(1000)
    l_active = page.evaluate("() => document.getElementById('tabBtnPassbookLedger').classList.contains('active')")
    l_display = page.evaluate("() => document.getElementById('portalTabLedger').style.display")
    l_rows = page.evaluate("() => document.querySelectorAll('#authorPbTableBody tr').length")
    print(f"1. Ledger: active={l_active}, display={l_display}, rows={l_rows}")
    page.screenshot(path="reports/payout_tab_ledger.png")

    # 2. Click Member Report Tab
    page.click("#tabBtnMemberReport")
    page.wait_for_timeout(1000)
    r_active = page.evaluate("() => document.getElementById('tabBtnMemberReport').classList.contains('active')")
    r_display = page.evaluate("() => document.getElementById('portalTabMemberReport').style.display")
    r_rows = page.evaluate("() => document.querySelectorAll('#authorMemberReportTable tr').length")
    print(f"2. Member Report: active={r_active}, display={r_display}, rows={r_rows}")
    page.screenshot(path="reports/payout_tab_member_report.png")

    # 3. Click Settlement & Billing Tab
    page.click("#tabBtnPaydaySettlement")
    page.wait_for_timeout(1000)
    s_active = page.evaluate("() => document.getElementById('tabBtnPaydaySettlement').classList.contains('active')")
    s_display = page.evaluate("() => document.getElementById('portalTabSettlement').style.display")
    s_rows = page.evaluate("() => document.querySelectorAll('#settlementTbody tr').length")
    print(f"3. Settlement: active={s_active}, display={s_display}, rows={s_rows}")
    page.screenshot(path="reports/payout_tab_settlement.png")

    browser.close()
