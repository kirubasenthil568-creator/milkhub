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

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1400, "height": 1100})
    context.add_cookies([
        {
            "name": "session",
            "value": cookie_val,
            "domain": "127.0.0.1",
            "path": "/",
        }
    ])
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

    print("Navigating to Member & Cattle Profiles...")
    page.goto(f"{base_url}/author.html")
    page.wait_for_timeout(1000)

    page.evaluate("showSection('authorProfilesSection'); switchProfilesTab('members'); if (typeof loadNavUsers === 'function') loadNavUsers();")
    page.wait_for_timeout(1500)

    # Scroll to the directory table
    table = page.locator(".users-table")
    table.scroll_into_view_if_needed()
    page.wait_for_timeout(600)

    qr_imgs = page.locator("#navUserTable .member-table-avatar-qr")
    count = qr_imgs.count()
    print(f"Found {count} member QR code images in directory.")
    assert count > 0, "There must be at least one member QR code rendered"

    for i in range(count):
        img = qr_imgs.nth(i)
        natural_w = img.evaluate("el => el.naturalWidth")
        natural_h = img.evaluate("el => el.naturalHeight")
        src = img.get_attribute("src")
        print(f"QR #{i+1}: src={src}, naturalSize={natural_w}x{natural_h}")
        assert natural_w > 0 and natural_h > 0, f"QR image #{i+1} is broken!"

    shot = os.path.join(artifact_dir, "member_profiles_qr_code_fixed_verified.png")
    page.screenshot(path=shot)
    print(f"Captured verified member profiles screenshot: {shot}")

    browser.close()
    print("ALL QR CODE TESTS PASSED SUCCESSFULLY! NO BROKEN IMAGES!")
