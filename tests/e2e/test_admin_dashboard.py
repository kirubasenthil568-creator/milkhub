"""
Test: Administrator Dashboard Tabs, Forms, Validations & Persisted Data
"""
import time
import pytest
from playwright.sync_api import Page, expect
from tests.e2e.helpers import open_sidebar_if_closed, navigate_admin_tab

BASE_URL = "http://127.0.0.1:5000"

def test_admin_dashboard_navigation_and_tabs(admin_context):
    page: Page = admin_context.new_page()
    ts = int(time.time())
    admin_phone = f"9876{ts % 1000000:06d}"
    admin_password = "TestPassword@123"

    # Register admin
    page.goto(f"{BASE_URL}/author_signup.html")
    page.fill("#author_name", f"Admin_{ts}")
    page.fill("#milk_center_name", f"Center_{ts}")
    page.fill("#email", f"adm_{ts}@test.org")
    page.fill("#phone", admin_phone)
    page.fill("#password", admin_password)
    
    page.on("dialog", lambda d: d.accept())
    page.click("button:has-text('Signup')")
    page.wait_for_timeout(2500)

    # Login
    page.goto(f"{BASE_URL}/index.html")
    page.fill("#login_credential", admin_phone)
    page.fill("#login_pass", admin_password)
    page.click("#loginBtn")
    page.wait_for_url("**/author.html", timeout=10000)

    # Test all 10 Admin Tabs
    tabs = [
        "home",
        "amcu",
        "feed",
        "rate",
        "reportSection",
        "payment",
        "disputesSection",
        "authorAiInsightsSection",
        "authorProfilesSection",
        "authorPassbookSection"
    ]

    for tab in tabs:
        navigate_admin_tab(page, tab)
        expect(page.locator(f"#{tab}")).to_be_visible()
