import os
import sys
import json

if sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
from playwright.sync_api import sync_playwright

html_path = os.path.abspath("frontend/author.html")
out_tab = os.path.abspath("reports/screenshots/payout_tab_view.png")
out_overall = os.path.abspath("reports/screenshots/payout_overall_view.png")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 960})
    
    # Intercept API calls to mock passbook data for OVERALL
    def handle_route(route):
        url = route.request.url
        if "/api/farmer/passbook" in url:
            mock_data = {
                "success": True,
                "from_date": "2026-10-01",
                "to_date": "2026-10-31",
                "opening_balance": 1500.00,
                "closing_balance": 18450.50,
                "total_credit": 24200.50,
                "total_debit": 7250.00,
                "milk_total": 24200.50,
                "feed_total": 3500.00,
                "advance_total": 2000.00,
                "payout_total": 1750.00,
                "cash_to_hand_over": 18450.50,
                "member_details": {
                    "user_id": "OVERALL",
                    "user_name": "Overall Records (12 Members)",
                    "phone": "Center Consolidated"
                },
                "bank_details": {
                    "account_no": "Center Consolidated",
                    "ifsc": "--",
                    "bank_name": "All 12 Registered Members"
                },
                "payment_schedule": {
                    "cycle_label": "10-Day Billing Cycle (Ending 31 Oct)",
                    "next_payout_date": "01 Nov 2026",
                    "days_to_payout": 4
                },
                "rows": [
                    {
                        "date": "2026-10-01",
                        "type": "OPENING",
                        "description": "Center Opening Balance (All Members)",
                        "credit": 1500.0,
                        "debit": 0.0,
                        "balance": 1500.0,
                        "user_id": "ALL"
                    },
                    {
                        "date": "2026-10-02",
                        "type": "MILK",
                        "description": "Farmer #101 (Ramesh Kumar) • Morning - 14.5 L",
                        "credit": 580.0,
                        "debit": 0.0,
                        "balance": 2080.0,
                        "user_id": "101"
                    },
                    {
                        "date": "2026-10-02",
                        "type": "MILK",
                        "description": "Farmer #102 (Priya Devi) • Evening - 18.0 L",
                        "credit": 720.0,
                        "debit": 0.0,
                        "balance": 2800.0,
                        "user_id": "102"
                    },
                    {
                        "date": "2026-10-05",
                        "type": "FEED",
                        "description": "Farmer #101 (Ramesh Kumar) • Cattle Feed × 2",
                        "credit": 0.0,
                        "debit": 1200.0,
                        "balance": 1600.0,
                        "user_id": "101"
                    },
                    {
                        "date": "2026-10-10",
                        "type": "ADVANCE",
                        "description": "Farmer #103 (Suresh Gowda) • Cash Advance (Open)",
                        "credit": 0.0,
                        "debit": 2000.0,
                        "balance": -400.0,
                        "user_id": "103"
                    },
                    {
                        "date": "2026-10-15",
                        "type": "MILK",
                        "description": "Farmer #103 (Suresh Gowda) • Morning - 25.0 L",
                        "credit": 1050.0,
                        "debit": 0.0,
                        "balance": 650.0,
                        "user_id": "103"
                    },
                    {
                        "date": "2026-10-20",
                        "type": "PAYOUT",
                        "description": "Farmer #102 (Priya Devi) • Payout Settled (BANK • Ref: UTR78190)",
                        "credit": 0.0,
                        "debit": 720.0,
                        "balance": -70.0,
                        "user_id": "102"
                    }
                ]
            }
            route.fulfill(status=200, content_type="application/json", body=json.dumps(mock_data))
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

    # Preload auth state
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

    # Open authorPassbookSection
    page.evaluate("() => { showSection('authorPassbookSection'); initAuthorPassbook(); switchPortalTab('ledger'); }")
    page.wait_for_timeout(1000)

    # Verify Tab button name
    tab_text = page.inner_text("#tabBtnPassbookLedger").strip()
    print("Tab Button Text:", repr(tab_text))
    assert "Payout" in tab_text, f"Expected 'Payout' in tab button text, got: {tab_text}"

    # Verify Choose Member options
    options = page.eval_on_selector_all("#authorPassbookSupplierSelect option", "opts => opts.map(o => ({ value: o.value, text: o.text }))")
    print("Select Options:", options)
    has_overall = any(o["value"] == "OVERALL" for o in options)
    assert has_overall, "Expected 'OVERALL' option in #authorPassbookSupplierSelect"

    page.screenshot(path=out_tab)
    print("Saved Payout tab screenshot to:", out_tab)

    # Now select OVERALL
    page.select_option("#authorPassbookSupplierSelect", "OVERALL")
    page.wait_for_timeout(1000)

    # Verify KPI values
    op_val = page.inner_text("#authorPbOpeningBal").strip()
    cr_val = page.inner_text("#authorPbTotalCredits").strip()
    db_val = page.inner_text("#authorPbTotalDebits").strip()
    cl_val = page.inner_text("#authorPbClosingBal").strip()
    print(f"KPIs: Opening={op_val}, Credits={cr_val}, Debits={db_val}, Closing={cl_val}")

    assert "1500.00" in op_val, f"Unexpected opening balance: {op_val}"
    assert "24200.50" in cr_val, f"Unexpected credits: {cr_val}"
    assert "7250.00" in db_val, f"Unexpected debits: {db_val}"
    assert "18450.50" in cl_val, f"Unexpected closing: {cl_val}"

    # Verify table has rendered records
    row_count = page.eval_on_selector_all("#authorPassbookTableBody tr", "trs => trs.length")
    print("Table row count:", row_count)
    assert row_count >= 5, f"Expected at least 5 rows, got {row_count}"

    page.screenshot(path=out_overall)
    print("Saved Payout Overall view screenshot to:", out_overall)

    browser.close()
    print("All assertions PASSED successfully!")
