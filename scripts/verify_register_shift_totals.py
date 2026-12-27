# scripts/verify_register_shift_totals.py
import os
import sys
import requests
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, "backend")
import app

serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_val = serializer.dumps({"author_id": "8371834D", "author_name": "kiruba", "role": "admin"})
base_url = "http://127.0.0.1:5000"

artifact_dir = r"C:\Users\kirub\.gemini\antigravity\brain\4f2ac092-1ae9-4955-8005-a7aac9a37e79"
os.makedirs(artifact_dir, exist_ok=True)
screenshot_table = os.path.join(artifact_dir, "daily_register_table_foot_totals_verified.png")
screenshot_export_modal = os.path.join(artifact_dir, "daily_register_export_modal_verified.png")

# 1. Test Backend Endpoints directly
print("Testing backend /export_register endpoints...")
session = requests.Session()
session.cookies.set("session", cookie_val, domain="127.0.0.1", path="/")

for fmt in ["excel", "pdf", "csv"]:
    resp = session.get(f"{base_url}/export_register?author_id=8371834D&date=2026-10-28&shift=AM&format={fmt}")
    print(f"Format {fmt}: status {resp.status_code}, length {len(resp.content)} bytes")
    assert resp.status_code == 200, f"Expected 200 for {fmt}, got {resp.status_code}"
    
    if fmt == "csv":
        text = resp.text
        print("CSV Output Snippet:\n", text[:250])
        assert "Total Litres: 30.50 L" in text or "30.5" in text, "Total Litres should be in CSV"
        assert "Total Milk Collection: Rs. 1206.21" in text or "1206.21" in text, "Total Amount should be in CSV"
        assert "SHIFT TOTAL" in text, "SHIFT TOTAL row should be in CSV"
        print("CSV content verified successfully!")

# 2. Test Frontend with Playwright
print("\nTesting Frontend Daily Register with Playwright...")
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1400, "height": 950})
    context.add_cookies([
        {
            "name": "session",
            "value": cookie_val,
            "domain": "127.0.0.1",
            "path": "/",
        }
    ])
    page = context.new_page()

    page.goto(f"{base_url}/index.html")
    page.evaluate("""() => {
        localStorage.clear();
        localStorage.setItem("author_id", "8371834D");
        localStorage.setItem("author_name", "kiruba");
        localStorage.setItem("milk_center_name", "Kiruba Dairy Collection Center");
        localStorage.setItem("role", "admin");
    }""")

    page.goto(f"{base_url}/author.html")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1000)

    # Show Daily Register section
    page.evaluate("""() => {
        if (typeof showSection === 'function') showSection('dailyRegisterSection');
        const d = document.getElementById('regDate');
        if (d) d.value = '2026-10-28';
        const s = document.getElementById('regShift');
        if (s) s.value = 'AM';
        if (typeof loadDailyRegister === 'function') loadDailyRegister();
    }""")
    page.wait_for_timeout(2000)

    # Verify table footer #regTableFoot
    foot = page.locator("#regTableFoot")
    assert foot.is_visible(), "regTableFoot should be visible"
    foot_text = foot.inner_text()
    print("Table Footer Text:\n", foot_text)
    assert "30.50 L" in foot_text or "30.5" in foot_text, f"Expected 30.50 L in footer, got: {foot_text}"
    assert "1206.21" in foot_text, f"Expected 1206.21 in footer, got: {foot_text}"
    assert "Shift Total" in foot_text or "TOTAL" in foot_text, "TOTAL label should be in footer"

    page.screenshot(path=screenshot_table)
    print(f"Saved screenshot of table with footer: {screenshot_table}")

    # Test clicking Export button
    export_btn = page.locator("#dailyRegisterSection button:has-text('Export')")
    assert export_btn.is_visible(), "Export button should be visible"
    export_btn.click()
    page.wait_for_timeout(500)

    modal = page.locator("#universalExportModal")
    assert modal.is_visible(), "Universal Export Modal should open"

    # Verify cards in modal (Excel, PDF, CSV)
    excel_card = page.locator("#universalExportModal div:has-text('Microsoft Excel')")
    pdf_card = page.locator("#universalExportModal div:has-text('Official PDF')")
    csv_card = page.locator("#universalExportModal div:has-text('CSV Spreadsheet')")

    assert excel_card.count() > 0, "Excel card should be in modal"
    assert pdf_card.count() > 0, "PDF card should be in modal"
    assert csv_card.count() > 0, "CSV card should be in modal"
    print("Export modal options (Excel, PDF, CSV) verified successfully!")

    page.screenshot(path=screenshot_export_modal)
    print(f"Saved screenshot of export modal: {screenshot_export_modal}")

    browser.close()
    print("ALL VERIFICATIONS PASSED SUCCESSFULLY!")
