import os
import sys
import json
from playwright.sync_api import sync_playwright

if sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

html_path = os.path.abspath("frontend/author.html")
out_mrep = os.path.abspath("reports/screenshots/member_report_tab_view.png")
out_ovrep = os.path.abspath("reports/screenshots/overall_report_tab_view.png")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 960})

    def handle_route(route):
        url = route.request.url
        if "/api/admin/members_payment_details" in url:
            mock_members = {
                "success": True,
                "members": [
                    {
                        "user_id": "101",
                        "user_name": "Ramesh Kumar",
                        "phone": "9876543210",
                        "bank_name": "State Bank of India",
                        "bank_account_no": "XXXX-4321",
                        "ifsc_code": "SBIN0001234",
                        "total_milk": 14250.00,
                        "total_feed": 2400.00,
                        "open_advance": 1000.00,
                        "pending_payout": 10850.00,
                        "settled_payout": 3000.00,
                        "net_balance": 10850.00,
                        "last_payment_amt": 3000.00,
                        "last_payment_date": "2026-10-15",
                        "last_payment_utr": "UTR101928"
                    },
                    {
                        "user_id": "102",
                        "user_name": "Priya Devi",
                        "phone": "9876543211",
                        "bank_name": "Bank of Baroda",
                        "bank_account_no": "XXXX-8821",
                        "ifsc_code": "BARB0ANANDX",
                        "total_milk": 18900.50,
                        "total_feed": 1200.00,
                        "open_advance": 0.00,
                        "pending_payout": 17700.50,
                        "settled_payout": 5000.00,
                        "net_balance": 17700.50,
                        "last_payment_amt": 5000.00,
                        "last_payment_date": "2026-10-18",
                        "last_payment_utr": "UTR992812"
                    },
                    {
                        "user_id": "103",
                        "user_name": "Suresh Gowda",
                        "phone": "9876543212",
                        "bank_name": "Canara Bank",
                        "bank_account_no": "XXXX-1102",
                        "ifsc_code": "CNRB0002241",
                        "total_milk": 9500.00,
                        "total_feed": 800.00,
                        "open_advance": 2500.00,
                        "pending_payout": 6200.00,
                        "settled_payout": 0.00,
                        "net_balance": 6200.00,
                        "last_payment_amt": 0.00,
                        "last_payment_date": "--",
                        "last_payment_utr": "-"
                    }
                ]
            }
            route.fulfill(status=200, content_type="application/json", body=json.dumps(mock_members))
        elif "/api/farmer/passbook" in url:
            mock_passbook = {
                "success": True,
                "from_date": "2026-10-01",
                "to_date": "2026-10-27",
                "opening_balance": 0.00,
                "closing_balance": 10850.00,
                "total_credit": 14250.00,
                "total_debit": 3400.00,
                "milk_total": 14250.00,
                "feed_total": 2400.00,
                "advance_total": 1000.00,
                "payout_total": 3000.00,
                "cash_to_hand_over": 10850.00,
                "member_details": {
                    "user_id": "101",
                    "user_name": "Ramesh Kumar",
                    "phone": "9876543210"
                },
                "bank_details": {
                    "account_no": "XXXX-4321",
                    "ifsc": "SBIN0001234",
                    "bank_name": "State Bank of India"
                },
                "rows": [
                    {
                        "date": "2026-10-02",
                        "type": "MILK",
                        "description": "Morning - 14.5 L (FAT: 4.5, SNF: 8.5)",
                        "credit": 580.00,
                        "debit": 0.00,
                        "balance": 580.00
                    },
                    {
                        "date": "2026-10-03",
                        "type": "MILK",
                        "description": "Evening - 15.0 L (FAT: 4.4, SNF: 8.6)",
                        "credit": 600.00,
                        "debit": 0.00,
                        "balance": 1180.00
                    },
                    {
                        "date": "2026-10-05",
                        "type": "FEED",
                        "description": "Cattle Feed Premium × 2 Bags",
                        "credit": 0.00,
                        "debit": 2400.00,
                        "balance": -1220.00
                    },
                    {
                        "date": "2026-10-10",
                        "type": "ADVANCE",
                        "description": "Cash Advance Disbursed (Festival Advance)",
                        "credit": 0.00,
                        "debit": 1000.00,
                        "balance": -2220.00
                    },
                    {
                        "date": "2026-10-15",
                        "type": "MILK",
                        "description": "Cumulative Deliveries (326.5 L)",
                        "credit": 13070.00,
                        "debit": 0.00,
                        "balance": 10850.00
                    }
                ]
            }
            route.fulfill(status=200, content_type="application/json", body=json.dumps(mock_passbook))
        elif "/get_users/" in url:
            users_data = {
                "success": True,
                "data": [
                    {"user_id": "101", "user_name": "Ramesh Kumar", "phone": "9876543210"},
                    {"user_id": "102", "user_name": "Priya Devi", "phone": "9876543211"},
                    {"user_id": "103", "user_name": "Suresh Gowda", "phone": "9876543212"}
                ]
            }
            route.fulfill(status=200, content_type="application/json", body=json.dumps(users_data))
        else:
            route.continue_()

    page.route("**/*", handle_route)

    page.add_init_script("""
        localStorage.clear();
        sessionStorage.clear();
        localStorage.setItem("author_id", "A-101");
        localStorage.setItem("author_name", "Rajesh Patel");
        localStorage.setItem("milk_center_name", "Anand Primary Milk Center");
    """)
    page.on("dialog", lambda d: d.accept())

    page.goto(f"file:///{html_path.replace(os.sep, '/')}")
    page.wait_for_timeout(1000)

    # Open section
    page.evaluate("() => { showSection('authorPassbookSection'); initAuthorPassbook(); }")
    page.wait_for_timeout(1000)

    # 1. Verify all 5 tab buttons exist
    tab_payout = page.locator("#tabBtnPassbookLedger")
    tab_mrep = page.locator("#tabBtnMemberReport")
    tab_ovrep = page.locator("#tabBtnOverallReport")
    tab_settle = page.locator("#tabBtnPaydaySettlement")
    tab_reqs = page.locator("#tabBtnMemberRequests")

    assert tab_payout.is_visible(), "Payout tab button not visible"
    assert tab_mrep.is_visible(), "Member Report tab button not visible"
    assert tab_ovrep.is_visible(), "Overall Report tab button not visible"
    assert tab_settle.is_visible(), "Payday Settlement tab button not visible"
    assert tab_reqs.is_visible(), "Member Requests tab button not visible"
    print("Verified all 5 tabs exist in .portal-tabs-nav!")

    # 2. Select Member 101 and click Member Report tab
    page.select_option("#authorPassbookSupplierSelect", "101")
    page.wait_for_timeout(500)
    page.click("#tabBtnMemberReport")
    page.wait_for_timeout(1000)

    assert page.locator("#portalTabMemberReport").is_visible(), "Member report panel not visible"
    assert "Ramesh Kumar" in page.inner_text("#mrepMemberName"), "Member name not rendered in Member Report"
    assert "14250.00" in page.inner_text("#mrepGrossMilk"), "Milk amount not rendered"
    assert "10850.00" in page.inner_text("#mrepNetPayable"), "Net payable not rendered"
    
    page.screenshot(path=out_mrep)
    print("Saved Member Report tab screenshot to:", out_mrep)

    # 3. Click Overall Report tab
    page.click("#tabBtnOverallReport")
    page.wait_for_timeout(1000)

    assert page.locator("#portalTabOverallReport").is_visible(), "Overall report panel not visible"
    assert page.inner_text("#ovReportTotalMembers").strip() == "3", f"Expected 3 members, got {page.inner_text('#ovReportTotalMembers')}"
    assert "42650.50" in page.inner_text("#ovReportTotalMilk"), "Total milk not aggregated"
    assert "34750.50" in page.inner_text("#ovReportNetPayable"), "Net payable not aggregated"

    page.screenshot(path=out_ovrep)
    print("Saved Overall Report tab screenshot to:", out_ovrep)

    browser.close()
    print("ALL REPORT TAB TESTS PASSED SUCCESSFULLY!")
