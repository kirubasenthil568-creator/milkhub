import os
import sys
from playwright.sync_api import sync_playwright

sys.path.insert(0, 'backend')
import app

# Generate signed session cookie for farmer 1001
serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_val = serializer.dumps({'user_id': '1001', 'author_id': '8371834D', 'user_name': 'karthick', 'role': 'farmer'})

BASE_URL = os.getenv("APP_URL", "http://127.0.0.1:5000")

def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1280, "height": 900})
        context.add_cookies([{'name': 'session', 'value': cookie_val, 'domain': '127.0.0.1', 'path': '/'}])
        page = context.new_page()

        # Seed localStorage on index first
        page.goto(f"{BASE_URL}/index.html")
        page.evaluate("""() => {
            localStorage.clear();
            sessionStorage.clear();
            localStorage.setItem("user_id", "1001");
            localStorage.setItem("user_name", "karthick");
            localStorage.setItem("author_id", "8371834D");
            localStorage.setItem("milk_center_name", "Kiruba Dairy Collection Center");
            localStorage.setItem("role", "farmer");
        }""")

        # Listen for any unexpected alerts
        alerts_detected = []
        page.on("dialog", lambda dialog: (alerts_detected.append(dialog.message), print(f"[DIALOG] {dialog.type}: {dialog.message}"), dialog.accept()))
        page.on("pageerror", lambda err: print(f"[PAGEERROR] {err}"))

        # Step 2: Open user.html
        print("Opening user.html...")
        page.goto(f"{BASE_URL}/user.html")
        page.wait_for_timeout(1000)

        # Step 3: Switch to Report tab
        print("Switching to Report tab...")
        page.evaluate("showUserSection('reportSection')")
        page.wait_for_timeout(500)

        # Step 4: Fill fromDate and toDate
        print("Filling date inputs: from 2026-10-10 to 2026-10-28...")
        page.fill("#fromDate", "2026-10-10")
        page.fill("#toDate", "2026-10-28")

        # Step 5: Click Milk Report button
        print("Clicking Milk Report...")
        page.click("button:has-text('Milk Report')")
        page.wait_for_timeout(1000)

        # Verify no alerts were fired
        print("Alerts triggered:", alerts_detected)
        assert len(alerts_detected) == 0, f"Unexpected alert triggered: {alerts_detected}"

        # Check weeklyTable row count
        rows = page.locator("#weeklyTable tr")
        row_count = rows.count()
        print(f"Weekly milk table row count: {row_count}")
        assert row_count > 0, "No rows found in weeklyTable"

        total_milk = page.locator("#totalMilk").inner_text()
        total_amount = page.locator("#totalAmount").inner_text()
        print(f"Total Milk: {total_milk} L, Total Amount: Rs. {total_amount}")

        # Capture screenshot of Milk Report
        os.makedirs("reports/screenshots", exist_ok=True)
        shot_path_milk = "reports/screenshots/12_farmer_milk_report_fixed.png"
        page.screenshot(path=shot_path_milk)
        print(f"Saved screenshot: {shot_path_milk}")

        # Step 6: Click Feed Report button
        print("Clicking Feed Report...")
        page.click("button:has-text('Feed Report')")
        page.wait_for_timeout(1000)

        feed_rows = page.locator("#weeklyFeedTable tr")
        feed_row_count = feed_rows.count()
        print(f"Weekly feed table row count: {feed_row_count}")

        total_feed_qty = page.locator("#totalFeedQty").inner_text()
        total_feed_amt = page.locator("#totalFeedAmt").inner_text()
        print(f"Total Feed Qty: {total_feed_qty}, Total Feed Amt: Rs. {total_feed_amt}")

        shot_path_feed = "reports/screenshots/13_farmer_feed_report_fixed.png"
        page.screenshot(path=shot_path_feed)
        print(f"Saved screenshot: {shot_path_feed}")

        # Step 7: Verify receipt download for record 252
        print("Testing download_receipt/252 via browser context...")
        receipt_resp = context.request.get(f"{BASE_URL}/download_receipt/252")
        print("Receipt status:", receipt_resp.status)
        print("Receipt content-type:", receipt_resp.headers.get("content-type"))
        assert receipt_resp.status == 200
        assert "application/pdf" in receipt_resp.headers.get("content-type", "")
        body = receipt_resp.body()
        assert body.startswith(b"%PDF")
        print(f"Receipt PDF verified successfully ({len(body)} bytes)!")

        browser.close()
        print("\nALL VERIFICATIONS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    run()
