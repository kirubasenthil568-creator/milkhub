import os
import time
from playwright.sync_api import sync_playwright

BASE_URL = "http://127.0.0.1:5000"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1280, "height": 900})
    page = context.new_page()

    page.on("console", lambda msg: print("BROWSER LOG:", msg.text))
    page.on("pageerror", lambda err: print("PAGE ERROR:", err))

    print("--- 1. LOGGING IN AS ADMIN VIA INDEX.HTML ---")
    page.goto(f"{BASE_URL}/index.html")
    page.wait_for_selector("#login_credential")
    page.fill("#login_credential", "9876543210")
    page.fill("#login_pass", "AdminPassword@123")
    page.click("#loginBtn")
    page.wait_for_url("**/author.html", timeout=10000)
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1000)

    print("--- 2. SWITCHING TO MEMBER ACCOUNT & PAYOUT SECTION ---")
    page.evaluate("""() => {
        showSection('authorPassbookSection');
        if (typeof initAuthorPassbook === 'function') initAuthorPassbook();
    }""")
    page.wait_for_timeout(2000)

    os.makedirs("reports/screenshots", exist_ok=True)
    page.screenshot(path="reports/screenshots/18_member_account_and_payout_overview.png")
    print("Screenshot saved: reports/screenshots/18_member_account_and_payout_overview.png")

    print("--- 3. OPENING MAKE PAYMENT MODAL ---")
    page.evaluate("openMakePaymentModal();")
    page.wait_for_timeout(1500)
    page.screenshot(path="reports/screenshots/19_make_payment_step1_members.png")
    print("Screenshot saved: reports/screenshots/19_make_payment_step1_members.png")

    print("--- 4. SELECTING MEMBER TO VIEW BILL ---")
    page.evaluate("selectPaymentMember('FARMER_1002');")
    page.wait_for_timeout(1500)
    page.screenshot(path="reports/screenshots/20_make_payment_step2_bill.png")
    print("Screenshot saved: reports/screenshots/20_make_payment_step2_bill.png")

    print("--- 5. PROCEEDING TO 12-BANK GRID ---")
    page.evaluate("goToPayStep(3);")
    page.wait_for_timeout(1000)
    page.screenshot(path="reports/screenshots/21_make_payment_step3_12banks.png")
    print("Screenshot saved: reports/screenshots/21_make_payment_step3_12banks.png")

    print("--- 6. OPENING ADVANCE CASH REQUEST MODAL ---")
    page.evaluate("""() => {
        closeMakePaymentModal();
        openAdvanceCashModal();
    }""")
    page.wait_for_timeout(1500)
    page.screenshot(path="reports/screenshots/22_advance_cash_step1.png")
    print("Screenshot saved: reports/screenshots/22_advance_cash_step1.png")

    page.evaluate("selectAdvanceMember('FARMER_1002');")
    page.wait_for_timeout(1500)
    page.screenshot(path="reports/screenshots/23_advance_cash_step2_limits.png")
    print("Screenshot saved: reports/screenshots/23_advance_cash_step2_limits.png")

    browser.close()
    print("Playwright UI verification completed successfully!")
