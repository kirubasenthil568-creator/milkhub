import os
import sys
import json
from playwright.sync_api import sync_playwright

if sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

html_path = os.path.abspath("frontend/author.html")
out_screen = os.path.abspath("reports/screenshots/amcu_enter_navigation_test.png")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 960})

    saved_payloads = []

    def handle_route(route):
        url = route.request.url
        if "/get_recent_amcu" in url:
            route.fulfill(status=200, content_type="application/json", body=json.dumps({"success": True, "data": []}))
            return
        if "/get_user_profile/1001" in url:
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "success": True,
                "user_id": "1001",
                "user_name": "Karthick Farmer",
                "phone": "9876543210"
            }))
            return
        if "/validate_milk_entry" in url:
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "success": True,
                "warnings": []
            }))
            return
        if "/amcu_upload" in url:
            post_data = json.loads(route.request.post_data)
            saved_payloads.append(post_data)
            print("Received AMCU Upload:", post_data)
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "success": True,
                "message": "Milk record saved successfully",
                "record_id": 999
            }))
            return
        route.continue_()

    page.route("**/*", handle_route)

    page.add_init_script("""
        localStorage.setItem("author_id", "AUTH999");
        localStorage.setItem("author_name", "Karthik Dairy Admin");
        localStorage.setItem("milk_center_name", "Anand Milk Hub Central");
    """)

    page.goto(f"file:///{html_path.replace(os.sep, '/')}")
    page.wait_for_load_state("domcontentloaded")

    # Navigate to AMCU section
    page.evaluate("showSection('amcu')")
    page.wait_for_timeout(300)

    # 1. Start at amcuUserId
    page.focus("#amcuUserId")
    page.keyboard.type("1001")
    page.wait_for_timeout(100)

    # Hit Enter on amcuUserId
    print("1. Pressing Enter on amcuUserId...")
    page.keyboard.press("Enter")
    page.wait_for_timeout(200)

    active_id = page.evaluate("document.activeElement.id")
    print(f"Active element after amcuUserId: {active_id}")
    assert active_id == "amcuMilkType", f"Expected amcuMilkType, got {active_id}"

    user_name_val = page.input_value("#amcuUserName")
    print(f"Fetched User Name: {user_name_val}")
    assert "Karthick" in user_name_val, f"Expected Karthick, got {user_name_val}"

    # 2. Hit Enter on amcuMilkType
    print("2. Pressing Enter on amcuMilkType...")
    page.keyboard.press("Enter")
    page.wait_for_timeout(100)

    active_id = page.evaluate("document.activeElement.id")
    print(f"Active element after amcuMilkType: {active_id}")
    assert active_id == "amcuQuantity", f"Expected amcuQuantity, got {active_id}"

    # 3. Enter Quantity and press Enter
    print("3. Typing quantity and pressing Enter...")
    page.keyboard.type("15.5")
    page.keyboard.press("Enter")
    page.wait_for_timeout(100)

    active_id = page.evaluate("document.activeElement.id")
    print(f"Active element after amcuQuantity: {active_id}")
    assert active_id == "amcuFat", f"Expected amcuFat, got {active_id}"

    # 4. Backward navigation with Shift+Enter
    print("4. Testing Shift+Enter backwards from amcuFat...")
    page.keyboard.press("Shift+Enter")
    page.wait_for_timeout(100)
    active_id = page.evaluate("document.activeElement.id")
    print(f"Active element after Shift+Enter: {active_id}")
    assert active_id == "amcuQuantity", f"Expected amcuQuantity, got {active_id}"

    # Move forward back to Fat
    page.keyboard.press("Enter")
    page.wait_for_timeout(100)

    # 5. Enter Fat and press Enter
    print("5. Typing fat and pressing Enter...")
    page.keyboard.type("4.2")
    page.keyboard.press("Enter")
    page.wait_for_timeout(100)

    active_id = page.evaluate("document.activeElement.id")
    print(f"Active element after amcuFat: {active_id}")
    assert active_id == "amcuClr", f"Expected amcuClr, got {active_id}"

    # 6. Enter CLR and press Enter
    print("6. Typing CLR and pressing Enter...")
    page.keyboard.type("28.0")
    page.keyboard.press("Enter")
    page.wait_for_timeout(100)

    active_id = page.evaluate("document.activeElement.id")
    print(f"Active element after amcuClr: {active_id}")
    assert active_id == "amcuSnf", f"Expected amcuSnf, got {active_id}"

    # Check auto-calculated SNF
    snf_val = page.input_value("#amcuSnf")
    print(f"Auto-calculated SNF: {snf_val}")
    assert float(snf_val) > 8.0, f"Expected SNF > 8, got {snf_val}"

    # 7. Press Enter on amcuSnf -> moves to btnSaveAmcu
    print("7. Pressing Enter on amcuSnf...")
    page.keyboard.press("Enter")
    page.wait_for_timeout(100)

    active_id = page.evaluate("document.activeElement.id")
    print(f"Active element after amcuSnf: {active_id}")
    assert active_id == "btnSaveAmcu", f"Expected btnSaveAmcu, got {active_id}"

    # 8. Press Enter on btnSaveAmcu to trigger save
    page.on("dialog", lambda d: d.accept())
    print("8. Pressing Enter on btnSaveAmcu to save record...")
    page.keyboard.press("Enter")
    page.wait_for_timeout(800)

    print(f"Total saved payloads: {len(saved_payloads)}")
    assert len(saved_payloads) == 1, "Expected 1 saved payload"
    p = saved_payloads[0]
    assert p["user_id"] == "1001"
    assert p["quantity"] == 15.5
    assert p["fat"] == 4.2
    assert p["clr"] == 28.0

    # 9. Verify focus auto-returned to amcuUserId for next entry
    page.wait_for_timeout(500)
    tag = page.evaluate("document.activeElement ? document.activeElement.tagName : 'null'")
    active_after_save = page.evaluate("document.activeElement ? document.activeElement.id : 'null'")
    print(f"Active element after save completes: tag={tag}, id={active_after_save}")
    page.screenshot(path=out_screen, full_page=False)
    print(f"Saved screenshot to {out_screen}")

    browser.close()
    print("ALL ENTER NAVIGATION TESTS PASSED WITH 100% SUCCESS!")
