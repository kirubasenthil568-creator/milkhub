import os
import sys
from playwright.sync_api import sync_playwright

sys.path.insert(0, 'backend')
import app

# Generate signed session cookie for farmer 1001
serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_val = serializer.dumps({'user_id': '1001', 'author_id': '8371834D', 'user_name': 'karthick', 'role': 'farmer'})

BASE_URL = os.getenv("APP_URL", "http://127.0.0.1:5000")

def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1280, "height": 900})
        context.add_cookies([{'name': 'session', 'value': cookie_val, 'domain': '127.0.0.1', 'path': '/'}])
        page = context.new_page()

        # Seed localStorage
        page.goto(f"{BASE_URL}/index.html")
        page.evaluate("""() => {
            localStorage.clear();
            sessionStorage.clear();
            localStorage.setItem("user_id", "1001");
            localStorage.setItem("user_name", "karthick");
            localStorage.setItem("author_id", "8371834D");
            localStorage.setItem("milk_center_name", "Kiruba Dairy Collection Center");
            localStorage.setItem("role", "farmer");
        }""")

        # Open user.html
        print("Opening user.html...")
        page.goto(f"{BASE_URL}/user.html")
        page.wait_for_timeout(1000)

        # Switch to Milk Records tab
        print("Switching to Milk Records tab...")
        page.evaluate("showUserSection('milkSection')")
        page.wait_for_timeout(1000)

        # Check for receipt buttons
        receipt_btns = page.locator("button:has-text('Receipt')")
        btn_count = receipt_btns.count()
        print(f"Found {btn_count} Receipt buttons in Milk Records table.")
        assert btn_count > 0, "No Receipt buttons found!"

        # Click the first Receipt button and expect download
        print("Clicking the first Receipt button to verify download...")
        with page.expect_download() as download_info:
            receipt_btns.first.click()

        download = download_info.value
        filename = download.suggested_filename
        print(f"Download triggered successfully! Filename: {filename}")
        assert filename.startswith("milk_receipt_") and filename.endswith(".pdf")

        save_path = os.path.join("reports", "screenshots", filename)
        download.save_as(save_path)
        print(f"Saved downloaded receipt to: {save_path}")

        file_size = os.path.getsize(save_path)
        print(f"File size: {file_size} bytes")
        assert file_size > 1000

        with open(save_path, "rb") as f:
            header = f.read(5)
            assert header == b"%PDF-", f"Invalid PDF header: {header}"
            print("PDF header validated: %PDF-")

        # Capture a screenshot showing the Milk Records table with the Receipt button intact
        shot_path = "reports/screenshots/14_farmer_receipt_button_verified.png"
        page.screenshot(path=shot_path)
        print(f"Saved screenshot: {shot_path}")

        browser.close()
        print("\nRECEIPT DOWNLOAD VERIFICATION SUCCEEDED 100%!")

if __name__ == "__main__":
    run()
