import sys
sys.path.insert(0, 'backend')
import app
from playwright.sync_api import sync_playwright

serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_val = serializer.dumps({"author_id": "8371834D", "author_name": "kiruba", "role": "admin"})

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context()
    ctx.add_cookies([{"name": "session", "value": cookie_val, "domain": "127.0.0.1", "path": "/"}])
    page = ctx.new_page()
    page.goto('http://127.0.0.1:5000/index.html')
    page.evaluate("""() => {
        localStorage.setItem("author_id", "8371834D");
        localStorage.setItem("role", "admin");
    }""")
    page.goto('http://127.0.0.1:5000/author.html', wait_until='networkidle')
    res = page.evaluate("""() => {
        document.getElementById('exportFromDate').value = '2026-10-01';
        document.getElementById('exportToDate').value = '2026-10-28';
        openExportFormatModal('accounting');
        const el = document.querySelector('.export-format-icon i');
        const sheets = Array.from(document.styleSheets);
        const rules = [];
        for (const sheet of sheets) {
            try {
                for (const rule of sheet.cssRules) {
                    if (rule.selectorText && el.matches(rule.selectorText)) {
                        rules.push({ selector: rule.selectorText, cssText: rule.cssText });
                    }
                }
            } catch (e) {}
        }
        return rules;
    }""")
    for r in res:
        print(r)
    b.close()
