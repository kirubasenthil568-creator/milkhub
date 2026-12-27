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

    # 1. Open memberDetailsModal
    page.evaluate("openMemberFullDetailsModal('1001');")
    page.wait_for_timeout(500)

    modal = page.locator("#memberDetailsModal")
    assert modal.is_visible(), "Modal should be visible"
    card = page.locator(".member-details-modal-card")
    assert card.is_visible(), "Modal card should be visible"

    # Get bounding boxes
    card_box = card.bounding_box()
    close_btn = page.locator("#memberDetailsModal .cert-modal-close")
    assert close_btn.is_visible(), "Top-right close button must be visible"
    close_box = close_btn.bounding_box()

    print(f"Card bounding box: x={card_box['x']}, y={card_box['y']}, w={card_box['width']}, h={card_box['height']}")
    print(f"Close button bounding box: x={close_box['x']}, y={close_box['y']}, w={close_box['width']}, h={close_box['height']}")

    # Assert close button is inside the card's top right corner
    card_right = card_box['x'] + card_box['width']
    assert card_box['x'] <= close_box['x'] <= card_right, "Close button must be horizontally within the card"
    assert card_box['y'] <= close_box['y'] <= card_box['y'] + 50, "Close button must be near the top of the card"
    assert (card_right - (close_box['x'] + close_box['width'])) < 40, "Close button must be in the top-right corner"

    # Take screenshot of the modal with close button in top right
    shot_path = os.path.join(artifact_dir, "member_modal_close_button_verified.png")
    page.screenshot(path=shot_path)
    print(f"Captured screenshot to: {shot_path}")

    # 2. Test clicking the top-right close button
    close_btn.click()
    page.wait_for_timeout(400)
    assert not modal.is_visible(), "Modal should close when top-right close button is clicked"
    print("TEST 1 PASSED: Top-right close button closed the modal successfully!")

    # 3. Test footer close button
    page.evaluate("openMemberFullDetailsModal('1001');")
    page.wait_for_timeout(400)
    assert modal.is_visible()
    footer_close = page.locator("#memberDetailsModal button").filter(has_text="Close")
    assert footer_close.is_visible()
    footer_close.click()
    page.wait_for_timeout(400)
    assert not modal.is_visible(), "Modal should close when footer close button is clicked"
    print("TEST 2 PASSED: Footer close button closed the modal successfully!")

    # 4. Test ESC key
    page.evaluate("openMemberFullDetailsModal('1001');")
    page.wait_for_timeout(400)
    assert modal.is_visible()
    page.keyboard.press("Escape")
    page.wait_for_timeout(400)
    assert not modal.is_visible(), "Modal should close when Escape key is pressed"
    print("TEST 3 PASSED: Escape key closed the modal successfully!")

    browser.close()
    print("=== ALL CLOSE BUTTON TESTS PASSED SUCCESSFULLY! ===")
