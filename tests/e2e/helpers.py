"""
Helper utilities for Playwright E2E tests in Milk Hub ERP
"""
def open_sidebar_if_closed(page):
    """Ensures the responsive drawer sidebar is open before clicking nav items."""
    is_open = page.evaluate("() => document.querySelector('.sidebar') && document.querySelector('.sidebar').classList.contains('open')")
    if not is_open:
        page.evaluate("() => { if (typeof toggleSidebar === 'function') toggleSidebar(); }")
        page.wait_for_timeout(300)

def navigate_admin_tab(page, section_id):
    """Navigates to an admin tab using showSection with responsive fallback."""
    page.evaluate(f"() => {{ if (typeof showSection === 'function') showSection('{section_id}'); }}")
    page.wait_for_timeout(400)

def navigate_farmer_tab(page, section_id):
    """Navigates to a farmer tab using showUserSection with responsive fallback."""
    page.evaluate(f"() => {{ if (typeof showUserSection === 'function') showUserSection('{section_id}'); }}")
    page.wait_for_timeout(400)
