import os, sys
from playwright.sync_api import sync_playwright
sys.path.insert(0, 'backend')
import app

serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_val = serializer.dumps({'author_id': '8371834D', 'author_name': 'kiruba', 'role': 'admin'})
base_url = "http://127.0.0.1:5000"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1400, "height": 1050})
    context.add_cookies([{'name': 'session', 'value': cookie_val, 'domain': '127.0.0.1', 'path': '/'}])
    page = context.new_page()

    page.on("dialog", lambda d: (print(f"[DIALOG] {d.type}: {d.message}"), d.accept()))
    page.on("console", lambda m: print(f"[CONSOLE] {m.text}"))
    page.on("pageerror", lambda err: print(f"[PAGEERROR] {err}"))
    page.on("request", lambda r: print(f"[REQ] {r.method} {r.url[:70]} data={r.post_data}") if "set_payout" in r.url else None)
    page.on("response", lambda r: print(f"[RESP {r.status}] {r.url[:70]} -> {r.text()[:120]}") if "set_payout" in r.url else None)

    page.goto(f"{base_url}/index.html")
    page.evaluate("""() => {
        localStorage.clear();
        sessionStorage.clear();
        localStorage.setItem("author_id", "8371834D");
        localStorage.setItem("author_name", "kiruba");
        localStorage.setItem("milk_center_name", "Kiruba Dairy Collection Center");
        localStorage.setItem("role", "admin");
    }""")

    page.goto(f"{base_url}/author.html")
    page.wait_for_timeout(1000)

    page.evaluate("showSection('authorPassbookSection'); initAuthorPassbook(); switchPortalTab('ledger');")
    page.wait_for_timeout(1000)

    page.fill("#authorPassbookFromDate", "2026-10-13")
    page.fill("#authorPassbookToDate", "2026-10-27")
    
    page.wait_for_selector("#authorPassbookSupplierSelect option[value='1001']", state="attached")
    page.select_option("#authorPassbookSupplierSelect", "1001")
    page.evaluate("onPassbookMemberChange()")
    page.wait_for_timeout(1500)

    print("Executing toggleCurrentMemberSettlement via JS evaluate...")
    eval_res = page.evaluate("""() => {
        try {
            toggleCurrentMemberSettlement();
            return "invoked successfully";
        } catch (e) {
            return "error: " + e.message + " stack: " + e.stack;
        }
    }""")
    print("Eval result:", eval_res)
    page.wait_for_timeout(2500)

    print("After eval _currentMemberSettled:", page.evaluate("window._currentMemberSettled"))

    browser.close()
