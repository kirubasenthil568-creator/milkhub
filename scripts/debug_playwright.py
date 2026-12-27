import os
import sys
import json
import time

if sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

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

    page.on("console", lambda msg: print(f"[CONSOLE {msg.type}] {msg.text}"))
    page.on("dialog", lambda d: (print(f"[DIALOG] {d.type}: {d.message}"), d.accept()))

    page.add_init_script("""() => {
        localStorage.clear();
        sessionStorage.clear();
        localStorage.setItem("author_id", "8371834D");
        localStorage.setItem("author_name", "kiruba");
        localStorage.setItem("milk_center_name", "Kiruba Dairy Collection Center");
        localStorage.setItem("role", "admin");
    }""")

    print("Navigating to author.html...")
    page.goto(f"{base_url}/author.html")
    page.wait_for_load_state("networkidle")
    print("Current URL:", page.url)
    
    print("Checking if #authorPassbookSection exists in DOM...")
    exists = page.locator("#authorPassbookSection").count()
    print("Section exists:", exists)
    
    print("Executing showSection...")
    page.evaluate("showSection('authorPassbookSection')")
    page.wait_for_timeout(500)
    
    is_visible = page.locator("#authorPassbookSection").is_visible()
    print("Section visible:", is_visible)
    
    from_date_count = page.locator("#authorPassbookFromDate").count()
    from_date_visible = page.locator("#authorPassbookFromDate").is_visible() if from_date_count > 0 else False
    print("authorPassbookFromDate count:", from_date_count, "visible:", from_date_visible)

    browser.close()
