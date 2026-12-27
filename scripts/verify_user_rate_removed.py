import os
import sys
import json

if sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

from playwright.sync_api import sync_playwright

sys.path.insert(0, 'backend')
import app

# Generate signed session cookie for farmer 1001
serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_val = serializer.dumps({'user_id': '1001', 'author_id': '8371834D', 'user_name': 'karthick', 'role': 'farmer'})

base_url = "http://127.0.0.1:5000"
out_dir = os.path.abspath("reports/screenshots")
os.makedirs(out_dir, exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1400, "height": 1050})
    context.add_cookies([{'name': 'session', 'value': cookie_val, 'domain': '127.0.0.1', 'path': '/'}])
    page = context.new_page()

    page.on("dialog", lambda d: (print(f"[DIALOG] {d.type}: {d.message}"), d.accept()))
    page.on("pageerror", lambda err: print(f"[PAGEERROR] {err}"))

    # Seed localStorage on index first
    page.goto(f"{base_url}/index.html")
    page.evaluate("""() => {
        localStorage.clear();
        sessionStorage.clear();
        localStorage.setItem("user_id", "1001");
        localStorage.setItem("user_name", "karthick");
        localStorage.setItem("author_id", "8371834D");
        localStorage.setItem("milk_center_name", "Kiruba Dairy Collection Center");
        localStorage.setItem("role", "farmer");
    }""")

    page.goto(f"{base_url}/user.html")
    page.wait_for_timeout(1000)

    # Check if "Rate Chart & Trends" is in sidebar
    sidebar_items = page.locator(".sidebar-nav .sidebar-nav-item").all_inner_texts()
    print("Farmer Sidebar Items:", [s.strip().replace("\n", " ") for s in sidebar_items])
    
    rate_chart_found = any("Rate Chart" in s for s in sidebar_items)
    print("Is 'Rate Chart & Trends' in sidebar?", rate_chart_found)
    assert not rate_chart_found, "Rate Chart & Trends should NOT be in the sidebar!"

    # Check if #userRateSection exists
    rate_section_count = page.locator("#userRateSection").count()
    print("Does #userRateSection exist in DOM?", rate_section_count > 0)
    assert rate_section_count == 0, "#userRateSection should be removed from DOM!"

    # Take screenshot of farmer dashboard with sidebar open
    ss_path = os.path.join(out_dir, "11_farmer_dashboard_no_rate_chart.png")
    page.screenshot(path=ss_path, full_page=False)
    print(f"Saved Farmer Dashboard Screenshot: {ss_path}")

    browser.close()

print("\nFarmer dashboard verification completed successfully!")
