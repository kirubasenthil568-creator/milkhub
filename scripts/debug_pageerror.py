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

    page.on("pageerror", lambda err: print(f"[PAGEERROR DETAILS] {err.name}: {err.message}\n{err.stack}"))

    page.goto(f"{base_url}/author.html")
    page.wait_for_timeout(1000)
    browser.close()
