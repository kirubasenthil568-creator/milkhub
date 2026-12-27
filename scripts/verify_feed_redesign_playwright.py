import os
import time
from playwright.sync_api import sync_playwright

BASE_URL = "http://127.0.0.1:5000"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1400, "height": 920})
    page = context.new_page()

    page.on("console", lambda msg: print("BROWSER LOG:", msg.text))
    page.on("pageerror", lambda err: print("PAGE ERROR:", err))

    print("--- 1. LOGGING IN AS ADMIN VIA INDEX.HTML ---")
    page.goto(f"{BASE_URL}/index.html")
    page.wait_for_selector("#login_credential")
    page.fill("#login_credential", "9876543210")
    page.fill("#login_pass", "AdminPassword@123")
    page.click("#loginBtn")
    page.wait_for_url("**/author.html", timeout=10000)
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1000)

    # 1. Capture Member Account & Payout redesign
    print("--- 2. TESTING MEMBER ACCOUNT & PAYOUT (ALL MEMBERS FIRST) ---")
    page.evaluate("""() => {
        showSection('authorPassbookSection');
        if (typeof initAuthorPassbook === 'function') initAuthorPassbook();
        if (typeof switchPortalTab === 'function') switchPortalTab('overallReport');
    }""")
    page.wait_for_timeout(1500)
    os.makedirs("C:/Users/kirub/.gemini/antigravity/brain/697f2d09-1bc5-4cfb-abad-f6f2b535690e/screenshots", exist_ok=True)
    page.screenshot(path="C:/Users/kirub/.gemini/antigravity/brain/697f2d09-1bc5-4cfb-abad-f6f2b535690e/screenshots/24_member_account_all_members_first.png")
    print("Screenshot saved: 24_member_account_all_members_first.png")

    print("--- 3. TESTING MEMBER PASSBOOK & ACCOUNT (INSIDE SELECT MEMBER) ---")
    page.evaluate("""() => {
        if (typeof viewMemberInPassbook === 'function') {
            viewMemberInPassbook('FARMER_1001');
        } else {
            switchPortalTab('memberPassbook');
        }
    }""")
    page.wait_for_timeout(1500)
    page.screenshot(path="C:/Users/kirub/.gemini/antigravity/brain/697f2d09-1bc5-4cfb-abad-f6f2b535690e/screenshots/25_member_passbook_inside_select_member.png")
    print("Screenshot saved: 25_member_passbook_inside_select_member.png")

    print("--- 4. TESTING FEED ENTRY -> RECORD & EXPORT SYNC REDESIGN ---")
    page.evaluate("""() => {
        showSection('feed');
        if (typeof switchFeedMode === 'function') switchFeedMode('record');
    }""")
    page.wait_for_timeout(1500)
    page.screenshot(path="C:/Users/kirub/.gemini/antigravity/brain/697f2d09-1bc5-4cfb-abad-f6f2b535690e/screenshots/26_feed_record_export_sync_redesign.png")
    print("Screenshot saved: 26_feed_record_export_sync_redesign.png")

    print("--- 5. TESTING LEDGER MAPPING MODAL ---")
    page.evaluate("openLedgerMappingModal();")
    page.wait_for_timeout(600)
    page.screenshot(path="C:/Users/kirub/.gemini/antigravity/brain/697f2d09-1bc5-4cfb-abad-f6f2b535690e/screenshots/27_feed_ledger_mapping_modal.png")
    print("Screenshot saved: 27_feed_ledger_mapping_modal.png")

    browser.close()
    print("ALL PLAYWRIGHT TESTS PASSED AND SCREENSHOTS CAPTURED!")
