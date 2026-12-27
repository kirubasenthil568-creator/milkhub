import os, sys
from playwright.sync_api import sync_playwright
sys.path.insert(0, 'backend')
import app

base_url = 'http://127.0.0.1:5000'
artifact_dir = r'C:\Users\kirub\.gemini\antigravity\brain\4f2ac092-1ae9-4955-8005-a7aac9a37e79'
serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_admin = serializer.dumps({'author_id': '8371834D', 'author_name': 'kiruba', 'role': 'admin'})

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={'width': 1400, 'height': 900})
    context.add_cookies([{'name': 'session', 'value': cookie_admin, 'domain': '127.0.0.1', 'path': '/'}])
    page = context.new_page()

    page.goto(f'{base_url}/author.html')
    page.evaluate("""() => {
        localStorage.clear();
        localStorage.setItem('author_id', '8371834D');
        localStorage.setItem('author_name', 'kiruba');
        localStorage.setItem('milk_center_name', 'Kiruba Dairy Collection Center');
        localStorage.setItem('role', 'admin');
    }""")
    page.goto(f'{base_url}/author.html')
    page.wait_for_load_state('networkidle')
    page.wait_for_timeout(500)

    page.evaluate("openMemberFullDetailsModal('1001');")
    page.wait_for_timeout(1000)

    card = page.locator('#memberDetailsModal .animal-card').first
    assert card.is_visible()
    chips = card.locator('.animal-status-chip').all_text_contents()
    print('Card status chips:', chips)

    shot_path = os.path.join(artifact_dir, 'member_modal_card_reloaded.png')
    page.screenshot(path=shot_path)
    print('Screenshot saved:', shot_path)
    browser.close()
