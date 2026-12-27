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
    page.on("dialog", lambda d: (print(f"[DIALOG] {d.type}: {d.message}"), d.accept()))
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

    # 3. Verify the button label is 'Submit'
    btn = page.locator("#btnSettleInBanner")
    assert btn.is_visible(), "Expected #btnSettleInBanner to be visible"
    btn_text = btn.inner_text().strip()
    print(f"Banner Button text: '{btn_text}'")
    assert btn_text == "Submit", f"Expected button text to be 'Submit', got '{btn_text}'"

    # 4. Check button icon and class
    btn_html = btn.evaluate("el => el.outerHTML")
    print(f"Button HTML: {btn_html}")
    assert "fa-check" in btn_html, "Expected check icon in button"
    assert "btn-success" in btn_html, "Expected btn-success class on button"

    # 5. Capture screenshot of the verified 'Submit' button
    shot_path = os.path.join(artifact_dir, "button_name_submit_verified.png")
    page.screenshot(path=shot_path)
    print(f"Saved verified screenshot to {shot_path}")

    # 6. Click Submit button to verify operation
    print("Clicking 'Submit' button...")
    btn.click()
    page.wait_for_timeout(1500)

    # Check button text remains 'Submit' after click and status updates
    btn_text_after = btn.inner_text().strip()
    print(f"Banner Button text after click: '{btn_text_after}'")
    assert btn_text_after == "Submit", f"Expected button text to remain 'Submit', got '{btn_text_after}'"

    print("\n=== BUTTON NAME 'SUBMIT' VERIFICATION PASSED PERFECTLY! ===")
    browser.close()
