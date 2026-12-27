import os
import sys
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, "backend")
import app

serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_admin = serializer.dumps({"author_id": "AUTH_DEMO_SEC", "author_name": "Demo Admin", "role": "admin"})
base_url = "http://127.0.0.1:5000"
artifact_dir = r"C:\Users\kirub\.gemini\antigravity\brain\4f2ac092-1ae9-4955-8005-a7aac9a37e79"
os.makedirs(artifact_dir, exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)

    # ----------------------------------------------------
    # TEST 1: Login page password toggle
    # ----------------------------------------------------
    page_login = browser.new_page(viewport={"width": 1280, "height": 800})
    page_login.goto(f"{base_url}/index.html")
    page_login.wait_for_load_state("networkidle")

    # Enter password
    page_login.fill("#login_pass", "SecretPassword123")
    assert page_login.locator("#login_pass").get_attribute("type") == "password"

    # Click toggle
    page_login.click(".login-pwd-toggle")
    assert page_login.locator("#login_pass").get_attribute("type") == "text"
    assert "fa-eye-slash" in page_login.locator(".login-pwd-toggle i").get_attribute("class")

    # Click toggle again to hide
    page_login.click(".login-pwd-toggle")
    assert page_login.locator("#login_pass").get_attribute("type") == "password"
    assert "fa-eye" in page_login.locator(".login-pwd-toggle i").get_attribute("class")

    login_shot = os.path.join(artifact_dir, "password_security_login_toggle.png")
    page_login.screenshot(path=login_shot)
    print("PASS 1: Login password visibility toggle verified!")

    # ----------------------------------------------------
    # TEST 2: Author Signup real-time STRONGEST password meter & checklist
    # ----------------------------------------------------
    page_signup = browser.new_page(viewport={"width": 1280, "height": 850})
    page_signup.goto(f"{base_url}/author_signup.html")
    page_signup.wait_for_load_state("networkidle")

    # Verify Admin Security Policy Notice is visible
    assert page_signup.locator(".admin-policy-banner").is_visible()
    assert "Admin Strong Password Policy" in page_signup.locator(".admin-policy-banner").inner_text()

    # 1. Type weak password ("abc")
    page_signup.fill("#password", "abc")
    page_signup.wait_for_timeout(200)
    assert page_signup.locator("#pwdStrengthText").inner_text() == "Weak"
    assert "met" not in page_signup.locator("#reqLength").get_attribute("class")
    assert "met" not in page_signup.locator("#reqUpper").get_attribute("class")
    assert "met" in page_signup.locator("#reqLower").get_attribute("class")
    assert "met" not in page_signup.locator("#reqNumber").get_attribute("class")
    assert "met" not in page_signup.locator("#reqSpecial").get_attribute("class")

    # 2. Type password with uppercase + lowercase + number ("Pass1234") -> missing special
    page_signup.fill("#password", "Pass1234")
    page_signup.wait_for_timeout(200)
    assert "1 missing" in page_signup.locator("#pwdStrengthText").inner_text()
    assert "met" in page_signup.locator("#reqLength").get_attribute("class")
    assert "met" in page_signup.locator("#reqUpper").get_attribute("class")
    assert "met" in page_signup.locator("#reqLower").get_attribute("class")
    assert "met" in page_signup.locator("#reqNumber").get_attribute("class")
    assert "met" not in page_signup.locator("#reqSpecial").get_attribute("class")

    # 3. Type STRONGEST password ("MilkHub@2026!") with all 5 satisfied!
    page_signup.fill("#password", "MilkHub@2026!")
    page_signup.wait_for_timeout(200)
    assert "Strongest" in page_signup.locator("#pwdStrengthText").inner_text()
    assert "met" in page_signup.locator("#reqLength").get_attribute("class")
    assert "met" in page_signup.locator("#reqUpper").get_attribute("class")
    assert "met" in page_signup.locator("#reqLower").get_attribute("class")
    assert "met" in page_signup.locator("#reqNumber").get_attribute("class")
    assert "met" in page_signup.locator("#reqSpecial").get_attribute("class")

    signup_shot = os.path.join(artifact_dir, "admin_signup_strongest_meter_verified.png")
    page_signup.screenshot(path=signup_shot)
    print("PASS 2: Author Signup real-time 5-criteria STRONGEST password meter verified!")

    # ----------------------------------------------------
    # TEST 3: Admin Member Registration "Suggest Password" button
    # ----------------------------------------------------
    context_admin = browser.new_context(viewport={"width": 1400, "height": 900})
    context_admin.add_cookies([
        {"name": "session", "value": cookie_admin, "domain": "127.0.0.1", "path": "/"}
    ])
    page_admin = context_admin.new_page()
    page_admin.goto(f"{base_url}/index.html")
    page_admin.evaluate("""() => {
        localStorage.clear();
        localStorage.setItem("author_id", "AUTH_DEMO_SEC");
        localStorage.setItem("author_name", "Demo Admin");
        localStorage.setItem("milk_center_name", "Security Demo Center");
        localStorage.setItem("role", "admin");
    }""")
    page_admin.goto(f"{base_url}/author.html")
    page_admin.wait_for_load_state("networkidle")

    # Navigate to Members tab
    page_admin.evaluate("showSection('authorProfilesSection'); switchProfilesTab('members');")
    page_admin.wait_for_selector("#nav_pwd", state="visible")

    # Click Suggest button
    suggest_btn = page_admin.locator(".btn-suggest-pwd-mini")
    suggest_btn.click()
    page_admin.wait_for_timeout(300)

    suggested_val = page_admin.locator("#nav_pwd").input_value()
    assert len(suggested_val) >= 10, f"Suggested password too short: {suggested_val}"
    assert page_admin.locator("#nav_pwd").get_attribute("type") == "text", "Suggested password should be revealed for convenience"
    print(f"PASS 3: Suggested secure password: {suggested_val}")

    # ----------------------------------------------------
    # TEST 4: Admin Settings Change Password with All 5 Criteria
    # ----------------------------------------------------
    page_admin.evaluate("showSection('authorSettings'); showSettingsTab('profileSettings');")
    page_admin.wait_for_selector("#authorNewPassword", state="visible")

    # Test settings password strength meter
    page_admin.fill("#authorNewPassword", "AdminSec@2026")
    page_admin.wait_for_timeout(300)
    assert "Strongest" in page_admin.locator("#settingsPwdStrengthText").inner_text()
    assert "met" in page_admin.locator("#setReqUpper").get_attribute("class")
    assert "met" in page_admin.locator("#setReqLower").get_attribute("class")
    assert "met" in page_admin.locator("#setReqNumber").get_attribute("class")
    assert "met" in page_admin.locator("#setReqSpecial").get_attribute("class")

    admin_shot = os.path.join(artifact_dir, "admin_settings_strongest_meter_verified.png")
    page_admin.screenshot(path=admin_shot)
    print("PASS 4: Admin Settings STRONGEST change password security card verified!")

    browser.close()
    print("ALL ADMIN STRONGEST PASSWORD SECURITY TESTS PASSED 100%!")
