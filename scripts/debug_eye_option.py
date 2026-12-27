import os
import sys
from playwright.sync_api import sync_playwright

serializer_cookie = None
sys.path.insert(0, "backend")
import app
serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_admin = serializer.dumps({
    "author_id": "8371834D",
    "author_name": "kiruba",
    "role": "admin"
})

artifact_dir = r"C:\Users\kirub\.gemini\antigravity\brain\4f2ac092-1ae9-4955-8005-a7aac9a37e79"

with sync_playwright() as p:
    browser = p.chromium.launch()
    context = browser.new_context(viewport={"width": 1400, "height": 900})
    context.add_cookies([
        {"name": "session", "value": cookie_admin, "domain": "127.0.0.1", "path": "/"}
    ])
    page = context.new_page()
    page.goto("http://127.0.0.1:5000/author.html")
    page.evaluate("""() => {
        localStorage.clear();
        localStorage.setItem("author_id", "8371834D");
        localStorage.setItem("author_name", "kiruba");
        localStorage.setItem("milk_center_name", "Kiruba Dairy Collection Center");
        localStorage.setItem("role", "admin");
    }""")
    page.goto("http://127.0.0.1:5000/author.html")
    page.wait_for_load_state("networkidle")
    page.evaluate("showSection('authorProfilesSection'); switchProfilesTab('members');")
    page.wait_for_timeout(600)

    # Inspect the password field and eye button in Add User form
    res = page.evaluate("""() => {
        const wrap = document.querySelector('.pwd-input-wrap');
        const input = document.getElementById('nav_pwd');
        const btn = wrap ? wrap.querySelector('.password-toggle-btn') : null;
        const icon = btn ? btn.querySelector('i') : null;
        
        const btnRect = btn ? btn.getBoundingClientRect() : null;
        const iconRect = icon ? icon.getBoundingClientRect() : null;
        const iconStyle = icon ? window.getComputedStyle(icon) : null;
        const iconBefore = icon ? window.getComputedStyle(icon, '::before') : null;

        return {
            wrapFound: !!wrap,
            inputFound: !!input,
            inputType: input ? input.type : null,
            btnFound: !!btn,
            btnRect,
            iconFound: !!icon,
            iconClass: icon ? icon.className : null,
            iconRect,
            iconColor: iconStyle ? iconStyle.color : null,
            iconFontSize: iconStyle ? iconStyle.fontSize : null,
            iconDisplay: iconStyle ? iconStyle.display : null,
            iconContent: iconBefore ? iconBefore.content : null,
            iconFontFamily: iconBefore ? iconBefore.fontFamily : null
        };
    }""")
    print("Add User pwd inspection:", res)

    # Screenshot the pwd-input-wrap element specifically
    wrap_el = page.locator(".pwd-input-wrap")
    wrap_el.screenshot(path=os.path.join(artifact_dir, "pwd_input_wrap_debug.png"))
    print("Screenshot saved to pwd_input_wrap_debug.png")

    # Also test clicking the eye button!
    page.locator(".pwd-input-wrap input").fill("Secret123!")
    page.locator(".pwd-input-wrap .password-toggle-btn").click()
    page.wait_for_timeout(300)
    type_after = page.locator(".pwd-input-wrap input").get_attribute("type")
    icon_after = page.locator(".pwd-input-wrap .password-toggle-btn i").get_attribute("class")
    print(f"After click: type='{type_after}', icon='{icon_after}'")

    wrap_el.screenshot(path=os.path.join(artifact_dir, "pwd_input_wrap_after_click.png"))

    browser.close()
