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
    context.add_cookies([{
        'name': 'session',
        'value': cookie_val,
        'domain': '127.0.0.1',
        'path': '/'
    }])
    page = context.new_page()

    page.on("dialog", lambda d: (print(f"[DIALOG] {d.type}: {d.message}"), d.accept()))

    page.goto(f"{base_url}/index.html")
    page.evaluate("""() => {
        localStorage.clear();
        localStorage.setItem("author_id", "8371834D");
        localStorage.setItem("author_name", "kiruba");
        localStorage.setItem("milk_center_name", "Kiruba Dairy Collection Center");
        localStorage.setItem("role", "admin");
    }""")

    print("Navigating to author.html...")
    page.goto(f"{base_url}/author.html")
    page.wait_for_timeout(1000)
    print("Final URL:", page.url)

    print("Navigating to authorPassbookSection...")
    page.evaluate("showSection('authorPassbookSection'); initAuthorPassbook(); switchPortalTab('ledger');")
    page.wait_for_timeout(1000)

    print("Section visible:", page.locator("#authorPassbookSection").is_visible())
    print("authorPassbookSupplierSelect visible:", page.locator("#authorPassbookSupplierSelect").is_visible())
    
    # Wait for options in select
    page.wait_for_selector("#authorPassbookSupplierSelect option[value='1001']", timeout=5000)
    print("Found option 1001!")
    
    browser.close()
