import os
import sys
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, "backend")
import app

serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_admin = serializer.dumps(
    {"author_id": "8371834D", "author_name": "kiruba", "role": "admin"}
)
cookie_farmer = serializer.dumps(
    {
        "user_id": "1",
        "user_name": "Rajesh Patel",
        "author_id": "8371834D",
        "role": "user",
    }
)
base_url = "http://127.0.0.1:5000"

artifact_dir = (
    r"C:\Users\kirub\.gemini\antigravity\brain\4f2ac092-1ae9-4955-8005-a7aac9a37e79"
)
os.makedirs(artifact_dir, exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)

    # 1. Login Page
    ctx_login = browser.new_context(viewport={"width": 1280, "height": 800})
    p_login = ctx_login.new_page()
    p_login.goto(f"{base_url}/index.html")
    p_login.wait_for_load_state("networkidle")
    p_login.wait_for_timeout(400)

    assert p_login.locator("#login_credential").is_visible()
    assert p_login.locator("#login_pass").is_visible()
    assert p_login.locator(".login-pwd-toggle").is_visible()

    shot_login = os.path.join(artifact_dir, "old_ui_login_verified.png")
    p_login.screenshot(path=shot_login)
    print("VERIFIED 1: Login page clean old design screenshot captured.")

    # 2. Admin Dashboard
    ctx_admin = browser.new_context(viewport={"width": 1366, "height": 768})
    ctx_admin.add_cookies([
        {"name": "session", "value": cookie_admin, "domain": "127.0.0.1", "path": "/"}
    ])
    p_admin = ctx_admin.new_page()
    p_admin.goto(f"{base_url}/index.html")
    p_admin.evaluate("""() => {
        localStorage.clear();
        localStorage.setItem("author_id", "8371834D");
        localStorage.setItem("author_name", "kiruba");
        localStorage.setItem("milk_center_name", "Kiruba Dairy Collection Center");
        localStorage.setItem("role", "admin");
    }""")
    p_admin.goto(f"{base_url}/author.html")
    p_admin.wait_for_load_state("networkidle")
    p_admin.wait_for_timeout(600)

    # Verify no stitch modals or bottom nav
    assert p_admin.locator("#stitchClosureModal").count() == 0
    assert p_admin.locator(".mobile-bottom-nav").count() == 0
    assert p_admin.locator("#homeTime").is_visible()

    shot_admin = os.path.join(artifact_dir, "old_ui_author_dashboard_verified.png")
    p_admin.screenshot(path=shot_admin)
    print("VERIFIED 2: Author dashboard clean old design screenshot captured.")

    # 3. Farmer Dashboard
    ctx_farmer = browser.new_context(viewport={"width": 1280, "height": 800})
    ctx_farmer.add_cookies([
        {
            "name": "session",
            "value": cookie_farmer,
            "domain": "127.0.0.1",
            "path": "/",
        }
    ])
    p_farmer = ctx_farmer.new_page()
    p_farmer.goto(f"{base_url}/index.html")
    p_farmer.evaluate("""() => {
        localStorage.clear();
        localStorage.setItem("user_id", "1");
        localStorage.setItem("user_name", "Rajesh Patel");
        localStorage.setItem("author_id", "8371834D");
        localStorage.setItem("milk_center_name", "Kiruba Dairy Collection Center");
        localStorage.setItem("role", "user");
    }""")
    p_farmer.goto(f"{base_url}/user.html")
    p_farmer.wait_for_load_state("networkidle")
    p_farmer.wait_for_timeout(600)

    # Verify original farmer overview grid exists
    assert p_farmer.locator(".home-overview-grid").first.is_visible()
    assert p_farmer.locator("#home_p_user_id").count() == 1
    assert p_farmer.locator(".overview-card").first.is_visible()
    assert p_farmer.locator("#todayMilkTable").is_visible()

    # Verify no new mobile card or bottom nav
    assert p_farmer.locator("#farmerMobileDashboard").count() == 0
    assert p_farmer.locator(".mobile-bottom-nav").count() == 0

    shot_farmer = os.path.join(
        artifact_dir, "old_ui_farmer_dashboard_verified.png"
    )
    p_farmer.screenshot(path=shot_farmer)
    print("VERIFIED 3: Farmer dashboard clean old design screenshot captured.")

    browser.close()
    print("ALL VERIFICATIONS COMPLETED SUCCESSFULLY!")
