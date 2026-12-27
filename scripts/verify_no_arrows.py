import os
import sys
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, "backend")
import app

base_url = "http://127.0.0.1:5000"
artifact_dir = r"C:\Users\kirub\.gemini\antigravity\brain\4f2ac092-1ae9-4955-8005-a7aac9a37e79"
os.makedirs(artifact_dir, exist_ok=True)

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

    page.goto(f"{base_url}/author.html")
    page.evaluate("""() => {
        localStorage.clear();
        localStorage.setItem("author_id", "8371834D");
        localStorage.setItem("author_name", "kiruba");
        localStorage.setItem("milk_center_name", "Kiruba Dairy Collection Center");
        localStorage.setItem("role", "admin");
    }""")
    page.goto(f"{base_url}/author.html")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(600)

    # 1. Switch to AMCU section
    page.evaluate("showSection('amcu');")
    page.wait_for_timeout(500)

    # Hover and focus on amcuQuantity
    qty_input = page.locator("#amcuQuantity")
    assert qty_input.is_visible()
    qty_input.hover()
    qty_input.focus()
    page.wait_for_timeout(300)

    # Verify appearance style via JS
    appearance = page.evaluate("""() => {
        const inp = document.getElementById('amcuQuantity');
        return window.getComputedStyle(inp).getPropertyValue('appearance');
    }""")
    print(f"AMCU Quantity input computed appearance: {appearance}")
    assert appearance in ["textfield", "none"], f"Expected textfield/none, got {appearance}"

    # Take screenshot of AMCU input with focus
    amcu_shot = os.path.join(artifact_dir, "no_arrows_amcu_verified.png")
    page.screenshot(path=amcu_shot)
    print(f"Captured: {amcu_shot}")

    # 2. Open Animal Modal and check Lactation Number input
    page.evaluate("openAuthorAnimalModal();")
    page.wait_for_timeout(500)

    lactation_input = page.locator("#authorAnimalLactation")
    assert lactation_input.is_visible()
    lactation_input.hover()
    lactation_input.focus()
    page.wait_for_timeout(300)

    lact_appearance = page.evaluate("""() => {
        const inp = document.getElementById('authorAnimalLactation');
        return window.getComputedStyle(inp).getPropertyValue('appearance');
    }""")
    print(f"Animal Lactation input computed appearance: {lact_appearance}")
    assert lact_appearance in ["textfield", "none"], f"Expected textfield/none, got {lact_appearance}"

    modal_shot = os.path.join(artifact_dir, "no_arrows_animal_modal_verified.png")
    page.screenshot(path=modal_shot)
    print(f"Captured: {modal_shot}")

    browser.close()
    print("=== ARROW REMOVAL TESTS PASSED SUCCESSFULLY! ===")
