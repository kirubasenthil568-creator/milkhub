import os
import sys
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, "backend")
import app

base_url = "http://127.0.0.1:5000"
artifact_dir = r"C:\Users\kirub\.gemini\antigravity\brain\4f2ac092-1ae9-4955-8005-a7aac9a37e79"
os.makedirs(artifact_dir, exist_ok=True)

serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_admin = serializer.dumps({
    "author_id": "8371834D",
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

    page.goto(f"{base_url}/author.html")
    page.evaluate("""() => {
        localStorage.clear();
        localStorage.setItem("author_id", "8371834D");
        localStorage.setItem("author_name", "kiruba");
        localStorage.setItem("milk_center_name", "Kiruba Dairy Collection Center");
        localStorage.setItem("role", "admin");
    }""")
    page.goto(f"{base_url}/author.html")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(600)

    # 1. Switch to AMCU section
    page.evaluate("showSection('amcu'); loadRecentAmcu();")
    page.wait_for_timeout(800)

    # 2. Check AMCU history table
    rows = page.locator("#amcuHistoryTable tr")
    count = rows.count()
    print(f"AMCU history rows loaded: {count}")
    assert count > 0, "Expected at least 1 record in AMCU history table"

    # 3. Assert NO 'Edit' button exists in #amcuHistoryTable
    edit_buttons = page.locator("#amcuHistoryTable button").filter(has_text="Edit")
    edit_count = edit_buttons.count()
    print(f"Edit buttons found in AMCU history table: {edit_count}")
    assert edit_count == 0, f"Expected 0 Edit buttons in AMCU, found {edit_count}"

    # 4. Assert Print button exists in #amcuHistoryTable
    print_buttons = page.locator("#amcuHistoryTable button").filter(has_text="Print")
    print_count = print_buttons.count()
    print(f"Print buttons found in AMCU history table: {print_count}")
    assert print_count > 0, "Expected Print button to exist"

    # Take screenshot of AMCU history table
    shot_path = os.path.join(artifact_dir, "amcu_no_edit_btn_verified.png")
    page.screenshot(path=shot_path)
    print(f"Captured screenshot to: {shot_path}")

    browser.close()
    print("=== AMCU EDIT BUTTON REMOVAL TEST PASSED! ===")
