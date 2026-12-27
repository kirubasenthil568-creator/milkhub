import json
import sys
sys.path.insert(0, "backend")
import app
from playwright.sync_api import sync_playwright

serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_admin = serializer.dumps({
    "author_id": "8371834D",
    "author_name": "kiruba",
    "role": "admin"
})

with sync_playwright() as p:
    browser = p.chromium.launch()
    context = browser.new_context(viewport={"width": 1400, "height": 900})
    context.add_cookies([
        {"name": "session", "value": cookie_admin, "domain": "127.0.0.1", "path": "/"}
    ])
    page = context.new_page()
    page.goto("http://127.0.0.1:5000/author.html")
    page.evaluate("""() => {
        localStorage.clear();
        localStorage.setItem('author_id', '8371834D');
        localStorage.setItem('author_name', 'kiruba');
        localStorage.setItem('role', 'admin');
    }""")
    page.goto("http://127.0.0.1:5000/author.html")
    page.wait_for_load_state("networkidle")
    page.evaluate("showSection('authorProfilesSection'); switchProfilesTab('members');")
    
    res = page.evaluate("""() => {
        const icon = document.querySelector('.pwd-input-wrap .password-toggle-btn i');
        if (!icon) return { error: 'No icon found' };
        
        const matched = [];
        for (const sheet of document.styleSheets) {
            try {
                for (const rule of sheet.cssRules) {
                    if (rule.selectorText && icon.matches(rule.selectorText)) {
                        matched.push({ selector: rule.selectorText, css: rule.cssText, sheet: sheet.href });
                    }
                }
            } catch(e) {}
        }
        
        // Also check ::before matching rules
        const matchedBefore = [];
        for (const sheet of document.styleSheets) {
            try {
                for (const rule of sheet.cssRules) {
                    if (rule.selectorText && (rule.selectorText.includes('.fa-eye') || rule.selectorText.includes('fa-solid'))) {
                        matchedBefore.push({ selector: rule.selectorText, css: rule.cssText, sheet: sheet.href });
                    }
                }
            } catch(e) {}
        }
        
        return {
            classes: icon.className,
            matched,
            matchedBefore,
            fontAwesomeLoaded: Array.from(document.styleSheets).some(s => s.href && s.href.includes('font-awesome'))
        };
    }""")
    
    print(json.dumps(res, indent=2))
    browser.close()
