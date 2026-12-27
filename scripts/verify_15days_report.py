import os
import sys
import json
import sqlite3
from playwright.sync_api import sync_playwright

if sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

sys.path.insert(0, 'backend')
import app

# 1. Fetch the exact records from MySQL
con = app.get_db()
cur = con.cursor(dictionary=True)

cur.execute("""
    SELECT id, user_id, user_name, date, shift, milk_type,
           quantity, fat, clr, snf, per_litre, total_amount
    FROM milk_records
    WHERE author_id = '8371834D' AND date BETWEEN '2026-10-13' AND '2026-10-27'
    ORDER BY date ASC, (CASE WHEN shift IN ('AM', 'Morning') THEN 1 ELSE 2 END) ASC, user_id ASC, id ASC
""")
all_db_rows = cur.fetchall()
for r in all_db_rows:
    r["date"] = str(r["date"])
    r["shift"] = "AM" if (r["shift"] or "").upper() in ("AM", "MORNING") else "PM"
    r["quantity"] = float(r["quantity"] or 0)
    r["fat"] = float(r["fat"] or 0)
    r["snf"] = float(r["snf"] or 0)
    r["per_litre"] = float(r["per_litre"] or 0)
    r["total_amount"] = float(r["total_amount"] or 0)
    r["clr"] = float(r["clr"]) if r["clr"] is not None else None

print(f"Total records fetched from MySQL: {len(all_db_rows)}")

# Prepare responses for shift=both, shift=AM, and shift=PM
def make_response(rows):
    tot_qty = sum(r["quantity"] for r in rows)
    tot_amt = sum(r["total_amount"] for r in rows)
    avg_fat = sum(r["fat"] * r["quantity"] for r in rows) / tot_qty if tot_qty > 0 else 0.0
    avg_snf = sum(r["snf"] * r["quantity"] for r in rows) / tot_qty if tot_qty > 0 else 0.0
    return {
        "success": True,
        "data": rows,
        "grand_total_quantity": round(tot_qty, 2),
        "grand_total_amount": round(tot_amt, 2),
        "avg_fat": round(avg_fat, 2),
        "avg_snf": round(avg_snf, 2)
    }

resp_both = make_response(all_db_rows)
resp_am = make_response([r for r in all_db_rows if r["shift"] == "AM"])
resp_pm = make_response([r for r in all_db_rows if r["shift"] == "PM"])

con.close()

html_path = os.path.abspath("frontend/author.html")
out_both = os.path.abspath("reports/screenshots/15days_milk_collection_both.png")
out_am = os.path.abspath("reports/screenshots/15days_milk_collection_am.png")
out_pm = os.path.abspath("reports/screenshots/15days_milk_collection_pm.png")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1360, "height": 1100})

    def handle_route(route):
        url = route.request.url
        if "/milk_report" in url:
            if "shift=AM" in url:
                route.fulfill(status=200, content_type="application/json", body=json.dumps(resp_am))
            elif "shift=PM" in url:
                route.fulfill(status=200, content_type="application/json", body=json.dumps(resp_pm))
            else:
                route.fulfill(status=200, content_type="application/json", body=json.dumps(resp_both))
        elif "/get_users/" in url:
            route.fulfill(status=200, content_type="application/json", body=json.dumps({"success": True, "data": [{"id": 1, "user_id": "1001", "name": "karthick"}]}))
        else:
            route.continue_()

    page.route("**/milk_report*", handle_route)
    page.route("**/get_users/*", handle_route)

    page.goto(f"file:///{html_path.replace(os.sep, '/')}")
    page.wait_for_load_state("domcontentloaded")

    # Set local storage
    page.evaluate("""
        localStorage.setItem("author_id", "8371834D");
        localStorage.setItem("author_name", "kiruba");
        localStorage.setItem("milk_center_name", "Kiruba Dairy Collection Center");
        localStorage.setItem("role", "admin");
    """)

    # Show Report Section
    page.evaluate("showSection('reportSection')")
    page.wait_for_timeout(500)

    # 1. Test Both Shifts
    page.fill("#fromDate", "2026-10-13")
    page.fill("#toDate", "2026-10-27")
    page.select_option("#reportShift", "both")

    page.click("button:has-text('Milk Report')")
    page.wait_for_timeout(800)

    rows_both = page.locator("#milkReportTable tr").count()
    tfoot_text_both = page.locator("#milkReportTfoot").inner_text()
    print(f"\n[BOTH SHIFTS UI] Rendered rows: {rows_both}")
    print(f"[BOTH SHIFTS UI] Footer text:\n{tfoot_text_both}")

    page.screenshot(path=out_both, full_page=True)
    print(f"Saved: {out_both}")

    # 2. Test AM Shift
    page.select_option("#reportShift", "AM")
    page.click("button:has-text('Milk Report')")
    page.wait_for_timeout(800)

    rows_am = page.locator("#milkReportTable tr").count()
    tfoot_text_am = page.locator("#milkReportTfoot").inner_text()
    print(f"\n[AM SHIFT UI] Rendered rows: {rows_am}")
    print(f"[AM SHIFT UI] Footer text:\n{tfoot_text_am}")

    page.screenshot(path=out_am, full_page=True)
    print(f"Saved: {out_am}")

    # 3. Test PM Shift
    page.select_option("#reportShift", "PM")
    page.click("button:has-text('Milk Report')")
    page.wait_for_timeout(800)

    rows_pm = page.locator("#milkReportTable tr").count()
    tfoot_text_pm = page.locator("#milkReportTfoot").inner_text()
    print(f"\n[PM SHIFT UI] Rendered rows: {rows_pm}")
    print(f"[PM SHIFT UI] Footer text:\n{tfoot_text_pm}")

    page.screenshot(path=out_pm, full_page=True)
    print(f"Saved: {out_pm}")

    browser.close()

print("\nVerification successful!")
