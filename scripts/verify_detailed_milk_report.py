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
out_both = os.path.abspath("reports/screenshots/detailed_milk_report_both_shifts.png")
out_am = os.path.abspath("reports/screenshots/detailed_milk_report_am_shift.png")
out_pm = os.path.abspath("reports/screenshots/detailed_milk_report_pm_shift.png")

mock_detailed_data = [
    {
        "id": 1,
        "user_id": "1001",
        "user_name": "Karthick",
        "date": "2026-10-19",
        "shift": "AM",
        "quantity": 14.50,
        "fat": 4.20,
        "snf": 8.50,
        "per_litre": 33.20,
        "total_amount": 481.40
    },
    {
        "id": 2,
        "user_id": "1001",
        "user_name": "Karthick",
        "date": "2026-10-19",
        "shift": "PM",
        "quantity": 13.00,
        "fat": 4.10,
        "snf": 8.40,
        "per_litre": 32.85,
        "total_amount": 427.00
    },
    {
        "id": 3,
        "user_id": "1002",
        "user_name": "Suresh Raina",
        "date": "2026-10-19",
        "shift": "AM",
        "quantity": 22.00,
        "fat": 4.50,
        "snf": 8.70,
        "per_litre": 35.50,
        "total_amount": 781.00
    },
    {
        "id": 4,
        "user_id": "1003",
        "user_name": "Meena Kumari",
        "date": "2026-10-19",
        "shift": "PM",
        "quantity": 18.50,
        "fat": 4.30,
        "snf": 8.60,
        "per_litre": 34.00,
        "total_amount": 629.00
    }
]

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 960})

    def handle_route(route):
        url = route.request.url
        if "/milk_report" in url:
            if "shift=AM" in url:
                filtered = [r for r in mock_detailed_data if r["shift"] == "AM"]
            elif "shift=PM" in url:
                filtered = [r for r in mock_detailed_data if r["shift"] == "PM"]
            else:
                filtered = mock_detailed_data
            
            t_qty = sum(r["quantity"] for r in filtered)
            t_amt = sum(r["total_amount"] for r in filtered)
            avg_fat = sum(r["fat"] * r["quantity"] for r in filtered) / t_qty if t_qty else 0
            avg_snf = sum(r["snf"] * r["quantity"] for r in filtered) / t_qty if t_qty else 0

            resp_data = {
                "success": True,
                "data": filtered,
                "grand_total_quantity": round(t_qty, 2),
                "grand_total_amount": round(t_amt, 2),
                "avg_fat": round(avg_fat, 2),
                "avg_snf": round(avg_snf, 2)
            }
            route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps(resp_data)
            )
            return

        route.continue_()

    page.route("**/*", handle_route)

    # Set mock localStorage for logged-in admin
    page.add_init_script("""
        localStorage.setItem("author_id", "AUTH999");
        localStorage.setItem("author_name", "Karthik Dairy Admin");
        localStorage.setItem("milk_center_name", "Anand Milk Hub Central");
    """)

    page.goto(f"file:///{html_path.replace(os.sep, '/')}")
    page.wait_for_load_state("domcontentloaded")

    # Navigate to report section
    page.evaluate("showSection('reportSection')")
    page.wait_for_timeout(300)

    # Set dates
    page.fill("#fromDate", "2026-10-19")
    page.fill("#toDate", "2026-10-19")

    # ================================================================
    # TEST 1: BOTH AM & PM
    # ================================================================
    print("--- Testing Both AM & PM ---")
    page.select_option("#reportShift", "both")
    page.click("button:has-text('Milk Report')")
    page.wait_for_timeout(500)

    # Verify Table Headers for Both AM & PM
    headers_both = page.eval_on_selector_all("#milkReportThead th", "elements => elements.map(el => el.textContent.trim())")
    print("Both AM & PM Text Content Headers:", headers_both)
    expected_both = ["S.No", "ID", "Name", "AM or PM", "Qty", "Fat", "SNF", "Rate per Litre", "Amount"]
    assert [h.lower() for h in headers_both] == [h.lower() for h in expected_both], f"Expected {expected_both}, got {headers_both}"

    # Verify rows
    rows_both = page.eval_on_selector_all("#milkReportTable tr", "elements => elements.length")
    print("Both rows count:", rows_both)
    assert rows_both == 4, f"Expected 4 rows, got {rows_both}"

    # Verify Grand Total
    grand_qty = page.text_content("#grandQty")
    grand_amt = page.text_content("#grandAmt")
    print(f"Grand Total: Qty={grand_qty}, Amt={grand_amt}")
    assert "68.00" in grand_qty, f"Unexpected grand qty: {grand_qty}"
    assert "2318.40" in grand_amt, f"Unexpected grand amt: {grand_amt}"

    page.screenshot(path=out_both, full_page=False)
    print(f"Saved Both screenshot to {out_both}")

    # ================================================================
    # TEST 2: AM ONLY
    # ================================================================
    print("--- Testing AM Only ---")
    page.select_option("#reportShift", "AM")
    page.click("button:has-text('Milk Report')")
    page.wait_for_timeout(500)

    # Verify Table Headers for AM Only:
    # "s.no, id,name,qty,fat,snf, rate per litre and amount"
    headers_am = page.eval_on_selector_all("#milkReportThead th", "elements => elements.map(el => el.textContent.trim())")
    print("AM Headers:", headers_am)
    expected_am = ["S.No", "ID", "Name", "Qty", "Fat", "SNF", "Rate per Litre", "Amount"]
    assert [h.lower() for h in headers_am] == [h.lower() for h in expected_am], f"Expected {expected_am}, got {headers_am}"

    rows_am = page.eval_on_selector_all("#milkReportTable tr", "elements => elements.length")
    print("AM rows count:", rows_am)
    assert rows_am == 2, f"Expected 2 rows, got {rows_am}"

    page.screenshot(path=out_am, full_page=False)
    print(f"Saved AM screenshot to {out_am}")

    # ================================================================
    # TEST 3: PM ONLY
    # ================================================================
    print("--- Testing PM Only ---")
    page.select_option("#reportShift", "PM")
    page.click("button:has-text('Milk Report')")
    page.wait_for_timeout(500)

    headers_pm = page.eval_on_selector_all("#milkReportThead th", "elements => elements.map(el => el.textContent.trim())")
    print("PM Headers:", headers_pm)
    assert [h.lower() for h in headers_pm] == [h.lower() for h in expected_am], f"Expected {expected_am}, got {headers_pm}"

    rows_pm = page.eval_on_selector_all("#milkReportTable tr", "elements => elements.length")
    print("PM rows count:", rows_pm)
    assert rows_pm == 2, f"Expected 2 rows, got {rows_pm}"

    page.screenshot(path=out_pm, full_page=False)
    print(f"Saved PM screenshot to {out_pm}")

    browser.close()
    print("ALL TESTS PASSED WITH 100% SUCCESS!")
