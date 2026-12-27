import os
import sys
import json

if sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
from playwright.sync_api import sync_playwright

html_path = os.path.abspath("frontend/author.html")
out_clean_select = os.path.abspath("reports/screenshots/passbook_dropdown_removed_overall.png")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 960})

    def handle_route(route):
        url = route.request.url
        if "/get_users/" in url:
            users_data = {
                "success": True,
                "data": [
                    {"user_id": "1001", "user_name": "karthick", "phone": "9943725243"},
                    {"user_id": "1", "user_name": "Member 1 (Murugan)", "phone": "9876543210"}
                ]
            }
            route.fulfill(status=200, content_type="application/json", body=json.dumps(users_data))
        else:
            route.continue_()

    page.route("**/*", handle_route)

    page.add_init_script("""
        localStorage.clear();
        sessionStorage.clear();
        localStorage.setItem("author_id", "8371834D");
        localStorage.setItem("author_name", "kiruba");
        localStorage.setItem("milk_center_name", "Kiruba Dairy Collection Center");
    """)
    page.on("dialog", lambda d: d.accept())

    page.goto(f"file:///{html_path.replace(os.sep, '/')}")
    page.wait_for_load_state("domcontentloaded")
    page.wait_for_selector("#authorPassbookSupplierSelect", state="attached", timeout=10000)
    page.wait_for_timeout(1000)

    # Open Payout section
    page.evaluate("() => { showSection('authorPassbookSection'); initAuthorPassbook(); switchPortalTab('ledger'); }")
    page.wait_for_timeout(1000)

    # Check options in #authorPassbookSupplierSelect
    options = page.eval_on_selector_all("#authorPassbookSupplierSelect option", "opts => opts.map(o => ({ value: o.value, text: o.text }))")
    print("Select Options found:", options)

    has_overall_val = any(o["value"] == "OVERALL" for o in options)
    has_overall_text = any("Overall Record" in o["text"] for o in options)

    assert not has_overall_val, "FAIL: 'OVERALL' value is still present in dropdown!"
    assert not has_overall_text, "FAIL: 'Overall Record' text is still present in dropdown!"

    print("SUCCESS: 'Overall Record (All Members)' has been completely removed from the dropdown options!")

    page.screenshot(path=out_clean_select)
    print("Saved screenshot to:", out_clean_select)

    browser.close()
    print("ALL ASSERTIONS PASSED!")
