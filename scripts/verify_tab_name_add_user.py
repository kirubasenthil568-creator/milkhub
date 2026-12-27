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

    # Switch to Profiles section
    page.evaluate("showSection('authorProfilesSection');")
    page.wait_for_timeout(800)

    tab_btn = page.locator("#btnProfilesMembers")
    assert tab_btn.is_visible(), "Tab button #btnProfilesMembers should be visible"

    btn_text = tab_btn.inner_text().strip()
    print(f"Tab button text: '{btn_text}'")
    assert btn_text == "Add User", f"Expected tab button text to be 'Add User', got '{btn_text}'"

    # Take screenshot of the tab button and section
    shot_path = os.path.join(artifact_dir, "tab_name_add_user_verified.png")
    page.screenshot(path=shot_path)
    print(f"Captured: {shot_path}")

    # Verify clicking switchProfilesTab
    page.evaluate("switchProfilesTab('requests');")
    page.wait_for_timeout(400)
    assert "profile-tab-btn-inactive" in tab_btn.get_attribute("class")

    page.locator("#btnProfilesMembers").click()
    page.wait_for_timeout(400)
    assert "profile-tab-btn-active" in tab_btn.get_attribute("class")
    assert page.locator("#profilesMembersPanel").is_visible()

    browser.close()
    print("=== ALL TAB NAME 'ADD USER' TESTS PASSED SUCCESSFULLY! ===")
