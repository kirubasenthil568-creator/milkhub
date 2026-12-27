# scripts/verify_real_approval_e2e.py
import os
import sys
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, "backend")
import app
get_db = app.get_db

serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_val = serializer.dumps({"author_id": "8371834D", "author_name": "kiruba", "role": "admin"})
base_url = "http://127.0.0.1:5000"

# 1. Insert a test pending cash advance request
con = get_db()
cur = con.cursor(dictionary=True)
cur.execute("""
    INSERT INTO farmer_requests (author_id, user_id, request_type, amount, status, note)
    VALUES ('8371834D', '1', 'CASH_ADVANCE', 500.00, 'PENDING', 'Test advance for popup verification')
""")
con.commit()
test_req_id = cur.lastrowid
print(f"Inserted test pending cash advance request with ID: {test_req_id}")

artifact_dir = r"C:\Users\kirub\.gemini\antigravity\brain\4f2ac092-1ae9-4955-8005-a7aac9a37e79"
screenshot_path = os.path.join(artifact_dir, "real_cash_advance_approved_no_popup.png")

try:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1400, "height": 950})
        context.add_cookies([
            {
                "name": "session",
                "value": cookie_val,
                "domain": "127.0.0.1",
                "path": "/",
            }
        ])
        page = context.new_page()

        dialogs_intercepted = []
        page.on("dialog", lambda d: (dialogs_intercepted.append((d.type, d.message)), d.accept()))

        page.goto(f"{base_url}/index.html")
        page.evaluate("""() => {
            localStorage.clear();
            localStorage.setItem("author_id", "8371834D");
            localStorage.setItem("author_name", "kiruba");
            localStorage.setItem("milk_center_name", "Kiruba Dairy Collection Center");
            localStorage.setItem("role", "admin");
        }""")

        page.goto(f"{base_url}/author.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1000)

        # Switch to Requests in Passbook
        page.evaluate("""() => {
            if (typeof showSection === 'function') {
                showSection('authorPassbookSection');
            }
            if (typeof initAuthorPassbook === 'function') {
                initAuthorPassbook();
            }
            if (typeof switchPortalTab === 'function') {
                switchPortalTab('requests');
            }
        }""")
        page.wait_for_timeout(2000)

        # Locate the approve button for test_req_id or any approve button
        approve_btn = page.locator(f"#authorPbRequestsTable tr:has-text('#{test_req_id}') button:has-text('Approve')")
        if not approve_btn.is_visible():
            # Fallback to the first approve button in the table
            approve_btn = page.locator("#authorPbRequestsTable button:has-text('Approve')").first

        assert approve_btn.is_visible(), "Approve button should be visible for pending request"
        
        # Click Approve
        print("Clicking Approve button...")
        approve_btn.click()
        page.wait_for_timeout(2000)

        # Verify NO prompt popup was triggered!
        print(f"All dialogs intercepted during click: {dialogs_intercepted}")
        for dtype, dmsg in dialogs_intercepted:
            assert dtype != "prompt", f"Found unwanted prompt dialog: {dmsg}"

        # Capture screenshot showing approved state / toast
        page.screenshot(path=screenshot_path)
        print(f"Saved screenshot: {screenshot_path}")

        browser.close()

    # Verify request status in DB
    cur.execute("SELECT status, admin_note FROM farmer_requests WHERE id = %s", (test_req_id,))
    row = cur.fetchone()
    print(f"DB Record after approval: {row}")
    assert row["status"] == "APPROVED", f"Expected APPROVED, got {row['status']}"
    assert row["admin_note"] == "Approved by Collection Center", f"Expected default note, got {row['admin_note']}"
    print("SUCCESS: Request was approved directly in DB with default note and ZERO prompt popups!")

finally:
    # Cleanup test request and any test cash advance debit created
    cur.execute("DELETE FROM farmer_requests WHERE id = %s", (test_req_id,))
    cur.execute("DELETE FROM advances WHERE author_id = '8371834D' AND request_id = %s", (test_req_id,))
    con.commit()
    con.close()
    print("Cleanup completed.")
