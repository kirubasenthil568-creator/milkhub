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

    print("Navigating to author.html AMCU section...")
    page.goto(f"{base_url}/author.html")
    page.wait_for_timeout(1000)

    page.evaluate("showSection('amcu');")
    page.wait_for_timeout(1000)

    # 1. Verify AMCU main collection screen
    amcu_section = page.locator("#amcu")
    assert amcu_section.is_visible(), "AMCU section should be visible"

    modal = page.locator("#amcuSettingsModal")
    assert not modal.is_visible(), "#amcuSettingsModal must be closed by default"

    hw_panel = page.locator("#amcuHardwarePanel")
    assert not hw_panel.is_visible(), "#amcuHardwarePanel should NOT be visible on main screen when modal is closed"

    entry_wrap = page.locator(".amcu-entry-wrap")
    assert entry_wrap.is_visible(), "Entry table must be visible on main AMCU screen"

    screenshot1 = os.path.join(artifact_dir, "amcu_clean_collection_screen_verified.png")
    page.screenshot(path=screenshot1)
    print(f"Captured clean AMCU screen: {screenshot1}")

    # 2. Click Settings button inside AMCU toolbar
    print("Clicking Settings button to open AMCU settings...")
    page.click(".amcu-toolbar button:has-text('Settings')")
    page.wait_for_timeout(600)

    assert modal.is_visible(), "#amcuSettingsModal must open on click"
    assert hw_panel.is_visible(), "#amcuHardwarePanel must be visible inside #amcuSettingsModal"

    btn_serial = modal.locator("#btnWebSerial")
    assert btn_serial.is_visible(), "Connect COM Port button must be visible"

    btn_test = modal.locator(".hw-btn-test")
    assert btn_test.is_visible(), "Test Machine button must be visible"

    btn_diag = modal.locator(".hw-btn-diag")
    assert btn_diag.is_visible(), "Diagnostics button must be visible"

    btn_guide = modal.locator(".hw-btn-info")
    assert btn_guide.is_visible(), "Guide button must be visible"

    screenshot2 = os.path.join(artifact_dir, "amcu_settings_modal_hardware_verified.png")
    page.screenshot(path=screenshot2)
    print(f"Captured open AMCU settings modal: {screenshot2}")

    # 3. Test Machine (F10) simulation
    print("Clicking Test Machine (F10)...")
    btn_test.click()
    page.wait_for_timeout(1500)

    reading_card = modal.locator("#hwReadingCard")
    assert reading_card.is_visible(), "#hwReadingCard must become visible with test reading"
    fat_val = modal.locator("#hwFatVal").inner_text()
    snf_val = modal.locator("#hwSnfVal").inner_text()
    clr_val = modal.locator("#hwClrVal").inner_text()
    print(f"Hardware simulated reading: FAT={fat_val}%, SNF={snf_val}%, CLR={clr_val}")

    screenshot3 = os.path.join(artifact_dir, "amcu_settings_reading_ingested_verified.png")
    page.screenshot(path=screenshot3)
    print(f"Captured reading ingested in settings modal: {screenshot3}")

    # 4. Close Settings modal
    print("Closing AMCU Settings modal...")
    modal.locator("button:has-text('Done / Close')").click()
    page.wait_for_timeout(500)

    assert not modal.is_visible(), "#amcuSettingsModal should be closed now"

    # Verify AMCU inputs are filled with the simulated reading
    amcu_fat = page.locator("#amcuFat").input_value()
    amcu_snf = page.locator("#amcuSnf").input_value()
    amcu_clr = page.locator("#amcuClr").input_value()
    print(f"AMCU inputs populated: FAT={amcu_fat}, SNF={amcu_snf}, CLR={amcu_clr}")
    assert float(amcu_fat) == float(fat_val), f"Expected {fat_val}, got {amcu_fat}"
    assert float(amcu_clr) == float(clr_val), f"Expected {clr_val}, got {amcu_clr}"
    assert abs(float(amcu_snf) - float(snf_val)) < 0.1, f"Expected approx {snf_val}, got {amcu_snf}"

    screenshot4 = os.path.join(artifact_dir, "amcu_table_populated_from_settings_test.png")
    page.screenshot(path=screenshot4)
    print(f"Captured AMCU table populated: {screenshot4}")

    # 5. Also test clicking the gear icon ⚙️
    print("Testing ⚙️ gear button...")
    page.click("button[title='AMCU Settings']")
    page.wait_for_timeout(500)
    assert modal.is_visible(), "#amcuSettingsModal must open via gear icon"
    modal.locator("button:has-text('Done / Close')").click()
    page.wait_for_timeout(500)
    assert not modal.is_visible(), "#amcuSettingsModal must close via Done / Close"

    # 6. Also test clicking the analyzer telemetry chip
    print("Testing telemetry chip click...")
    page.click(".amcu-hardware-telemetry-strip .amcu-telemetry-chip:has-text('Analyzer')")
    page.wait_for_timeout(500)
    assert modal.is_visible(), "#amcuSettingsModal must open via telemetry chip click"
    modal.locator("button:has-text('Done / Close')").click()
    page.wait_for_timeout(500)
    assert not modal.is_visible(), "#amcuSettingsModal must close"

    browser.close()
    print("ALL AMCU SETTINGS RELOCATION TESTS PASSED SUCCESSFULLY!")
