import os
import sys
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, "backend")
import app

serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_val = serializer.dumps({"author_id": "8371834D", "author_name": "kiruba", "role": "admin"})
base_url = "http://127.0.0.1:5000"

artifact_dir = r"C:\Users\kirub\.gemini\antigravity\brain\4f2ac092-1ae9-4955-8005-a7aac9a37e79"
os.makedirs(artifact_dir, exist_ok=True)
screenshot_path = os.path.join(artifact_dir, "amcu_no_popup_box_verified.png")

dialog_events = []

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

    def handle_dialog(dialog):
        print(f"UNEXPECTED DIALOG POPUP: {dialog.type} - {dialog.message}")
        dialog_events.append({"type": dialog.type, "message": dialog.message})
        dialog.accept()

    page.on("dialog", handle_dialog)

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

    # Show AMCU collection section
    page.evaluate("""() => {
        if (typeof showSection === 'function') {
            showSection('amcu');
        }
    }""")
    page.wait_for_timeout(1000)

    # Fill in an entry with low FAT (e.g. 2.8 for Cow) and low CLR (e.g. 22)
    # Previously, this triggered `data.has_errors: true` and popped up:
    # "Please fix the errors shown below before saving."
    page.fill("#amcuUserId", "1")
    page.fill("#amcuQuantity", "10.5")
    page.fill("#amcuFat", "2.8")
    page.fill("#amcuClr", "22")
    page.wait_for_timeout(500)

    # Trigger price calculation
    page.evaluate("""() => {
        if (typeof calculateAmcuPrice === 'function') {
            calculateAmcuPrice();
        }
    }""")
    page.wait_for_timeout(500)

    # Click the Add / Save AMCU button
    page.locator("#btnSaveAmcu").click()
    page.wait_for_timeout(1500)

    # Check that NO dialog / popup box was opened
    assert len(dialog_events) == 0, f"Expected 0 dialog popups, but got: {dialog_events}"
    print("VERIFIED: Zero browser dialog popups appeared when saving AMCU record!")

    # Check that toast container or toast message exists
    toast = page.locator("#mhGlobalToastContainer")
    print(f"Toast container exists: {toast.count() > 0}")

    page.screenshot(path=screenshot_path)
    print(f"Saved screenshot: {screenshot_path}")

    browser.close()
    print("ALL AMCU POPUP REMOVAL CHECKS PASSED SUCCESSFULLY!")
