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
    context = browser.new_context(viewport={"width": 1400, "height": 950})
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

    # 1. Switch to Passbook section
    page.evaluate("if (typeof showSection === 'function') showSection('authorPassbookSection');")
    page.wait_for_timeout(800)

    # 2. Select member 1001
    page.evaluate("""() => {
        const sel = document.getElementById("authorPassbookSupplierSelect");
        if (sel) {
            sel.value = "1001";
            if (typeof onPassbookMemberChange === 'function') onPassbookMemberChange();
        }
    }""")
    page.wait_for_timeout(1500)

    # Verify elements are rendered
    disp_name = page.locator("#authorMemberDisplayName").inner_text()
    avatar_text = page.locator("#authorMemberAvatar").inner_text()
    sub_details = page.locator("#authorMemberSubDetails").inner_text()
    badge_text = page.locator("#payoutSettlementBadge").inner_text()
    settle_btn_text = page.locator("#btnTogglePayoutSettlement").inner_text()

    print(f"Member Display Name: {disp_name}")
    print(f"Avatar: {avatar_text}")
    print(f"Sub Details: {sub_details}")
    print(f"Settlement Badge: {badge_text}")
    print(f"Settle Button: {settle_btn_text}")

    kpi_opening = page.locator("#authorPbOpeningBal").inner_text()
    kpi_credits = page.locator("#authorPbTotalCredits").inner_text()
    kpi_debits = page.locator("#authorPbTotalDebits").inner_text()
    kpi_closing = page.locator("#authorPbClosingBal").inner_text()

    print(f"KPI Opening: {kpi_opening}")
    print(f"KPI Credits: {kpi_credits}")
    print(f"KPI Debits: {kpi_debits}")
    print(f"KPI Net Payable: {kpi_closing}")

    eq_opening = page.locator("#eqOpeningVal").inner_text()
    eq_milk = page.locator("#eqMilkVal").inner_text()
    eq_feed = page.locator("#eqFeedVal").inner_text()
    eq_adv = page.locator("#eqAdvanceVal").inner_text()
    eq_net = page.locator("#eqNetVal").inner_text()

    print(f"Equation: {eq_opening} + {eq_milk} - {eq_feed} - {eq_adv} = {eq_net}")

    # Capture screenshot of the entire redesigned passbook portal
    screenshot_path = os.path.join(artifact_dir, "passbook_modern_redesign_verified.png")
    page.locator(".portal-redesign-wrap").screenshot(path=screenshot_path)
    print(f"Verified! Screenshot saved to {screenshot_path}")

    browser.close()
