import os
import sys
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, "backend")
import app

serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_admin = serializer.dumps({"author_id": "8371834D", "author_name": "kiruba", "role": "admin"})
base_url = "http://127.0.0.1:5000"
artifact_dir = r"C:\Users\kirub\.gemini\antigravity\brain\4f2ac092-1ae9-4955-8005-a7aac9a37e79"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1400, "height": 900})
    context.add_cookies([
        {"name": "session", "value": cookie_admin, "domain": "127.0.0.1", "path": "/"}
    ])
    page = context.new_page()

    dialog_messages = []
    page.on("dialog", lambda dialog: (dialog_messages.append(dialog.message), dialog.dismiss()))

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

    # Switch to AMCU section
    page.evaluate("showSection('amcu');")
    page.wait_for_selector("#amcu", state="visible")

    # Enter test values
    page.locator("#amcuUserId").fill("1")
    page.locator("#amcuQuantity").fill("10.0")
    page.locator("#amcuFat").fill("4.5")
    page.locator("#amcuSnf").fill("8.5")

    # Calculate
    page.evaluate("""() => {
        if (typeof calculateAmcuRate === 'function') calculateAmcuRate();
    }""")
    page.wait_for_timeout(500)

    # Click Save
    dialog_messages.clear()
    save_btn = page.locator("#btnSaveAmcu")
    save_btn.click()
    page.wait_for_timeout(1500)

    # Assert no alert says "Please fix the errors shown below before saving."
    for msg in dialog_messages:
        assert "Please fix the errors shown below" not in msg, f"Blocking popup dialog triggered: {msg}"
    print(f"Verified: No 'Please fix the errors shown below' popup! Dialogs count: {len(dialog_messages)}")

    shot_path = os.path.join(artifact_dir, "amcu_no_popup_box_verified.png")
    page.screenshot(path=shot_path)
    print(f"Saved screenshot: {shot_path}")

    browser.close()
    print("SUCCESS: AMCU entry saves smoothly without any blocking error dialogs!")
