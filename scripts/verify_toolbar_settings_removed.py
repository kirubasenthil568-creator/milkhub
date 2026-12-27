# scripts/verify_toolbar_settings_removed.py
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
screenshot_path = os.path.join(artifact_dir, "amcu_toolbar_settings_button_removed.png")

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
    page.evaluate("if (typeof showSection === 'function') showSection('amcu');")
    page.wait_for_timeout(1000)

    # Verify that the green Settings button in the toolbar is GONE
    toolbar_settings_btn = page.locator(".amcu-toolbar button:has-text('Settings')")
    assert toolbar_settings_btn.count() == 0, "Toolbar Settings button should be removed"
    print("Verified: Green Settings button in toolbar is successfully removed!")

    # Verify that the top header gear button is still present and opens settings modal
    gear_btn = page.locator(".amcu-header-bar button.auto-style-743cc6")
    assert gear_btn.is_visible(), "Top header gear button should remain visible"
    print("Verified: Top header gear button is visible!")

    gear_btn.click()
    page.wait_for_timeout(500)
    modal = page.locator("#amcuSettingsModal")
    assert modal.is_visible(), "AMCU settings modal should open from top gear icon"
    print("Verified: AMCU Settings modal opens properly from top gear icon!")

    # Close modal
    page.locator("#amcuSettingsModal .modal-close-btn").first.click()
    page.wait_for_timeout(500)

    page.screenshot(path=screenshot_path)
    print(f"Saved screenshot: {screenshot_path}")

    browser.close()
    print("ALL CHECKS PASSED SUCCESSFULLY!")
