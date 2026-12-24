"""
Test: Administrator Registration, Field Validation & Login
"""
import time
import pytest
from playwright.sync_api import Page, expect

BASE_URL = "http://127.0.0.1:5000"

def test_admin_registration_and_login(admin_context):
    page: Page = admin_context.new_page()
    ts = int(time.time())
    admin_name = f"Admin_{ts}"
    center_name = f"CoopCenter_{ts}"
    admin_email = f"admin_{ts}@e2etest.org"
    admin_phone = f"9876{ts % 1000000:06d}"
    admin_password = "TestPassword@123"

    # Step 1: Open Registration Page
    page.goto(f"{BASE_URL}/author_signup.html")
    expect(page).to_have_title("Author Signup")

    # Step 2: Test field validation (short password)
    page.fill("#author_name", admin_name)
    page.fill("#milk_center_name", center_name)
    page.fill("#email", admin_email)
    page.fill("#phone", admin_phone)
    page.fill("#password", "short")
    
    # Listen to alert
    dialog_messages = []
    def handle_dialog(dialog):
        dialog_messages.append(dialog.message)
        dialog.accept()
    page.on("dialog", handle_dialog)
    
    page.click("button:has-text('Signup')")
    page.wait_for_timeout(1000)
    assert any("at least 8" in msg or "Password" in msg for msg in dialog_messages), (
        f"Expected password validation alert, got: {dialog_messages}"
    )

    # Step 3: Register with valid password
    page.fill("#password", admin_password)
    page.click("button:has-text('Signup')")
    page.wait_for_timeout(1500)

    # Should redirect to index.html (Login)
    expect(page).to_have_url(f"{BASE_URL}/index.html")

    # Step 4: Login with newly registered administrator
    page.fill("#login_credential", admin_phone)
    page.fill("#login_pass", admin_password)
    page.click("#loginBtn")

    # Verify redirection to author.html (Admin Dashboard)
    page.wait_for_url("**/author.html", timeout=10000)
    assert "author.html" in page.url
    page.wait_for_selector(".sidebar-nav", timeout=5000)
