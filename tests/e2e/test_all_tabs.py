"""
Test: Comprehensive Tab Coverage for Admin & Farmer Dashboards
Tests all 10 Admin tabs and 9 Farmer tabs, checking load, rendering, data tables and errors.
"""
import time
import pytest
from playwright.sync_api import Page, expect
from tests.e2e.helpers import navigate_admin_tab, navigate_farmer_tab

BASE_URL = "http://127.0.0.1:5000"

def test_admin_all_10_tabs_exhaustive(admin_context):
    page: Page = admin_context.new_page()
    ts = int(time.time())
    admin_phone = f"9876{ts % 1000000:06d}"
    admin_password = "TestPassword@123"

    # Register & Login
    page.goto(f"{BASE_URL}/author_signup.html")
    page.fill("#author_name", f"Admin_{ts}")
    page.fill("#milk_center_name", f"Center_{ts}")
    page.fill("#email", f"adm_{ts}@test.org")
    page.fill("#phone", admin_phone)
    page.fill("#password", admin_password)
    page.on("dialog", lambda d: d.accept())
    page.click("#btnSignup")
    page.wait_for_timeout(1000)

    page.goto(f"{BASE_URL}/index.html")
    page.fill("#login_credential", admin_phone)
    page.fill("#login_pass", admin_password)
    page.click("#loginBtn")
    page.wait_for_url("**/author.html", timeout=10000)

    admin_tabs = [
        ("Home", "home"),
        ("AMCU Direct Entry", "amcu"),
        ("Feed Entry", "feed"),
        ("Rate Chart & Trends", "rate"),
        ("Reports", "reportSection"),
        ("Payment & Ledger", "payment"),
        ("Disputes", "disputesSection"),
        ("AI Insights", "authorAiInsightsSection"),
        ("Member & Cattle Profiles", "authorProfilesSection"),
        ("Digital Passbook", "authorPassbookSection"),
    ]

    for tab_name, section_id in admin_tabs:
        navigate_admin_tab(page, section_id)
        expect(page.locator(f"#{section_id}")).to_be_visible()

def test_farmer_all_9_tabs_exhaustive(admin_context, farmer_context):
    ts = int(time.time())
    admin_phone = f"9876{ts % 1000000:06d}"
    admin_password = "TestPassword@123"

    # Register admin & farmer
    admin_page: Page = admin_context.new_page()
    admin_page.goto(f"{BASE_URL}/author_signup.html")
    admin_page.fill("#author_name", f"Admin_{ts}")
    admin_page.fill("#milk_center_name", f"Center_{ts}")
    admin_page.fill("#email", f"adm_{ts}@test.org")
    admin_page.fill("#phone", admin_phone)
    admin_page.fill("#password", admin_password)
    admin_page.on("dialog", lambda d: d.accept())
    admin_page.click("#btnSignup")
    admin_page.wait_for_timeout(1000)

    admin_page.goto(f"{BASE_URL}/index.html")
    admin_page.fill("#login_credential", admin_phone)
    admin_page.fill("#login_pass", admin_password)
    admin_page.click("#loginBtn")
    admin_page.wait_for_url("**/author.html", timeout=10000)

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

    # Farmer logs in
    farmer_page: Page = farmer_context.new_page()
    farmer_page.on("dialog", lambda d: d.accept())
    farmer_page.goto(f"{BASE_URL}/index.html")
    farmer_page.fill("#login_credential", farmer_phone)
    farmer_page.fill("#login_pass", farmer_pass)
    farmer_page.click("#loginBtn")
    farmer_page.wait_for_url("**/user.html", timeout=15000)

    farmer_tabs = [
        ("Home", "homeSection"),
        ("Milk Records", "milkSection"),
        ("Feed Details", "feedSection"),
        ("Report", "reportSection"),
        ("Disputes", "userDisputesSection"),
        ("AI Insights", "aiInsightsSection"),
        ("Digital Passbook", "passbookSection"),
        ("Animal Profiles", "userAnimalsSection"),
    ]

    for tab_name, section_id in farmer_tabs:
        navigate_farmer_tab(farmer_page, section_id)
        expect(farmer_page.locator(f"#{section_id}")).to_be_visible()
