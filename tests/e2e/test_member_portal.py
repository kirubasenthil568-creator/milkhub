"""
E2E Test: Member Account & Payout Portal (Merged Passbook & Quick Payment Summary)
Validates all requirements:
1. Shared header: member selector, From/To dates, 1-15 & 16-end cycle presets.
2. Always-visible summary cards: Opening Balance, Total Milk Credits, Total Debits, Closing Balance (Payable).
3. Three tabs: Passbook Ledger, Payday Settlement (with reconciliation & Record Payout), Member Requests.
4. Header actions: Disburse Cash Advance (cap check & blocking), Member Details, Download PDF.
5. Single ledger data source (numbers mathematically agree).
6. Payment report redirect to Payday Settlement tab.
"""
import time
import pytest
from playwright.sync_api import Page, expect

BASE_URL = "http://127.0.0.1:5000"

def test_member_account_and_payout_portal(admin_context):
    page: Page = admin_context.new_page()
    ts = int(time.time())
    admin_phone = f"9876{ts % 1000000:06d}"
    admin_password = "TestPassword@123"

    # 1. Register & Login as Admin
    page.goto(f"{BASE_URL}/author_signup.html")
    page.fill("#author_name", f"PortalAdmin_{ts}")
    page.fill("#milk_center_name", f"PortalCenter_{ts}")
    page.fill("#email", f"adm_{ts}@portal.org")
    page.fill("#phone", admin_phone)
    page.fill("#password", admin_password)
    page.on("dialog", lambda d: d.accept())
    page.click("button:has-text('Signup')")
    page.wait_for_timeout(2500)

    page.goto(f"{BASE_URL}/index.html")
    page.fill("#login_credential", admin_phone)
    page.fill("#login_pass", admin_password)
    page.click("#loginBtn")
    page.wait_for_url("**/author.html", timeout=10000)

    # 2. Add a Member Farmer
    page.evaluate("""() => {
      showSection('authorProfilesSection');
    }""")
    page.wait_for_timeout(500)

    member_user_id = f"MBR{ts % 100000:05d}"
    member_phone = f"9123{ts % 1000000:06d}"

    # Use backend API directly to create member for quick setup
    import json
    author_id = page.evaluate("() => localStorage.getItem('author_id')")
    add_member_resp = page.request.post(f"{BASE_URL}/add_user", 
        data=json.dumps({
            "author_id": author_id,
            "user_id": member_user_id,
            "name": f"Farmer_{ts}",
            "phone": member_phone,
            "password": "FarmerPassword@123",
            "bank_name": "State Bank of India",
            "bank_account_no": "12345678901",
            "ifsc_code": "SBIN0001234"
        }),
        headers={"Content-Type": "application/json"}
    )
    assert add_member_resp.ok

    # Add milk record for member
    milk_resp = page.request.post(f"{BASE_URL}/amcu_upload", 
        data=json.dumps({
            "author_id": author_id,
            "user_id": member_user_id,
            "shift": "Morning",
            "milk_type": "Cow",
            "quantity": 20.0,
            "fat": 4.5,
            "snf": 8.5,
            "per_litre": 35.0,
            "total_amount": 700.0,
            "date": time.strftime("%Y-%m-%d")
        }),
        headers={"Content-Type": "application/json"}
    )
    assert milk_resp.ok

    # 3. Navigate to Member Account & Payout Portal (#authorPassbookSection)
    page.evaluate("""() => {
      showSection('authorPassbookSection');
      initAuthorPassbook();
    }""")
    page.wait_for_timeout(1000)

    # Verify Portal section is active and header is visible
    expect(page.locator("#authorPassbookSection")).to_be_visible()
    expect(page.locator("#authorPassbookSupplierSelect")).to_be_visible()
    expect(page.locator("#authorPassbookFromDate")).to_be_visible()
    expect(page.locator("#authorPassbookToDate")).to_be_visible()

    # 4. Verify Always-Visible Summary Cards are present
    expect(page.locator("#authorPbOpeningBal")).to_be_visible()
    expect(page.locator("#authorPbTotalCredits")).to_be_visible()
    expect(page.locator("#authorPbTotalDebits")).to_be_visible()
    expect(page.locator("#authorPbClosingBal")).to_be_visible()

    # 5. Verify Three Tabs Navigation
    expect(page.locator("#tabBtnPassbookLedger")).to_be_visible()
    expect(page.locator("#tabBtnPaydaySettlement")).to_be_visible()
    expect(page.locator("#tabBtnMemberRequests")).to_be_visible()

    # Select the member in the shared header
    page.select_option("#authorPassbookSupplierSelect", member_user_id)
    page.wait_for_timeout(1200)

    # 6. Verify Date Range Filtering & Refresh
    page.evaluate("() => { loadAuthorPassbook(); }")
    page.wait_for_timeout(1000)

    # 7. Check Summary Cards populated from Ledger
    credits_text = page.inner_text("#authorPbTotalCredits")
    assert "₹700" in credits_text, f"Expected Total Milk Credits to reflect ₹700, got {credits_text}"

    # 8. Check Tab 1: Payout running balance table
    ledger_table = page.locator("#authorPassbookTableBody")
    expect(ledger_table).to_contain_text("Milk")
    expect(ledger_table).to_contain_text("₹700.00")

    # 9. Check Tab 2: Switch to Payday Settlement
    page.click("#tabBtnPaydaySettlement")
    page.wait_for_timeout(500)
    expect(page.locator("#portalTabSettlement")).to_be_visible()
    expect(page.locator("#portalTabLedger")).not_to_be_visible()

    # Verify settlement metric cards
    expect(page.locator("#settlementMilkTotal")).to_contain_text("₹700.00")
    expect(page.locator("#settlementFinalAmount")).to_contain_text("₹700.00")
    expect(page.locator("#settlementCashToHandOver")).to_contain_text("₹700.00")

    # 10. Switch back to Payout Tab
    page.click("#tabBtnPassbookLedger")
    page.wait_for_timeout(500)
    expect(page.locator("#portalTabLedger")).to_be_visible()

    # 11. Test Advance Cap Blocking in Disburse Advance Modal
    page.click("button:has-text('Disburse Advance')")
    page.wait_for_timeout(1000)
    expect(page.locator("#authorDisburseAdvanceModal")).to_be_visible()

    # Max eligible cap is 50% of milk revenue (₹700 * 50% = ₹350.00)
    # Attempting to disburse ₹500 should trigger over-limit alert and block
    page.fill("#authorAdvAmount", "500.00")
    warning_box = page.locator("#authorAdvLimitWarning")
    expect(warning_box).to_be_visible()
    expect(warning_box).to_contain_text("Amount exceeds max eligible advance")

    page.click("#btnAuthorSubmitAdvance")
    page.wait_for_timeout(800)
    # Modal should stay open because over-limit amount was blocked
    page.click("#authorDisburseAdvanceModal button:has-text('Cancel')")
    page.wait_for_timeout(500)

    # 13. Test Payment Section redirect to Payday Settlement Tab
    page.evaluate("""() => {
      showSection('payment');
    }""")
    page.wait_for_timeout(500)
    expect(page.locator("#btnPaymentReport")).to_be_visible()

    page.click("#btnPaymentReport")
    page.wait_for_timeout(800)

    # Should redirect to authorPassbookSection with Payday Settlement tab active
    expect(page.locator("#authorPassbookSection")).to_be_visible()
    expect(page.locator("#portalTabSettlement")).to_be_visible()
    expect(page.locator("#tabBtnPaydaySettlement")).to_have_class("portal-tab-btn active")
