import sys
import os
sys.path.insert(0, 'backend')
import app
from playwright.sync_api import sync_playwright

serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_val = serializer.dumps({'user_id': '1001', 'author_id': '8371834D', 'user_name': 'karthick', 'role': 'farmer'})

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context()
    context.add_cookies([{'name': 'session', 'value': cookie_val, 'domain': '127.0.0.1', 'path': '/'}])
    page = context.new_page()
    page.goto('http://127.0.0.1:5000/index.html')

    with page.expect_download() as download_info:
        page.evaluate("() => { window.location.href = 'http://127.0.0.1:5000/download_receipt/252'; }")
    download = download_info.value
    print('Download suggested filename:', download.suggested_filename)
    save_path = os.path.join('reports', download.suggested_filename)
    download.save_as(save_path)
    print('Saved downloaded file to:', save_path)
    print('File size:', os.path.getsize(save_path))
    browser.close()
