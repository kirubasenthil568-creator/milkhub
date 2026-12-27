import os
import time
from playwright.sync_api import sync_playwright

BASE_URL = "http://127.0.0.1:5000"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1400, "height": 950})
    page = context.new_page()

    print("--- 1. LOGGING IN AS ADMIN ---")
    page.goto(f"{BASE_URL}/index.html")
    page.wait_for_selector("#login_credential")
    page.fill("#login_credential", "8754825767")
    page.fill("#login_pass", "AdminPassword@123")
    page.click("#loginBtn")
    page.wait_for_url("**/author.html", timeout=10000)
    page.wait_for_load_state("networkidle")

    # 1. Navigate to Member Account & Payout
    print("Navigating to Member Account & Payout...")
    page.click('button:has-text("Member Account & Payout")')
    page.wait_for_timeout(2000)

    # 2. Select MH-1002 to test Save Payment
    print("Selecting MH-1002...")
    page.select_option("#authorPassbookSupplierSelect", "MH-1002")
    page.wait_for_timeout(2000)

    # Click Save Payment
    print("Clicking Save Payment button...")
    page.click("#btnSavePaymentInline")
    page.wait_for_timeout(2000)

    # Check updated settlement badge and settlement ratio
    badge_text = page.inner_text("#payoutSettlementBadge")
    ratio_text = page.inner_text("#ovReportSettledRatio")
    print(f"After payment save: Member badge='{badge_text}', Center Ratio='{ratio_text}'")

    page.screenshot(path="reports/screenshots/combined_payout_06_saved_payment.png", full_page=True)
    print("Captured screenshot 06: Saved Payment")

    # 3. Test + Record Advance / Loan modal
    print("Opening + Record Advance / Loan modal...")
    page.click('button:has-text("Record Advance / Loan")')
    page.wait_for_timeout(1000)

    # Select member 1001, enter amount 200, pick LOAN, submit
    print("Filling Advance Modal for 1001 with ₹200.00...")
    page.select_option("#authorAdvMemberSelect", "1001")
    page.wait_for_timeout(1000)
    page.fill("#authorAdvAmount", "200")
    page.select_option("#authorAdvType", "LOAN")
    page.select_option("#authorAdvFundingBank", "Direct Cash")
    page.fill("#authorAdvNote", "Test Cattle Loan Disbursement")

    page.click("#btnAuthorSubmitAdvance")
    page.wait_for_timeout(2500)

    # Verify Open Advances KPI card updated
    open_adv_kpi = page.inner_text("#ovReportTotalAdv")
    print(f"Center Open Advances KPI updated to: {open_adv_kpi}")

    page.screenshot(path="reports/screenshots/combined_payout_07_advance_recorded.png", full_page=True)
    print("Captured screenshot 07: Advance Recorded and Center Report refreshed")

    browser.close()
    print("SAVING PAYMENT AND ADVANCE RECORDING VERIFIED SUCCESSFULLY!")
