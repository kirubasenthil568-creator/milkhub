import os
import sys
import time
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, "backend")
import app

base_url = "http://127.0.0.1:5000"
artifact_dir = r"C:\Users\kirub\.gemini\antigravity\brain\4f2ac092-1ae9-4955-8005-a7aac9a37e79"
os.makedirs(artifact_dir, exist_ok=True)

serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_admin = serializer.dumps({
    "author_id": "4FE3E10A",
    "author_name": "kiruba",
    "role": "admin"
})

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1400, "height": 900})
    context.add_cookies([
        {"name": "session", "value": cookie_admin, "domain": "127.0.0.1", "path": "/"}
    ])

    page = context.new_page()
    page.on("dialog", lambda d: d.accept())
    page.on("console", lambda msg: print(f"[CONSOLE] {msg.type}: {msg.text}"))
    page.on("pageerror", lambda err: print(f"[PAGE ERROR] {err}"))

    # Initial page visit to set localStorage credentials
    page.goto(f"{base_url}/author.html")
    page.evaluate("""() => {
        localStorage.clear();
        localStorage.setItem("author_id", "4FE3E10A");
        localStorage.setItem("author_name", "kiruba");
        localStorage.setItem("milk_center_name", "Kiruba Dairy Collection Center");
        localStorage.setItem("role", "admin");
    }""")

    # Navigate to author dashboard with credentials
    page.goto(f"{base_url}/author.html")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(600)
    print("Loaded author dashboard successfully at:", page.url)

    # 1. Switch to Disputes Section
    print("Navigating to Central Dispute Inbox...")
    page.evaluate("showSection('disputesSection'); loadAdminDisputes();")
    page.wait_for_timeout(1000)

    # 2. Check disputes table rows
    rows = page.locator("#disputesTbody tr")
    rowCount = rows.count()
    print(f"Disputes table rows loaded: {rowCount}")
    assert rowCount > 0, "Expected at least 1 dispute row in table"

    # 3. Locate 'View Edit Audit' button
    audit_btn = page.locator("button:has-text('View Edit Audit')").first
    assert audit_btn.is_visible(), "View Edit Audit button should be visible"
    print("Found 'View Edit Audit' button!")

    # 4. Click 'View Edit Audit' button
    print("Clicking 'View Edit Audit' button...")
    audit_btn.click()
    page.wait_for_timeout(800)

    # 5. Assert modal is visible
    modal = page.locator("#auditTrailModal")
    display_style = modal.evaluate("el => window.getComputedStyle(el).display")
    print(f"Modal display style: {display_style}")
    assert display_style == "flex", f"Expected modal display to be 'flex', got '{display_style}'"

    # 6. Verify audit content in modal
    audit_content = page.locator("#userAuditHistoryBox").inner_text()
    print(f"Audit Content:\n{audit_content}")
    assert "Record #18" in audit_content, "Expected 'Record #18' in audit header"
    assert "fat" in audit_content or "quantity" in audit_content, "Expected logged fields in audit history"

    # 7. Capture screenshot of opened modal
    shot_path = os.path.join(artifact_dir, "view_edit_audit_modal_verified.png")
    page.screenshot(path=shot_path)
    print(f"Captured screenshot to: {shot_path}")

    # 8. Test closing via header close button (X)
    close_x = modal.locator(".auto-style-432b50").first
    print("Testing header close (X) button...")
    close_x.click()
    page.wait_for_timeout(400)
    assert modal.evaluate("el => window.getComputedStyle(el).display") == "none", "Modal should be closed after clicking X"
    print("Modal successfully closed via X button.")

    # 9. Re-open and test bottom 'Close' button
    print("Re-opening modal to test footer Close button...")
    audit_btn.click()
    page.wait_for_timeout(500)
    assert modal.evaluate("el => window.getComputedStyle(el).display") == "flex"

    close_footer_btn = modal.locator("button:has-text('Close')").first
    close_footer_btn.click()
    page.wait_for_timeout(400)
    assert modal.evaluate("el => window.getComputedStyle(el).display") == "none", "Modal should be closed after clicking footer Close"
    print("Modal successfully closed via footer Close button.")

    # 10. Re-open and test Escape key dismissal
    print("Re-opening modal to test Escape key dismissal...")
    audit_btn.click()
    page.wait_for_timeout(500)
    assert modal.evaluate("el => window.getComputedStyle(el).display") == "flex"

    page.keyboard.press("Escape")
    page.wait_for_timeout(400)
    assert modal.evaluate("el => window.getComputedStyle(el).display") == "none", "Modal should close on Escape"
    print("Modal successfully closed via Escape key.")

    browser.close()
    print("\n=== ALL VIEW EDIT AUDIT VERIFICATION CHECKS PASSED PERFECTLY! ===")
