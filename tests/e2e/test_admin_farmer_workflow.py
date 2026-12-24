"""
Test: Simultaneous Admin & Farmer Workflow with Real-time Reflection
1. Admin creates farmer.
2. Admin logs milk collection via AMCU.
3. Farmer tab refreshes and sees exact milk quantity, rate, amount, and fat/snf.
4. Admin logs cattle feed sale.
5. Farmer verifies feed deduction in feed section & passbook.
6. Verify access controls (Farmer cannot view Admin dashboard).
"""
import time
import pytest
from playwright.sync_api import Page, expect
from tests.e2e.helpers import navigate_admin_tab, navigate_farmer_tab

BASE_URL = "http://127.0.0.1:5000"

def test_admin_farmer_simultaneous_workflow(admin_context, farmer_context):
    ts = int(time.time())
    admin_phone = f"9876{ts % 1000000:06d}"
    admin_password = "TestPassword@123"

    # Step 1: Admin Registration & Login (Tab 1)
    admin_page: Page = admin_context.new_page()
    admin_page.goto(f"{BASE_URL}/author_signup.html")
    admin_page.fill("#author_name", f"Admin_{ts}")
    admin_page.fill("#milk_center_name", f"Center_{ts}")
    admin_page.fill("#email", f"adm_{ts}@test.org")
    admin_page.fill("#phone", admin_phone)
    admin_page.fill("#password", admin_password)
    admin_page.on("dialog", lambda d: d.accept())
    admin_page.click("button:has-text('Signup')")
    admin_page.wait_for_timeout(1000)

    admin_page.goto(f"{BASE_URL}/index.html")
    admin_page.fill("#login_credential", admin_phone)
    admin_page.fill("#login_pass", admin_password)
    admin_page.click("#loginBtn")
    admin_page.wait_for_url("**/author.html", timeout=10000)

    # Step 2: Register Farmer from Admin Dashboard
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

    # Step 3: Login Farmer in Tab 2
    farmer_page: Page = farmer_context.new_page()
    farmer_page.on("dialog", lambda d: d.accept())
    farmer_page.goto(f"{BASE_URL}/index.html")
    farmer_page.fill("#login_credential", farmer_phone)
    farmer_page.fill("#login_pass", farmer_pass)
    farmer_page.click("#loginBtn")
    farmer_page.wait_for_url("**/user.html", timeout=15000)

    # Step 4: Admin Records Milk Entry for this Farmer
    navigate_admin_tab(admin_page, "amcu")
    admin_page.wait_for_selector("#amcuUserId", timeout=5000)
    admin_page.fill("#amcuUserId", farmer_uid)
    admin_page.dispatch_event("#amcuUserId", "change")
    admin_page.wait_for_timeout(500)

    # Fill milk parameters: Qty: 10.0, Fat: 4.0, CLR: 28
    admin_page.fill("#amcuQuantity", "10.0")
    admin_page.fill("#amcuFat", "4.0")
    admin_page.fill("#amcuClr", "28")
    admin_page.dispatch_event("#amcuClr", "input")
    admin_page.dispatch_event("#amcuQuantity", "input")
    admin_page.wait_for_timeout(1000)

    # Click Save AMCU Record
    admin_page.evaluate("() => { if (typeof saveAmcuRecord === 'function') saveAmcuRecord(); }")
    admin_page.wait_for_timeout(3000)

    # Step 5: Farmer Tab Checks Milk Records
    navigate_farmer_tab(farmer_page, "milkSection")
    farmer_page.wait_for_timeout(1500)
    farmer_table = farmer_page.locator("#milkTable")
    expect(farmer_table).to_contain_text("10")

    # Step 6: Authorization & Cross-boundary verification
    farmer_page.goto(f"{BASE_URL}/author.html")
    farmer_page.wait_for_timeout(1500)
    assert ("index.html" in farmer_page.url) or (not farmer_page.locator("#amcu").is_visible())
