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
cookie_farmer = serializer.dumps({
    "user_id": "1001",
    "user_name": "kavin",
    "author_id": "8371834D",
    "role": "user"
})

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1400, "height": 900})
    context.add_cookies([
        {"name": "session", "value": cookie_farmer, "domain": "127.0.0.1", "path": "/"}
    ])

    page = context.new_page()

    page.goto(f"{base_url}/user.html")
    page.evaluate("""() => {
        localStorage.clear();
        localStorage.setItem("user_id", "1001");
        localStorage.setItem("user_name", "kavin");
        localStorage.setItem("author_id", "8371834D");
        localStorage.setItem("role", "user");
    }""")
    page.goto(f"{base_url}/user.html")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(600)

    # 1. Inspect all nav items in the sidebar
    nav_items = page.locator(".sidebar-nav-item").all_inner_texts()
    print("Farmer Sidebar Nav Items:", nav_items)

    assert not any("Rate Chart" in item for item in nav_items), "Rate Chart & Trends must NOT be in farmer sidebar"
    print("✓ Confirmed: 'Rate Chart & Trends' is NOT in farmer sidebar navigation!")

    # 2. Check DOM for userRateSection
    assert page.locator("#userRateSection").count() == 0, "#userRateSection must NOT exist in the farmer DOM"
    print("✓ Confirmed: #userRateSection container is completely removed from farmer dashboard DOM!")

    # 3. Take screenshot of the farmer sidebar and dashboard
    shot_path = os.path.join(artifact_dir, "farmer_dashboard_no_rate_chart_verified.png")
    page.screenshot(path=shot_path)
    print(f"Captured: {shot_path}")

    browser.close()
    print("=== ALL FARMER NO RATE CHART TESTS PASSED SUCCESSFULLY! ===")
