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

    page.on("dialog", lambda d: (print(f"[DIALOG] {d.type}: {d.message}"), d.accept()))

    page.goto(f"{base_url}/index.html")
    page.evaluate("""() => {
        localStorage.clear();
        localStorage.setItem("author_id", "8371834D");
        localStorage.setItem("author_name", "kiruba");
        localStorage.setItem("milk_center_name", "Kiruba Dairy Collection Center");
        localStorage.setItem("role", "admin");
    }""")

    page.goto(f"{base_url}/author.html")
    page.wait_for_timeout(1000)

    # -------------------------------------------------------------
    # 1. TEST ACCOUNTING & COMPLIANCE EXPORT (Feed Entry Direct)
    # -------------------------------------------------------------
    print("Testing Accounting & Compliance Export...")
    page.evaluate("showSection('feed'); switchFeedMode('direct');")
    page.wait_for_timeout(800)

    # Verify old buttons are gone
    assert not page.locator("button:has-text('Export Zoho (CSV)')").is_visible(), "Old Export Zoho button must NOT exist"
    assert not page.locator("button:has-text('Export Tally (XML)')").is_visible(), "Old Export Tally button must NOT exist"

    # Fill dates
    page.fill("#exportFromDate", "2026-10-01")
    page.fill("#exportToDate", "2026-10-28")

    # Click new Export button in accounting card
    acc_export_btn = page.locator(".auto-style-618605 button:has-text('Export')")
    assert acc_export_btn.is_visible(), "Unified Export button must be visible in Accounting Export"
    acc_export_btn.click()
    page.wait_for_timeout(500)

    modal = page.locator("#universalExportModal")
    assert modal.is_visible(), "Universal export modal must open"
    assert modal.locator(".export-format-card:has-text('Zoho Books')").is_visible(), "Zoho Books option must be present"
    assert modal.locator(".export-format-card:has-text('Tally ERP')").is_visible(), "Tally ERP option must be present"
    assert modal.locator(".export-format-card:has-text('Standard Excel / CSV')").is_visible(), "Excel / CSV option must be present"

    shot1 = os.path.join(artifact_dir, "export_modal_accounting_verified.png")
    page.screenshot(path=shot1)
    print(f"Captured accounting export modal: {shot1}")

    # Close modal
    modal.locator("button:has-text('Cancel')").click()
    page.wait_for_timeout(400)
    assert not modal.is_visible(), "Modal must be closed"

    # -------------------------------------------------------------
    # 2. TEST DAILY MILK REGISTER EXPORT
    # -------------------------------------------------------------
    print("Testing Daily Milk Register Export...")
    page.evaluate("showSection('dailyRegisterSection'); loadDailyRegister();")
    page.wait_for_timeout(800)

    reg_export_btn = page.locator("#dailyRegisterSection button:has-text('Export')")
    assert reg_export_btn.is_visible(), "Unified Export button must be visible in Daily Register"
    reg_export_btn.click()
    page.wait_for_timeout(500)

    assert modal.is_visible(), "Universal export modal must open from Daily Register"
    assert modal.locator(".export-format-card:has-text('Microsoft Excel Workbook')").is_visible(), "Excel option must be present"
    assert modal.locator(".export-format-card:has-text('Official PDF Document')").is_visible(), "PDF option must be present"

    shot2 = os.path.join(artifact_dir, "export_modal_register_verified.png")
    page.screenshot(path=shot2)
    print(f"Captured register export modal: {shot2}")

    # Close modal
    modal.locator("button:has-text('Cancel')").click()
    page.wait_for_timeout(400)
    assert not modal.is_visible(), "Modal must be closed"

    # -------------------------------------------------------------
    # 3. TEST OVERALL REPORT EXPORT
    # -------------------------------------------------------------
    print("Testing Overall Report Export...")
    page.evaluate("showSection('authorPassbookSection'); initAuthorPassbook(); switchPortalTab('overallReport');")
    page.wait_for_timeout(1000)

    ov_export_btn = page.locator("#portalTabOverallReport button:has-text('Export')")
    assert ov_export_btn.is_visible(), "Unified Export button must be visible in Overall Report"
    ov_export_btn.click()
    page.wait_for_timeout(500)

    assert modal.is_visible(), "Universal export modal must open from Overall Report"
    assert modal.locator(".export-format-card:has-text('CSV Spreadsheet')").is_visible(), "CSV option must be present"
    assert modal.locator(".export-format-card:has-text('Center Overall PDF Statement')").is_visible(), "PDF option must be present"

    shot3 = os.path.join(artifact_dir, "export_modal_overall_report_verified.png")
    page.screenshot(path=shot3)
    print(f"Captured overall report export modal: {shot3}")

    # Close modal
    modal.locator("button:has-text('Cancel')").click()
    page.wait_for_timeout(400)
    assert not modal.is_visible(), "Modal must be closed"

    # -------------------------------------------------------------
    # 4. TEST DETAILED MILK REPORT EXPORT
    # -------------------------------------------------------------
    print("Testing Detailed Milk Report Export...")
    page.evaluate("showSection('reportSection');")
    page.fill("#fromDate", "2026-10-01")
    page.fill("#toDate", "2026-10-28")
    page.evaluate("loadMilkReport();")
    page.wait_for_timeout(1000)

    det_export_btn = page.locator("#reportSection button:has-text('Export')")
    assert det_export_btn.is_visible(), "Unified Export button must be visible in Detailed Milk Report"
    det_export_btn.click()
    page.wait_for_timeout(500)

    assert modal.is_visible(), "Universal export modal must open from Detailed Milk Report"
    assert modal.locator(".export-format-card:has-text('CSV Spreadsheet')").is_visible(), "CSV option must be present"
    assert modal.locator(".export-format-card:has-text('Print / Save as PDF')").is_visible(), "Print option must be present"

    shot4 = os.path.join(artifact_dir, "export_modal_detailed_milk_verified.png")
    page.screenshot(path=shot4)
    print(f"Captured detailed milk export modal: {shot4}")

    # Close modal
    modal.locator("button:has-text('Cancel')").click()
    page.wait_for_timeout(400)
    assert not modal.is_visible(), "Modal must be closed"

    browser.close()
    print("ALL UNIVERSAL EXPORT MODAL TESTS PASSED SUCCESSFULLY!")
