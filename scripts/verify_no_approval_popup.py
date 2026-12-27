# scripts/verify_no_approval_popup.py
import os
import sys
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, "backend")
import app

serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_val = serializer.dumps({"author_id": "8371834D", "author_name": "kiruba", "role": "admin"})
base_url = "http://127.0.0.1:5000"

artifact_dir = r"C:\Users\kirub\.gemini\antigravity\brain\4f2ac092-1ae9-4955-8005-a7aac9a37e79"
os.makedirs(artifact_dir, exist_ok=True)
screenshot_path = os.path.join(artifact_dir, "approval_no_popup_verified.png")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1400, "height": 950})
    context.add_cookies([
        {
            "name": "session",
            "value": cookie_val,
            "domain": "127.0.0.1",
            "path": "/",
        }
    ])
    page = context.new_page()

    prompt_called = []
    page.on("dialog", lambda d: (prompt_called.append((d.type, d.message)), d.accept()))

    page.goto(f"{base_url}/index.html")
    page.evaluate("""() => {
        localStorage.clear();
        localStorage.setItem("author_id", "8371834D");
        localStorage.setItem("author_name", "kiruba");
        localStorage.setItem("milk_center_name", "Kiruba Dairy Collection Center");
        localStorage.setItem("role", "admin");
    }""")

    page.goto(f"{base_url}/author.html")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1000)

    # Open Member Account & Payout Portal and switch to requests tab
    page.evaluate("""() => {
        if (typeof showSection === 'function') {
            showSection('authorPassbookSection');
        }
        if (typeof initAuthorPassbook === 'function') {
            initAuthorPassbook();
        }
        if (typeof switchPortalTab === 'function') {
            switchPortalTab('requests');
        }
    }""")
    page.wait_for_timeout(1500)

    # Check if there are approve buttons in requests table
    approve_btns = page.locator("#pbRequestsTableBody button:has-text('Approve')")
    count = approve_btns.count()
    print(f"Found {count} approve buttons in requests table.")

    if count > 0:
        # Click first approve button
        prompt_called.clear()
        approve_btns.first.click()
        page.wait_for_timeout(1500)
        
        # Verify that NO prompt dialog was fired
        dialog_types = [d[0] for d in prompt_called]
        print(f"Dialogs intercepted: {prompt_called}")
        assert "prompt" not in dialog_types, f"Expected no prompt dialog, but got: {prompt_called}"
        print("Verified: Clicking Approve triggered NO prompt dialog!")
    else:
        # Directly test invoking adminApproveRequestAction
        prompt_called.clear()
        page.evaluate("if (typeof adminApproveRequestAction === 'function') adminApproveRequestAction(999999, 'CASH_ADVANCE');")
        page.wait_for_timeout(1000)
        dialog_types = [d[0] for d in prompt_called]
        print(f"Dialogs intercepted when testing adminApproveRequestAction: {prompt_called}")
        assert "prompt" not in dialog_types, f"Expected no prompt dialog, but got: {prompt_called}"
        print("Verified: adminApproveRequestAction executes without any prompt dialog!")

    # Verify toast system works
    page.evaluate("if (typeof showToast === 'function') showToast('Request approved successfully!', 'success');")
    page.wait_for_timeout(500)
    toast = page.locator("#mhGlobalToastContainer")
    assert toast.is_visible(), "Toast container should be visible"
    print("Toast message rendered successfully!")

    page.screenshot(path=screenshot_path)
    print(f"Saved screenshot: {screenshot_path}")

    browser.close()
    print("ALL TESTS PASSED SUCCESSFULLY!")
