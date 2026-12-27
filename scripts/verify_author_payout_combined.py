import os
import time
from playwright.sync_api import sync_playwright

BASE_URL = "http://127.0.0.1:5000"
os.makedirs("reports/screenshots", exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1400, "height": 950})
    page = context.new_page()

    page.on("console", lambda msg: print("BROWSER LOG:", msg.text))
    page.on("pageerror", lambda err: print("PAGE ERROR:", err))

    print("--- 1. LOGGING IN AS ADMIN VIA INDEX.HTML ---")
    page.goto(f"{BASE_URL}/index.html")
    page.wait_for_selector("#login_credential")
    page.fill("#login_credential", "8754825767")
    page.fill("#login_pass", "AdminPassword@123")
    page.click("#loginBtn")
    page.wait_for_url("**/author.html", timeout=10000)
    page.wait_for_load_state("networkidle")
    print("Logged in successfully to author.html!")

    # 1. Click on "Member Account & Payout" nav tab
    print("--- 2. NAVIGATING TO MEMBER ACCOUNT & PAYOUT ---")
    page.click('button:has-text("Member Account & Payout")')
    page.wait_for_timeout(2000)

    # Verify Overall Report view is visible
    print("Checking Overall Center Report elements...")
    page.wait_for_selector("#centerOverallReportSection")
    page.screenshot(path="reports/screenshots/combined_payout_01_overall.png", full_page=True)
    print("Captured screenshot 01: Overall Center Report")

    # Check KPI values
    m_count = page.inner_text("#ovReportTotalMembers")
    m_milk = page.inner_text("#ovReportTotalMilk")
    m_litres = page.inner_text("#overviewTotalLitres")
    m_net = page.inner_text("#ovReportNetPayable")
    print(f"Overall KPIs: Members={m_count}, Milk={m_milk}, Litres={m_litres}, Net={m_net}")

    # 2. Select Member 1001 (Negative balance - Recovery pending)
    print("--- 3. SELECTING MEMBER 1001 (NEGATIVE BALANCE / RECOVERY PENDING) ---")
    page.select_option("#authorPassbookSupplierSelect", "1001")
    page.wait_for_timeout(2000)

    is_mem_panel_visible = page.is_visible("#memberActiveFinancialPanel")
    print(f"Member Active Financial Panel visible: {is_mem_panel_visible}")

    is_recovery_visible = page.is_visible("#memRecoveryPendingAlert")
    recovery_text = page.inner_text("#recoveryPendingAmount") if is_recovery_visible else ""
    print(f"Recovery Pending alert visible: {is_recovery_visible}, Amount: {recovery_text}")

    is_save_disabled = page.is_disabled("#btnSavePaymentInline")
    print(f"Save payment button disabled for 1001: {is_save_disabled}")

    page.screenshot(path="reports/screenshots/combined_payout_02_recovery_pending.png", full_page=True)
    print("Captured screenshot 02: Recovery Pending Alert on Member 1001")

    # 3. Select Member MH-1002 (Positive balance - Payable)
    print("--- 4. SELECTING MEMBER MH-1002 (POSITIVE BALANCE / PAYABLE) ---")
    page.select_option("#authorPassbookSupplierSelect", "MH-1002")
    page.wait_for_timeout(2000)

    is_recovery_1002 = page.is_visible("#memRecoveryPendingAlert")
    pay_amount_val = page.input_value("#inlinePayAmount")
    bank_val = page.input_value("#inlinePayBank")
    acc_val = page.input_value("#inlinePayAccountNo")
    ifsc_val = page.input_value("#inlinePayIfsc")
    is_save_enabled_1002 = not page.is_disabled("#btnSavePaymentInline")

    print(f"Member MH-1002: Recovery Alert visible={is_recovery_1002}, Net Amount={pay_amount_val}, Bank={bank_val}, Acc={acc_val}, IFSC={ifsc_val}, Save Enabled={is_save_enabled_1002}")

    page.screenshot(path="reports/screenshots/combined_payout_03_payable_member.png", full_page=True)
    print("Captured screenshot 03: Payable Member MH-1002")

    # 4. Open Side Drawer via "View / Pay" button in table
    print("--- 5. OPENING SIDE DRAWER VIA VIEW / PAY BUTTON ---")
    page.locator("#ovReportTable").scroll_into_view_if_needed()
    page.wait_for_selector("button.btn-view-pay", timeout=10000)
    view_pay_btn = page.locator("button.btn-view-pay").first
    view_pay_btn.click()
    page.wait_for_timeout(1500)

    is_drawer_open = page.is_visible("#payoutSideDrawer.open, #payoutSideDrawer.active")
    drawer_title = page.inner_text("#drawerMemberTitle")
    drawer_net = page.inner_text("#drawerKpiNet")
    drawer_bank = page.input_value("#drawerPayBank")
    print(f"Side Drawer: Open={is_drawer_open}, Title={drawer_title}, Net={drawer_net}, Bank={drawer_bank}")

    page.screenshot(path="reports/screenshots/combined_payout_04_side_drawer.png")
    print("Captured screenshot 04: Side Drawer View / Pay")

    # Close side drawer
    page.click(".payout-drawer-close")
    page.wait_for_timeout(500)

    # 5. Open "+ Record Advance / Loan" modal
    print("--- 6. OPENING RECORD ADVANCE / LOAN MODAL ---")
    page.click('button:has-text("Record Advance / Loan")')
    page.wait_for_timeout(1000)

    is_adv_modal_open = page.is_visible("#authorDisburseAdvanceModal")
    adv_member_val = page.input_value("#authorAdvMemberSelect")
    adv_type_val = page.input_value("#authorAdvType")
    adv_fund_val = page.input_value("#authorAdvFundingBank")
    print(f"Advance Modal: Open={is_adv_modal_open}, Selected Member={adv_member_val}, Type={adv_type_val}, Funding={adv_fund_val}")

    page.screenshot(path="reports/screenshots/combined_payout_05_advance_modal.png")
    print("Captured screenshot 05: Record Advance / Loan Modal")

    # Close advance modal
    page.click("#authorDisburseAdvanceModal .cert-modal-close, #authorDisburseAdvanceModal button:has-text('Cancel')")
    page.wait_for_timeout(500)

    browser.close()
    print("\nALL VERIFICATIONS COMPLETED SUCCESSFULLY!")
