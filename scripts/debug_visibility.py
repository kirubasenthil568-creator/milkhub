import os, sys
from playwright.sync_api import sync_playwright
sys.path.insert(0, 'backend')
import app

serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_val = serializer.dumps({'author_id': '8371834D', 'author_name': 'kiruba', 'role': 'admin'})
base_url = "http://127.0.0.1:5000"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1400, "height": 1050})
    context.add_cookies([{'name': 'session', 'value': cookie_val, 'domain': '127.0.0.1', 'path': '/'}])
    page = context.new_page()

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

    page.evaluate("showSection('authorPassbookSection'); initAuthorPassbook(); switchPortalTab('ledger');")
    page.wait_for_timeout(1000)

    page.fill("#authorPassbookFromDate", "2026-10-13")
    page.fill("#authorPassbookToDate", "2026-10-27")
    
    page.wait_for_selector("#authorPassbookSupplierSelect option[value='1001']", state="attached")
    page.select_option("#authorPassbookSupplierSelect", "1001")
    page.evaluate("onPassbookMemberChange()")
    page.wait_for_timeout(1500)

    print("Step 1 (Member 1001 selected):")
    print("  payoutSettlementBarOption visible:", page.locator("#payoutSettlementBarOption").is_visible())
    print("  btnTogglePayoutSettlement visible:", page.locator("#btnTogglePayoutSettlement").is_visible())
    print("  payoutStatusBanner visible:", page.locator("#payoutStatusBanner").is_visible())
    print("  btnSettleInBanner visible:", page.locator("#btnSettleInBanner").is_visible())

    # Switch to Overall Report
    page.click("#tabBtnOverallReport")
    page.wait_for_timeout(1000)

    print("\nStep 2 (Overall Report tab):")
    print("  payoutSettlementBarOption visible:", page.locator("#payoutSettlementBarOption").is_visible())
    print("  btnTogglePayoutSettlement visible:", page.locator("#btnTogglePayoutSettlement").is_visible())
    print("  payoutStatusBanner visible:", page.locator("#payoutStatusBanner").is_visible())

    # Switch back to Ledger
    page.click("#tabBtnPassbookLedger")
    page.wait_for_timeout(1000)

    print("\nStep 3 (Back to Ledger tab):")
    print("  payoutSettlementBarOption visible:", page.locator("#payoutSettlementBarOption").is_visible())
    print("  btnTogglePayoutSettlement visible:", page.locator("#btnTogglePayoutSettlement").is_visible())
    print("  payoutStatusBanner visible:", page.locator("#payoutStatusBanner").is_visible())
    print("  btnSettleInBanner visible:", page.locator("#btnSettleInBanner").is_visible())

    # Check style of #payoutSettlementBarOption
    style = page.evaluate("document.getElementById('payoutSettlementBarOption').style.display")
    print("  payoutSettlementBarOption display style:", style)

    browser.close()
