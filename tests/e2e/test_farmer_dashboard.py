"""
Test: Farmer Dashboard Navigation, Tabs, Milk Logs, Feed & Profiles
"""
import time
import pytest
from playwright.sync_api import Page, expect
from tests.e2e.helpers import navigate_admin_tab, navigate_farmer_tab

BASE_URL = "http://127.0.0.1:5000"

def test_farmer_dashboard_tabs(farmer_context, admin_context):
    ts = int(time.time())
    admin_phone = f"9876{ts % 1000000:06d}"
    admin_password = "TestPassword@123"

    # Step 1: Create Admin & Farmer via Admin Page
    admin_page: Page = admin_context.new_page()
    admin_page.goto(f"{BASE_URL}/author_signup.html")
    admin_page.fill("#author_name", f"Admin_{ts}")
    admin_page.fill("#milk_center_name", f"Center_{ts}")
    admin_page.fill("#email", f"adm_{ts}@test.org")
    admin_page.fill("#phone", admin_phone)
    admin_page.fill("#password", admin_password)
    admin_page.on("dialog", lambda d: d.accept())
    admin_page.click("button:has-text('Signup')")
    admin_page.wait_for_url("**/index.html", timeout=10000)
    admin_page.fill("#login_credential", admin_phone)
    admin_page.fill("#login_pass", admin_password)
    admin_page.click("#loginBtn")
    admin_page.wait_for_url("**/author.html", timeout=10000)

    # Register farmer in Admin Dashboard
    navigate_admin_tab(admin_page, "authorProfilesSection")
    farmer_uid = f"F{ts % 100000}"
    farmer_phone = f"9123{ts % 1000000:06d}"
    farmer_pass = "FarmerPass@123"

    admin_page.fill("#nav_uid", farmer_uid)
    admin_page.fill("#nav_uname", f"Farmer_{farmer_uid}")
    admin_page.fill("#nav_userPhone", farmer_phone)
    admin_page.fill("#nav_pwd", farmer_pass)
    admin_page.click("#btnAddNavUser")
    admin_page.wait_for_timeout(2000)

    # Step 2: In Farmer Context, Login as Farmer
    farmer_page: Page = farmer_context.new_page()
    farmer_page.on("dialog", lambda d: d.accept())
    farmer_page.goto(f"{BASE_URL}/index.html")
    farmer_page.fill("#login_credential", farmer_phone)
    farmer_page.fill("#login_pass", farmer_pass)
    farmer_page.click("#loginBtn")
    farmer_page.wait_for_url("**/user.html", timeout=15000)

    # Step 3: Test Farmer Dashboard Tabs
    tabs = [
        "homeSection",
        "milkSection",
        "feedSection",
        "reportSection",
        "userDisputesSection",
        "aiInsightsSection",
        "passbookSection",
        "userAnimalsSection"
    ]

    for tab in tabs:
        navigate_farmer_tab(farmer_page, tab)
        expect(farmer_page.locator(f"#{tab}")).to_be_visible()
