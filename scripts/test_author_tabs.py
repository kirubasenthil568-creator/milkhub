import os
import sys
from playwright.sync_api import sync_playwright

sys.path.insert(0, "backend")
import app

serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_admin = serializer.dumps({
    "author_id": "8371834D",
    "author_name": "kiruba",
    "role": "admin"
})

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1400, "height": 900})
    context.add_cookies([
        {"name": "session", "value": cookie_admin, "domain": "127.0.0.1", "path": "/"}
    ])
    page = context.new_page()

    console_logs = []
    page_errors = []
    page.on("console", lambda m: console_logs.append(f"[{m.type}] {m.text}"))
    page.on("pageerror", lambda e: page_errors.append(str(e)))

    page.goto("http://127.0.0.1:5000/author.html")
    page.evaluate("""() => {
        localStorage.setItem("author_id", "8371834D");
        localStorage.setItem("author_name", "kiruba");
        localStorage.setItem("role", "admin");
    }""")
    page.goto("http://127.0.0.1:5000/author.html")
    page.wait_for_timeout(1000)

    # Click Profiles tab
    page.evaluate("showSection('authorProfilesSection')")
    page.wait_for_timeout(500)
    page.screenshot(path="reports/tab_profiles_members.png")

    # Click Cattle tab
    page.click("#btnProfilesCattle")
    page.wait_for_timeout(1000)
    page.screenshot(path="reports/tab_profiles_cattle.png")

    # Click Requests tab
    page.click("#btnProfilesRequests")
    page.wait_for_timeout(1000)
    page.screenshot(path="reports/tab_profiles_requests.png")

    browser.close()

print("Page errors:", page_errors)
print("Console logs (last 15):")
for l in console_logs[-15:]:
    print(l)
