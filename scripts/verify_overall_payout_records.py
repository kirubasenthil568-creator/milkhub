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
out_payout_overall = os.path.abspath("reports/screenshots/payout_overall_records_table.png")
out_payout_single = os.path.abspath("reports/screenshots/payout_single_member_ledger.png")
out_overall_tab = os.path.abspath("reports/screenshots/overall_report_tab_table.png")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 960})

    mock_overall_members = [
        {
            "id": "1001",
            "user_id": "1001",
            "name": "karthick",
            "user_name": "karthick",
            "phone": "9943725243",
            "bank_name": "INDIAN BANK",
            "bank_account_no": "77606019",
            "total_litres": 36.00,
            "total_milk_amount": 1265.40,
            "feed_details": "cattle feed (grass) (2)",
            "feed_deduction": 2600.00,
            "advances_and_payouts": 0.00,
            "advances_amount": 0.00,
            "payouts_amount": 0.00,
            "total_amount": -1334.60,
            "net_amount": -1334.60
        },
        {
            "id": "1",
            "user_id": "1",
            "name": "Member 1 (Murugan)",
            "user_name": "Member 1 (Murugan)",
            "phone": "9876543210",
            "bank_name": "State Bank of India",
            "bank_account_no": "987654321001",
            "total_litres": 45.50,
            "total_milk_amount": 1820.00,
            "feed_details": "mineral mixture (1)",
            "feed_deduction": 450.00,
            "advances_and_payouts": 500.00,
            "advances_amount": 500.00,
            "payouts_amount": 0.00,
            "total_amount": 870.00,
            "net_amount": 870.00
        },
        {
            "id": "102",
            "user_id": "102",
            "name": "Priya Devi",
            "user_name": "Priya Devi",
            "phone": "9876543211",
            "bank_name": "Canara Bank",
            "bank_account_no": "1234567890",
            "total_litres": 82.00,
            "total_milk_amount": 3280.00,
            "feed_details": "-",
            "feed_deduction": 0.00,
            "advances_and_payouts": 720.00,
            "advances_amount": 0.00,
            "payouts_amount": 720.00,
            "total_amount": 2560.00,
            "net_amount": 2560.00
        }
    ]

    mock_single_member_passbook = {
        "success": True,
        "from_date": "2026-10-01",
        "to_date": "2026-10-31",
        "opening_balance": 0.00,
        "closing_balance": -1334.60,
        "total_credit": 1265.40,
        "total_debit": 2600.00,
        "milk_total": 1265.40,
        "feed_total": 2600.00,
        "final_amount": -1334.60,
        "advance_total": 0.00,
        "payout_total": 0.00,
        "cash_to_hand_over": -1334.60,
        "member_details": {
            "user_id": "1001",
            "user_name": "karthick",
            "phone": "9943725243"
        },
        "bank_details": {
            "account_no": "77606019",
            "ifsc": "IDIB000P076",
            "bank_name": "INDIAN BANK"
        },
        "rows": [
            {
                "date": "2026-10-01",
                "type": "OPENING",
                "description": "Opening Balance (Carried Forward)",
                "credit": 0.0,
                "debit": 0.0,
                "balance": 0.0,
                "user_id": "1001"
            },
            {
                "date": "2026-10-13",
                "type": "MILK",
                "description": "Morning Collection • 8.5 L (Cow)",
                "credit": 357.0,
                "debit": 0.0,
                "balance": 357.0,
                "user_id": "1001"
            },
            {
                "date": "2026-10-20",
                "type": "FEED",
                "description": "Cattle Feed (Grass) × 1 bag",
                "credit": 0.0,
                "debit": 1250.0,
                "balance": -893.0,
                "user_id": "1001"
            }
        ]
    }

    mock_overall_passbook = {
        "success": True,
        "from_date": "2026-10-01",
        "to_date": "2026-10-31",
        "opening_balance": 0.00,
        "closing_balance": 2095.40,
        "total_credit": 6365.40,
        "total_debit": 4270.00,
        "milk_total": 6365.40,
        "feed_total": 3050.00,
        "advance_total": 500.00,
        "payout_total": 720.00,
        "cash_to_hand_over": 2095.40,
        "overall_members": mock_overall_members,
        "member_details": {
            "user_id": "OVERALL",
            "user_name": "Overall Records (3 Members)",
            "phone": "Center Consolidated"
        },
        "bank_details": {
            "account_no": "Center Consolidated",
            "ifsc": "--",
            "bank_name": "All 3 Registered Members"
        },
        "rows": []
    }

    def handle_route(route):
        url = route.request.url
        if "/api/farmer/passbook" in url:
            if "user_id=OVERALL" in url:
                route.fulfill(status=200, content_type="application/json", body=json.dumps(mock_overall_passbook))
            else:
                route.fulfill(status=200, content_type="application/json", body=json.dumps(mock_single_member_passbook))
        elif "/get_users/" in url:
            users_data = {
                "success": True,
                "data": [
                    {"user_id": "1001", "user_name": "karthick", "phone": "9943725243"},
                    {"user_id": "1", "user_name": "Member 1 (Murugan)", "phone": "9876543210"},
                    {"user_id": "102", "user_name": "Priya Devi", "phone": "9876543211"}
                ]
            }
            route.fulfill(status=200, content_type="application/json", body=json.dumps(users_data))
        else:
            route.continue_()

    page.route("**/*", handle_route)

    page.add_init_script("""
        localStorage.clear();
        sessionStorage.clear();
        localStorage.setItem("author_id", "8371834D");
        localStorage.setItem("author_name", "kiruba");
        localStorage.setItem("milk_center_name", "Kiruba Dairy Collection Center");
    """)
    page.on("dialog", lambda d: d.accept())

    page.goto(f"file:///{html_path.replace(os.sep, '/')}")
    page.wait_for_load_state("domcontentloaded")
    page.wait_for_selector("#authorPassbookSupplierSelect", state="attached", timeout=10000)
    page.wait_for_timeout(1000)

    # 1. Open Payout portal and select OVERALL
    page.evaluate("() => { showSection('authorPassbookSection'); initAuthorPassbook(); switchPortalTab('ledger'); }")
    page.wait_for_timeout(1000)

    print("Selecting OVERALL in #authorPassbookSupplierSelect...")
    page.select_option("#authorPassbookSupplierSelect", "OVERALL")
    page.wait_for_timeout(1000)

    # Verify table headers in Overall Record view
    th_texts = page.eval_on_selector_all("#authorPassbookThead th", "ths => ths.map(t => t.innerText.trim())")
    print("Overall Record Thead headers:", th_texts)
    expected_ths = ["ID", "Name", "Total Litres", "Feed Details", "Feed Deduction (₹)", "Advances & Payouts (-)", "Total Amount (₹)"]
    for exp in expected_ths:
        assert any(exp.lower() in h.lower() for h in th_texts), f"Expected '{exp}' in table headers, found: {th_texts}"

    # Verify rows in Overall Record view
    row_count = page.eval_on_selector_all("#authorPassbookTableBody tr", "trs => trs.length")
    print("Overall Record row count:", row_count)
    assert row_count == 3, f"Expected 3 member rows, got {row_count}"

    # Verify first row details (karthick)
    r1_text = page.inner_text("#authorPassbookTableBody tr:nth-child(1)")
    print("Row 1 content:", r1_text)
    assert "#1001" in r1_text, "Expected #1001 in row 1"
    assert "karthick" in r1_text, "Expected karthick in row 1"
    assert "36.00 L" in r1_text, "Expected 36.00 L in row 1"
    assert "cattle feed (grass) (2)" in r1_text, "Expected feed details in row 1"
    assert "2600.00" in r1_text, "Expected feed deduction 2600.00 in row 1"
    assert "-1334.60" in r1_text, "Expected total amount -1334.60 in row 1"

    # Verify Footer totals
    tfoot_text = page.inner_text("#authorPassbookTfoot")
    print("Footer summary:", tfoot_text)
    assert "Center Total" in tfoot_text
    assert "163.50 L" in tfoot_text  # 36.00 + 45.50 + 82.00
    assert "3050.00" in tfoot_text   # 2600.00 + 450.00
    assert "1220.00" in tfoot_text   # 0 + 500 + 720
    assert "2095.40" in tfoot_text   # -1334.60 + 870.00 + 2560.00

    page.screenshot(path=out_payout_overall)
    print("Saved Overall Records screenshot to:", out_payout_overall)

    # 2. Select an individual member: 1001
    print("\nSelecting Member 1001 in #authorPassbookSupplierSelect...")
    page.select_option("#authorPassbookSupplierSelect", "1001")
    page.wait_for_timeout(1000)

    th_single = page.eval_on_selector_all("#authorPassbookThead th", "ths => ths.map(t => t.innerText.trim())")
    print("Single Member Thead headers:", th_single)
    assert "DATE" in th_single[0].upper()
    assert "DESCRIPTION" in th_single[1].upper()
    assert "CREDIT" in th_single[2].upper()
    assert "DEBIT" in th_single[3].upper()
    assert "BALANCE" in th_single[4].upper()

    single_row_count = page.eval_on_selector_all("#authorPassbookTableBody tr", "trs => trs.length")
    print("Single member transaction row count:", single_row_count)
    assert single_row_count == 3, f"Expected 3 ledger transactions, got {single_row_count}"

    page.screenshot(path=out_payout_single)
    print("Saved Single Member Ledger screenshot to:", out_payout_single)

    # 3. Switch to Overall Report tab
    print("\nSwitching to Overall Report tab...")
    page.click("#tabBtnOverallReport")
    page.wait_for_timeout(1000)

    ov_tab_ths = page.eval_on_selector_all("#ovReportThead th", "ths => ths.map(t => t.innerText.trim())")
    print("Overall Report Tab headers:", ov_tab_ths)
    for exp in ["ID", "Name", "Total Litres", "Feed Details", "Feed Deduction", "Advances & Payouts", "Total Amount"]:
        assert any(exp.lower() in h.lower() for h in ov_tab_ths), f"Expected '{exp}' in Overall Report tab headers"

    ov_tab_rows = page.eval_on_selector_all("#ovReportTableBody tr", "trs => trs.length")
    print("Overall Report tab row count:", ov_tab_rows)
    assert ov_tab_rows == 3, f"Expected 3 member rows in Overall Report tab, got {ov_tab_rows}"

    page.screenshot(path=out_overall_tab)
    print("Saved Overall Report Tab screenshot to:", out_overall_tab)

    browser.close()
    print("\nALL VERIFICATIONS PASSED SUCCESSFULLY!")
