from playwright.sync_api import sync_playwright
import sys
sys.path.insert(0, 'backend')
import app

serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_admin = serializer.dumps({'author_id': '8371834D', 'author_name': 'kiruba', 'role': 'admin'})

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    ctx = browser.new_context(viewport={'width': 1400, 'height': 900})
    ctx.add_cookies([{'name': 'session', 'value': cookie_admin, 'domain': '127.0.0.1', 'path': '/'}])
    page = ctx.new_page()
    page.goto('http://127.0.0.1:5000/author.html')
    page.wait_for_timeout(500)
    page.evaluate("openMemberFullDetailsModal('1001');")
    page.wait_for_timeout(300)

    card_box = page.locator('.member-details-modal-card').bounding_box()
    close_box = page.locator('#memberDetailsModal .cert-modal-close').bounding_box()
    print('Card bounding box:', card_box)
    print('Close button bounding box:', close_box)
    browser.close()
