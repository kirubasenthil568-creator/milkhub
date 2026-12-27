import os
from playwright.sync_api import sync_playwright

os.makedirs('reports/screenshots_v4', exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    
    # 1. Open index.html first to set localStorage
    index_path = 'file:///' + os.path.abspath('frontend/index.html').replace('\\', '/')
    page.goto(index_path)
    page.evaluate("""() => {
        localStorage.setItem("author_id", "1");
        localStorage.setItem("author_name", "Rajesh Kumar");
        localStorage.setItem("milk_center_name", "my milk centre");
        localStorage.setItem("milk_center_code", "A-104");
    }""")

    # 2. Open author.html
    file_path = 'file:///' + os.path.abspath('frontend/author.html').replace('\\', '/')
    page.goto(file_path)
    page.wait_for_timeout(1000)

    # Screenshot 1: AI Insights
    page.evaluate("showSection('authorAiInsightsSection')")
    page.wait_for_timeout(500)
    page.screenshot(path='reports/screenshots_v4/01_ai_insights.png', full_page=False)
    print("Saved 01_ai_insights.png")

    # Screenshot 2: Member Account & Payout
    page.evaluate("showSection('authorPassbookSection')")
    page.wait_for_timeout(500)
    page.screenshot(path='reports/screenshots_v4/02_payout.png', full_page=False)
    print("Saved 02_payout.png")

    # Screenshot 3: Disputes
    page.evaluate("showSection('disputesSection')")
    page.wait_for_timeout(500)
    page.screenshot(path='reports/screenshots_v4/03_disputes.png', full_page=False)
    print("Saved 03_disputes.png")

    # Screenshot 4: Member Profiles
    page.evaluate("showSection('authorProfilesSection')")
    page.wait_for_timeout(500)
    page.screenshot(path='reports/screenshots_v4/04_profiles.png', full_page=False)
    print("Saved 04_profiles.png")

    # Screenshot 5: Feed Record & Export Sync
    page.evaluate("showSection('feed'); switchFeedMode('record');")
    page.wait_for_timeout(500)
    page.screenshot(path='reports/screenshots_v4/05_feed_record.png', full_page=False)
    print("Saved 05_feed_record.png")

    # Screenshot 6: Feed Orders
    page.evaluate("showSection('feed'); switchFeedMode('orders');")
    page.wait_for_timeout(500)
    page.screenshot(path='reports/screenshots_v4/06_feed_orders.png', full_page=False)
    print("Saved 06_feed_orders.png")

    # Screenshot 7: Settings - Feed Settings
    page.evaluate("showSection('authorSettings'); showSettingsTab('feedSettings');")
    page.wait_for_timeout(500)
    page.screenshot(path='reports/screenshots_v4/07_settings_feed.png', full_page=False)
    print("Saved 07_settings_feed.png")

    # Screenshot 8: Settings - Hardware & Devices
    page.evaluate("showSection('authorSettings'); showSettingsTab('hardwareSettings');")
    page.wait_for_timeout(500)
    page.screenshot(path='reports/screenshots_v4/08_settings_hardware.png', full_page=False)
    print("Saved 08_settings_hardware.png")

    browser.close()
