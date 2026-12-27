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

    # Track any native alert/prompt/confirm dialogs
    unexpected_dialogs = []
    page.on("dialog", lambda dialog: (unexpected_dialogs.append(f"{dialog.type}: {dialog.message}"), dialog.dismiss()))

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

    # 1. Open memberDetailsModal for member 1001
    page.evaluate("openMemberFullDetailsModal('1001');")
    page.wait_for_timeout(600)

    member_modal = page.locator("#memberDetailsModal")
    assert member_modal.is_visible(), "Member Details Modal should be visible"

    # 2. Find cattle card and click "Change Status"
    status_btn = page.locator("#memberDetailsModal .animal-btn-status").first
    assert status_btn.is_visible(), "Change Status button must be visible in cattle card"
    status_btn.click()
    page.wait_for_timeout(500)

    # Verify NO native prompt dialog was opened
    assert len(unexpected_dialogs) == 0, f"No native dialogs should appear, but got: {unexpected_dialogs}"

    # 3. Verify animalStatusModal is visible and properly layered
    status_modal = page.locator("#animalStatusModal")
    assert status_modal.is_visible(), "Animal Status Modal must be visible"

    # Take screenshot of the Animal Status Change modal open
    shot_path = os.path.join(artifact_dir, "status_modal_verified.png")
    page.screenshot(path=shot_path)
    print(f"Captured screenshot to: {shot_path}")

    # 4. Verify status pills
    pills = page.locator("#animalStatusModal .animal-status-pill-btn")
    count = pills.count()
    print(f"Status pills found: {count}")
    assert count >= 5, "Should have at least 5 status pills"

    # 5. Click 'SOLD' pill
    sold_pill = page.locator('#animalStatusModal .animal-status-pill-btn[data-status="SOLD"]')
    assert sold_pill.is_visible(), "SOLD pill must be visible"
    sold_pill.click()
    page.wait_for_timeout(200)
    assert "active" in (sold_pill.get_attribute("class") or ""), "SOLD pill must be active after click"

    # 6. Click 'Update Status' button
    submit_btn = page.locator("#btnSubmitAnimalStatus")
    assert submit_btn.is_visible(), "Update Status button must be visible"
    submit_btn.click()
    page.wait_for_timeout(800)

    # Verify again NO native alert appeared
    assert len(unexpected_dialogs) == 0, f"No alert dialogs should appear on update, but got: {unexpected_dialogs}"

    # Verify status modal closed
    assert not status_modal.is_visible(), "Animal status modal should close after submit"

    # Take screenshot of member details modal with updated status
    shot_path_updated = os.path.join(artifact_dir, "status_updated_verified.png")
    page.screenshot(path=shot_path_updated)
    print(f"Captured updated card screenshot to: {shot_path_updated}")

    browser.close()
    print("=== E2E STATUS MODAL TEST COMPLETED SUCCESSFULLY! ===")
