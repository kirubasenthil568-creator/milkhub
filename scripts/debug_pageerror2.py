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

    page.on("pageerror", lambda err: print(f"[PAGEERROR on {page.url}] {err.name}: {err.message}"))
    page.on("framenavigated", lambda frame: print(f"[FRAME NAV] {frame.url}") if frame == page.main_frame else None)

    # Pre-set localStorage on index first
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
    page.wait_for_timeout(2000)
    browser.close()
