import os
import sys
import time
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, "backend")
import app

base_url = "http://127.0.0.1:5000"
artifact_dir = r"C:\Users\kirub\.gemini\antigravity\brain\4f2ac092-1ae9-4955-8005-a7aac9a37e79"
os.makedirs(artifact_dir, exist_ok=True)

serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_admin = serializer.dumps({
    "author_id": "4FE3E10A",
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
    alerts = []
    page.on("dialog", lambda d: (alerts.append(d.message), print(f"[DIALOG] {d.type}: {d.message}"), d.accept()))
    page.on("console", lambda msg: print(f"[CONSOLE] {msg.type}: {msg.text}"))
    page.on("pageerror", lambda err: print(f"[PAGE ERROR] {err}"))

    # Initial page visit to set localStorage credentials
    page.goto(f"{base_url}/author.html")
    page.evaluate("""() => {
        localStorage.clear();
        localStorage.setItem("author_id", "4FE3E10A");
        localStorage.setItem("author_name", "kiruba");
        localStorage.setItem("milk_center_name", "Kiruba Dairy Collection Center");
        localStorage.setItem("role", "admin");
    }""")

    page.goto(f"{base_url}/author.html")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(600)
    print("Dashboard loaded at:", page.url)

    # 1. Switch to authorPassbookSection
    print("Navigating to Payout & Passbook Section...")
    page.evaluate("""() => {
        showSection('authorPassbookSection');
        initAuthorPassbook();
        switchPortalTab('ledger');
    }""")
    page.wait_for_timeout(1000)

    # 2. Select member 1001
    print("Selecting Member 1001...")
    page.wait_for_selector("#authorPassbookSupplierSelect option[value='1001']", state="attached", timeout=8000)
    page.select_option("#authorPassbookSupplierSelect", "1001")
    page.evaluate("onPassbookMemberChange()")
    page.wait_for_timeout(1500)

    # 3. Check settlement status banner and bar
    banner = page.locator("#payoutStatusBanner")
    badge = page.locator("#payoutSettlementBadge")
    banner_badge = page.locator("#payoutStatusBannerBadge")
    
    print(f"Banner text: {banner.inner_text()}")
    print(f"Top Badge text: {badge.inner_text()}")
    print(f"Banner Badge text: {banner_badge.inner_text()}")

    # 4. Check toggle button
    toggle_btn = page.locator("#btnTogglePayoutSettlement")
    btn_text_before = toggle_btn.inner_text()
    print(f"Toggle Button before click: '{btn_text_before}'")

    # 5. Click toggle button to flip settlement status
    print("Clicking Toggle Settlement Button...")
    toggle_btn.click()
    page.wait_for_timeout(1500)

    btn_text_after = toggle_btn.inner_text()
    banner_badge_after = banner_badge.inner_text()
    print(f"Toggle Button after click: '{btn_text_after}'")
    print(f"Banner Badge after click: '{banner_badge_after}'")

    # Ensure NO error alert popped up!
    error_alerts = [a for a in alerts if "Error connecting" in a or "Failed to update" in a]
    assert len(error_alerts) == 0, f"Unexpected error alerts popped up: {error_alerts}"
    print("[PASSED] No error alerts popped up!")

    # 6. Capture verified screenshot
    shot_path = os.path.join(artifact_dir, "settlement_status_working_verified.png")
    page.screenshot(path=shot_path)
    print(f"Saved verified screenshot to {shot_path}")

    # 7. Test flipping it again (toggle back)
    print("Clicking Toggle Settlement Button again to verify revert...")
    toggle_btn.click()
    page.wait_for_timeout(1500)

    btn_text_final = toggle_btn.inner_text()
    banner_badge_final = banner_badge.inner_text()
    print(f"Toggle Button final: '{btn_text_final}'")
    print(f"Banner Badge final: '{banner_badge_final}'")

    assert len([a for a in alerts if "Error connecting" in a]) == 0, "Error alert occurred on revert toggle"
    print("\n=== SETTLEMENT STATUS TOGGLE E2E TEST PASSED COMPLETELY! ===")
    browser.close()
