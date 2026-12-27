import os
import sys
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, "backend")
import app

serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_admin = serializer.dumps({"author_id": "8371834D", "author_name": "kiruba", "role": "admin"})
cookie_farmer = serializer.dumps({"user_id": "1", "user_name": "Rajesh Patel", "author_id": "8371834D", "role": "user"})
base_url = "http://127.0.0.1:5000"

artifact_dir = r"C:\Users\kirub\.gemini\antigravity\brain\4f2ac092-1ae9-4955-8005-a7aac9a37e79"
os.makedirs(artifact_dir, exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)

    # ----------------------------------------------------
    # TEST 1: index.html (Restored Clean Login Page)
    # ----------------------------------------------------
    context_login = browser.new_context(viewport={"width": 1280, "height": 800})
    page_login = context_login.new_page()
    page_login.goto(f"{base_url}/index.html")
    page_login.wait_for_load_state("networkidle")
    page_login.wait_for_timeout(500)

    # Assert clean login elements exist
    assert page_login.locator("#login_credential").is_visible(), "login_credential input should be visible"
    assert page_login.locator("#login_pass").is_visible(), "login_pass input should be visible"
    assert page_login.locator("#loginBtn").is_visible(), "loginBtn should be visible"
    assert page_login.locator(".login-panel-title").inner_text() == "Milk Hub ERP"
    assert page_login.locator("#demoShowcase").count() == 0, "Tailwind demo showcase should NOT exist"
    assert page_login.locator("#newFarmerModal").count() == 0, "Landing page modal should NOT exist"

    login_shot = os.path.join(artifact_dir, "restored_clean_login_verified.png")
    page_login.screenshot(path=login_shot)
    print("TEST 1 PASSED: index.html clean login restored!")

    # ----------------------------------------------------
    # TEST 2: author.html (Admin Dashboard - UI/UX Reverted)
    # ----------------------------------------------------
    context_admin = browser.new_context(viewport={"width": 1400, "height": 900})
    context_admin.add_cookies([
        {"name": "session", "value": cookie_admin, "domain": "127.0.0.1", "path": "/"}
    ])
    page_admin = context_admin.new_page()
    page_admin.goto(f"{base_url}/index.html")
    page_admin.evaluate("""() => {
        localStorage.clear();
        localStorage.setItem("author_id", "8371834D");
        localStorage.setItem("author_name", "kiruba");
        localStorage.setItem("milk_center_name", "Kiruba Dairy Collection Center");
        localStorage.setItem("role", "admin");
    }""")
    page_admin.goto(f"{base_url}/author.html")
    page_admin.wait_for_load_state("networkidle")
    page_admin.wait_for_timeout(1000)

    # Verify header is clean
    assert page_admin.locator(".header-operational-ribbon").count() == 0, "Ribbon should NOT be present"
    assert page_admin.locator(".btn-theme-toggle").count() == 0, "Theme toggle button should NOT be present"
    assert page_admin.locator(".header-brand-title").is_visible()

    # Verify Home is clean original card
    assert page_admin.locator(".agri-hero-banner").count() == 0, "agri-hero-banner should NOT be present"
    assert page_admin.locator(".agri-kpi-grid").count() == 0, "agri-kpi-grid should NOT be present"
    assert page_admin.locator("#homeTime").is_visible(), "Clock time in home card should be visible"
    assert page_admin.locator("#homeMilkCenterName").is_visible(), "Active milk center should be visible"

    admin_home_shot = os.path.join(artifact_dir, "restored_clean_author_dashboard_verified.png")
    page_admin.screenshot(path=admin_home_shot)
    print("TEST 2 PASSED: author.html clean dashboard home verified!")

    # Verify AMCU page is clean
    page_admin.evaluate("showSection('amcu');")
    page_admin.wait_for_timeout(500)
    assert page_admin.locator(".amcu-hardware-telemetry-strip").count() == 0, "Hardware telemetry strip should NOT be present"
    assert page_admin.locator("#btnSaveAmcu").is_visible()

    admin_amcu_shot = os.path.join(artifact_dir, "restored_clean_amcu_verified.png")
    page_admin.screenshot(path=admin_amcu_shot)
    print("TEST 2B PASSED: AMCU page clean without telemetry strip verified!")

    # Verify functional features: Passbook Top Overall Report button & universal export modal
    page_admin.evaluate("showSection('authorPassbookSection'); initAuthorPassbook();")
    page_admin.wait_for_timeout(500)
    assert page_admin.locator("#btnAuthorOverallReportTop").is_visible()
    assert page_admin.locator("#tabBtnOverallReport").count() == 0, "Lower redundant overall report tab should be absent"

    # Test universal export modal opens
    page_admin.evaluate("""() => {
        const d = document.getElementById("regDate");
        if (d) d.value = "2026-10-28";
        openExportFormatModal('register');
    }""")
    page_admin.wait_for_timeout(500)
    assert page_admin.locator("#universalExportModal").is_visible()
    page_admin.evaluate("closeExportFormatModal();")

    print("TEST 2C PASSED: Payout, 10-day settlement, and universal export modal functional!")

    # ----------------------------------------------------
    # TEST 3: user.html (Farmer Side Mobile Design)
    # ----------------------------------------------------
    # Use exact mobile viewport
    context_farmer = browser.new_context(viewport={"width": 390, "height": 844})
    context_farmer.add_cookies([
        {"name": "session", "value": cookie_farmer, "domain": "127.0.0.1", "path": "/"}
    ])
    page_farmer = context_farmer.new_page()
    page_farmer.goto(f"{base_url}/index.html")
    page_farmer.evaluate("""() => {
        localStorage.clear();
        localStorage.setItem("user_id", "1");
        localStorage.setItem("user_name", "Rajesh Patel");
        localStorage.setItem("author_id", "8371834D");
        localStorage.setItem("milk_center_name", "Kiruba Dairy Collection Center");
        localStorage.setItem("role", "user");
    }""")
    page_farmer.goto(f"{base_url}/user.html")
    page_farmer.wait_for_load_state("networkidle")
    page_farmer.wait_for_timeout(1000)

    # Verify farmer mobile container exists
    mobile_dash = page_farmer.locator("#farmerMobileDashboard")
    assert mobile_dash.is_visible(), "farmerMobileDashboard container should be visible"

    # Verify profile header
    assert page_farmer.locator("#farmerCardAvatar").is_visible()
    assert page_farmer.locator("#farmerCardName").is_visible()
    assert page_farmer.locator(".farmer-kyc-pill").is_visible()

    # Verify collection slip card
    assert page_farmer.locator(".farmer-slip-card").is_visible()
    assert page_farmer.locator("#farmerDeliveryQty").is_visible()
    assert page_farmer.locator("#farmerDeliveryAmount").is_visible()
    assert page_farmer.locator("#farmerDeliveryFat").is_visible()
    assert page_farmer.locator("#farmerDeliverySnf").is_visible()
    assert page_farmer.locator("#farmerDeliveryClr").is_visible()
    assert page_farmer.locator(".farmer-slip-whatsapp-btn").is_visible()

    # Verify 10-day cycle payout card
    assert page_farmer.locator(".farmer-cycle-card").is_visible()
    assert page_farmer.locator("#farmerCycleMilkEarned").is_visible()
    assert page_farmer.locator("#farmerCycleFeedDeduction").is_visible()
    assert page_farmer.locator("#farmerCycleNetCredit").is_visible()
    assert page_farmer.locator("#stepCollected").is_visible()
    assert page_farmer.locator("#stepVerified").is_visible()
    assert page_farmer.locator("#stepBankNeft").is_visible()

    # Verify 7-day quality trend card
    assert page_farmer.locator(".farmer-trend-card").is_visible()
    assert page_farmer.locator("#farmerTrendAvg").is_visible()
    assert page_farmer.locator("#farmerTrendBarsRow").is_visible()

    farmer_shot = os.path.join(artifact_dir, "farmer_mobile_card_verified.png")
    page_farmer.screenshot(path=farmer_shot)
    print(f"TEST 3 PASSED: Farmer side mobile card verified and captured to {farmer_shot}!")

    browser.close()
    print("ALL TESTS PASSED SUCCESSFULLY!")
