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

    # 1. Switch to Profiles section -> Add User tab
    page.evaluate("showSection('authorProfilesSection'); switchProfilesTab('members');")
    page.wait_for_timeout(600)

    # 2. Check the password input and eye toggle button
    pwd_wrap = page.locator(".pwd-input-wrap")
    assert pwd_wrap.is_visible(), "Password input wrapper should be visible"

    pwd_input = page.locator("#nav_pwd")
    assert pwd_input.is_visible()
    assert pwd_input.get_attribute("type") == "password"

    eye_btn = pwd_wrap.locator(".password-toggle-btn")
    assert eye_btn.is_visible(), "Eye toggle button must be visible"

    # Verify button dimensions and icon rendering
    btn_info = page.evaluate("""() => {
        const btn = document.querySelector('.pwd-input-wrap .password-toggle-btn');
        const icon = btn.querySelector('i');
        const btnRect = btn.getBoundingClientRect();
        const iconRect = icon.getBoundingClientRect();
        const beforeStyle = window.getComputedStyle(icon, '::before');
        return {
            btnWidth: btnRect.width,
            btnHeight: btnRect.height,
            iconWidth: iconRect.width,
            iconHeight: iconRect.height,
            iconClass: icon.className,
            content: beforeStyle.content,
            fontFamily: beforeStyle.fontFamily
        };
    }""")
    print("Initial Eye Button Info:", btn_info)
    assert btn_info["btnWidth"] >= 30, f"Button width should be at least 30px, got {btn_info['btnWidth']}"
    assert btn_info["iconWidth"] > 0, f"Icon must have non-zero width, got {btn_info['iconWidth']}"
    assert "fa-eye" in btn_info["iconClass"]
    assert "Font Awesome" in btn_info["fontFamily"]
    print("✓ Eye icon is correctly loaded and rendered via FontAwesome!")

    # 3. Enter password and take screenshot in masked state
    pwd_input.fill("KirubaAdmin@2026")
    page.wait_for_timeout(300)

    shot_masked = os.path.join(artifact_dir, "eye_option_password_masked_verified.png")
    pwd_wrap.screenshot(path=shot_masked)
    print(f"Captured masked screenshot: {shot_masked}")

    # 4. Click the eye button to reveal password
    eye_btn.click()
    page.wait_for_timeout(400)

    assert pwd_input.get_attribute("type") == "text", "Password input type should change to 'text'"
    assert "fa-eye-slash" in eye_btn.locator("i").get_attribute("class"), "Icon should change to 'fa-eye-slash'"
    assert eye_btn.get_attribute("title") == "Hide Password"

    shot_revealed = os.path.join(artifact_dir, "eye_option_password_revealed_verified.png")
    pwd_wrap.screenshot(path=shot_revealed)
    print(f"Captured revealed screenshot: {shot_revealed}")

    # 5. Click the eye button again to re-mask password
    eye_btn.click()
    page.wait_for_timeout(400)

    assert pwd_input.get_attribute("type") == "password", "Password input type should revert to 'password'"
    assert "fa-eye" in eye_btn.locator("i").get_attribute("class"), "Icon should revert to 'fa-eye'"
    assert eye_btn.get_attribute("title") == "Show Password"
    print("✓ Eye button toggle functionality verified in both directions!")

    # Also capture full Add User card screenshot showing the eye button
    add_user_card = page.locator(".auto-style-c3adc4")
    shot_full_card = os.path.join(artifact_dir, "add_user_card_eye_option_verified.png")
    add_user_card.screenshot(path=shot_full_card)
    print(f"Captured Add User Card: {shot_full_card}")

    browser.close()
    print("=== ALL EYE OPTION TESTS PASSED SUCCESSFULLY! ===")
