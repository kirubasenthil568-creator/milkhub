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

    # 1. Switch to Profiles section
    page.evaluate("showSection('authorProfilesSection');")
    page.wait_for_timeout(600)

    # Verify all 3 tabs are present in order
    tabs = page.locator(".profile-tabs-wrapper button")
    assert tabs.count() == 3, f"Expected 3 tabs, got {tabs.count()}"

    t0_text = tabs.nth(0).inner_text().strip()
    t1_text = tabs.nth(1).inner_text().strip()
    t2_text = tabs.nth(2).inner_text().strip()
    print(f"Tabs in order: ['{t0_text}', '{t1_text}', '{t2_text}']")

    assert "Add User" in t0_text, f"Tab 0 should be 'Add User', got '{t0_text}'"
    assert "Cattle Register" in t1_text, f"Tab 1 should be 'Cattle Register', got '{t1_text}'"
    assert "Update Requests" in t2_text, f"Tab 2 should be 'Update Requests', got '{t2_text}'"

    # Verify Cattle Register tab is positioned to the left of Update Requests
    pos_cattle = tabs.nth(1).bounding_box()
    pos_requests = tabs.nth(2).bounding_box()
    print("Cattle tab pos:", pos_cattle)
    print("Requests tab pos:", pos_requests)
    assert pos_cattle["x"] < pos_requests["x"], "Cattle Register tab must be to the left of Update Requests"

    # 2. Click Cattle Register tab
    tabs.nth(1).click()
    page.wait_for_timeout(800)

    assert "profile-tab-btn-active" in tabs.nth(1).get_attribute("class")
    assert page.locator("#profilesCattlePanel").is_visible()
    assert page.locator("#authorAnimalsGrid").is_visible()

    shot_tab = os.path.join(artifact_dir, "relocated_cattle_tab_active_verified.png")
    page.screenshot(path=shot_tab)
    print(f"Captured: {shot_tab}")

    # 3. Open Member Details modal and verify "Open in Cattle Register" is removed
    page.evaluate("openMemberFullDetailsModal('1001');")
    page.wait_for_timeout(800)

    member_modal = page.locator("#memberDetailsModal")
    assert member_modal.is_visible()

    # Check button text in modal: should NOT contain "Open in Cattle Register"
    btn_cattle_in_modal = member_modal.locator("button:has-text('Open in Cattle Register')")
    assert btn_cattle_in_modal.count() == 0, "Button 'Open in Cattle Register' should be REMOVED from modal"
    print("✓ 'Open in Cattle Register' is confirmed removed from member details modal!")

    # Check that Add Animal button is present in modal
    add_btn_in_modal = member_modal.locator(".member-modal-btn-add")
    assert add_btn_in_modal.is_visible()
    print("✓ Add Animal button is cleanly visible in member details modal!")

    shot_modal = os.path.join(artifact_dir, "member_modal_no_open_cattle_btn_verified.png")
    page.screenshot(path=shot_modal)
    print(f"Captured: {shot_modal}")

    browser.close()
    print("=== ALL RELOCATED CATTLE TAB TESTS PASSED SUCCESSFULLY! ===")
