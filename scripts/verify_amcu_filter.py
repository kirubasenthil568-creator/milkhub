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
out_evening = os.path.abspath("reports/screenshots/amcu_evening_shift_view.png")
out_morning = os.path.abspath("reports/screenshots/amcu_morning_shift_view.png")
out_empty = os.path.abspath("reports/screenshots/amcu_empty_date_view.png")

mock_evening_records = [
    {
        "id": 105,
        "user_id": "1001",
        "user_name": "Karthick",
        "milk_center": "A",
        "milk_type": "Cow",
        "shift": "PM",
        "quantity": 18.20,
        "fat": 4.30,
        "clr": 28.5,
        "snf": 8.65,
        "per_litre": 34.50,
        "total_amount": 627.90,
        "date": "2026-10-22",
        "adulteration_urea": "Negative",
        "adulteration_starch": "Negative",
        "adulteration_detergent": "Negative",
        "adulteration_water": 0.0,
        "payment_status": "Pending",
        "payment_utr": None
    },
    {
        "id": 104,
        "user_id": "1002",
        "user_name": "Suresh Raina",
        "milk_center": "A",
        "milk_type": "Buffalo",
        "shift": "PM",
        "quantity": 25.00,
        "fat": 6.80,
        "clr": 30.0,
        "snf": 9.20,
        "per_litre": 52.00,
        "total_amount": 1300.00,
        "date": "2026-10-22",
        "adulteration_urea": "Negative",
        "adulteration_starch": "Negative",
        "adulteration_detergent": "Negative",
        "adulteration_water": 0.0,
        "payment_status": "Paid",
        "payment_utr": "UTR789212"
    }
]

mock_morning_records = [
    {
        "id": 102,
        "user_id": "1001",
        "user_name": "Karthick",
        "milk_center": "A",
        "milk_type": "Cow",
        "shift": "AM",
        "quantity": 16.50,
        "fat": 4.10,
        "clr": 28.0,
        "snf": 8.50,
        "per_litre": 33.00,
        "total_amount": 544.50,
        "date": "2026-10-22",
        "adulteration_urea": "Negative",
        "adulteration_starch": "Negative",
        "adulteration_detergent": "Negative",
        "adulteration_water": 0.0,
        "payment_status": "Pending",
        "payment_utr": None
    }
]

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 960})

    intercepted_requests = []

    def handle_route(route):
        url = route.request.url
        if "/get_recent_amcu" in url:
            intercepted_requests.append(url)
            print(f"Intercepted AMCU Request: {url}")
            if "date=2026-10-22" in url and "shift=PM" in url:
                route.fulfill(
                    status=200,
                    content_type="application/json",
                    body=json.dumps({"success": True, "data": mock_evening_records})
                )
                return
            elif "date=2026-10-22" in url and "shift=AM" in url:
                route.fulfill(
                    status=200,
                    content_type="application/json",
                    body=json.dumps({"success": True, "data": mock_morning_records})
                )
                return
            elif "date=2026-10-25" in url:
                route.fulfill(
                    status=200,
                    content_type="application/json",
                    body=json.dumps({"success": True, "data": []})
                )
                return
            else:
                route.fulfill(
                    status=200,
                    content_type="application/json",
                    body=json.dumps({"success": True, "data": mock_evening_records})
                )
                return

        route.continue_()

    page.route("**/*", handle_route)

    page.add_init_script("""
        localStorage.setItem("author_id", "AUTH999");
        localStorage.setItem("author_name", "Karthik Dairy Admin");
        localStorage.setItem("milk_center_name", "Anand Milk Hub Central");
    """)

    page.goto(f"file:///{html_path.replace(os.sep, '/')}")
    page.wait_for_load_state("domcontentloaded")

    # Navigate to AMCU section
    page.evaluate("showSection('amcu')")
    page.wait_for_timeout(300)

    # 1. TEST EVENING SHIFT ON 2026-10-22
    print("--- 1. Testing Date: 2026-10-22, Shift: Evening ---")
    page.fill("#amcuDate", "2026-10-22")
    page.evaluate("document.getElementById('amcuDate').dispatchEvent(new Event('change'))")
    page.select_option("#amcuShift", "PM")
    page.evaluate("document.getElementById('amcuShift').dispatchEvent(new Event('change'))")
    page.wait_for_timeout(500)

    rows_ev = page.eval_on_selector_all("#amcuHistoryTable tr", "el => el.length")
    print(f"Evening rows count: {rows_ev}")
    assert rows_ev == 2, f"Expected 2 rows for evening, got {rows_ev}"

    fnos_ev = page.text_content("#footNos")
    fqty_ev = page.text_content("#footQty")
    famt_ev = page.text_content("#footAmount")
    print(f"Evening Totals -> Nos: {fnos_ev}, Qty: {fqty_ev}, Amount: {famt_ev}")
    assert fnos_ev == "2"
    assert "43.2" in fqty_ev
    assert "1927.90" in famt_ev

    # Check Next S.No
    next_sno_ev = page.input_value("#amcuEntrySNo")
    print(f"Next S.No for Evening: {next_sno_ev}")
    assert next_sno_ev == "3", f"Expected next S.No 3, got {next_sno_ev}"

    page.screenshot(path=out_evening, full_page=False)
    print(f"Saved Evening screenshot to {out_evening}")

    # 2. TEST MORNING SHIFT ON 2026-10-22
    print("--- 2. Testing Date: 2026-10-22, Shift: Morning ---")
    page.select_option("#amcuShift", "AM")
    page.evaluate("document.getElementById('amcuShift').dispatchEvent(new Event('change'))")
    page.wait_for_timeout(500)

    rows_mo = page.eval_on_selector_all("#amcuHistoryTable tr", "el => el.length")
    print(f"Morning rows count: {rows_mo}")
    assert rows_mo == 1, f"Expected 1 row for morning, got {rows_mo}"

    fnos_mo = page.text_content("#footNos")
    fqty_mo = page.text_content("#footQty")
    print(f"Morning Totals -> Nos: {fnos_mo}, Qty: {fqty_mo}")
    assert fnos_mo == "1"
    assert "16.5" in fqty_mo

    next_sno_mo = page.input_value("#amcuEntrySNo")
    print(f"Next S.No for Morning: {next_sno_mo}")
    assert next_sno_mo == "2", f"Expected next S.No 2, got {next_sno_mo}"

    page.screenshot(path=out_morning, full_page=False)
    print(f"Saved Morning screenshot to {out_morning}")

    # 3. TEST EMPTY DATE
    print("--- 3. Testing Empty Date: 2026-10-25 ---")
    page.fill("#amcuDate", "2026-10-25")
    page.evaluate("document.getElementById('amcuDate').dispatchEvent(new Event('change'))")
    page.wait_for_timeout(500)

    empty_text = page.text_content("#amcuHistoryTable tr td")
    print(f"Empty state message: {empty_text}")
    assert "No AMCU milk entries found for 2026-10-25" in empty_text

    fnos_empty = page.text_content("#footNos")
    fqty_empty = page.text_content("#footQty")
    assert fnos_empty == "0"
    assert fqty_empty == "0.0"

    next_sno_empty = page.input_value("#amcuEntrySNo")
    assert next_sno_empty == "1"

    page.screenshot(path=out_empty, full_page=False)
    print(f"Saved Empty screenshot to {out_empty}")

    browser.close()
    print("ALL AMCU DATE & SHIFT DYNAMIC FILTER TESTS PASSED SUCCESSFULLY!")
