# scripts/verify_overall_report_position.py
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
screenshot_1 = os.path.join(artifact_dir, "overall_report_near_download_pdf_top_bar.png")
screenshot_2 = os.path.join(artifact_dir, "overall_report_opened_from_top_button.png")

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

    dialogs = []
    page.on("dialog", lambda d: (dialogs.append(d.message), d.accept()))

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

    # Open Member Account & Payout Portal using correct showSection
    page.evaluate("""() => {
        if (typeof showSection === 'function') {
            showSection('authorPassbookSection');
        }
        if (typeof initAuthorPassbook === 'function') {
            initAuthorPassbook();
        }
    }""")
    page.wait_for_timeout(1000)

    # 1. Verify existence of both buttons and check their positions
    pdf_btn = page.locator("#btnDownloadPassbookPDF")
    overall_btn = page.locator("#btnAuthorOverallReportTop")

    assert pdf_btn.is_visible(), "Download PDF button should be visible"
    assert overall_btn.is_visible(), "Overall Report button near Download PDF should be visible"

    pdf_box = pdf_btn.bounding_box()
    ov_box = overall_btn.bounding_box()
    print(f"Download PDF position: {pdf_box}")
    print(f"Overall Report position: {ov_box}")

    # Verify they are side-by-side
    y_diff = abs(pdf_box["y"] - ov_box["y"])
    x_dist = ov_box["x"] - (pdf_box["x"] + pdf_box["width"])
    print(f"Y diff: {y_diff:.2f}px, X distance: {x_dist:.2f}px")
    assert y_diff < 15, f"Buttons should be aligned on the same row, but y_diff is {y_diff}"
    assert abs(x_dist) < 25, f"Buttons should be right next to each other, but x_dist is {x_dist}"

    # Capture screenshot of the top bar
    page.screenshot(path=screenshot_1)
    print(f"Saved screenshot: {screenshot_1}")

    # 2. Click Overall Report button from top action bar
    overall_btn.click()
    page.wait_for_timeout(2000)

    # Check if portalTabOverallReport is visible
    ov_tab = page.locator("#portalTabOverallReport")
    assert ov_tab.is_visible(), "portalTabOverallReport should be visible after clicking top Overall Report button"

    # Check that table rows exist
    tbody_text = page.locator("#ovReportTableBody").inner_text()
    print(f"Overall report table text snippet:\n{tbody_text[:300]}")

    # Verify that inside Overall Report, Download PDF button exists beside Export
    ov_dl_pdf = page.locator("#portalTabOverallReport button:has-text('Download PDF')")
    assert ov_dl_pdf.is_visible(), "Download PDF button inside Overall Report should be visible"

    page.screenshot(path=screenshot_2)
    print(f"Saved screenshot: {screenshot_2}")

    # 3. Test clicking top Download PDF while on Overall Report tab (should not throw 'Please select a member first')
    dialogs.clear()
    pdf_btn.click()
    page.wait_for_timeout(1000)
    assert "Please select a member first." not in dialogs, f"Should not alert 'Please select a member first', got: {dialogs}"
    print("Successfully verified Download PDF on Overall Report tab without member selection alert!")

    browser.close()
    print("ALL VERIFICATIONS PASSED SUCCESSFULLY!")
