"""
Test: Role Authorization & Cross-Boundary Isolation
1. Backend API authorization checks (Admin endpoints block unauthenticated or farmer requests)
2. Verify role-based session isolation
"""
import pytest
from playwright.sync_api import Page

BASE_URL = "http://127.0.0.1:5000"

def test_admin_api_requires_authorization(admin_context):
    page: Page = admin_context.new_page()
    # Direct API request without admin session cookies
    response = page.request.get(f"{BASE_URL}/api/admin/requests")
    assert response.status in [401, 403, 302], f"Expected 401/403/302, got {response.status}"

def test_add_user_requires_admin_session(admin_context):
    page: Page = admin_context.new_page()
    response = page.request.post(f"{BASE_URL}/add_user", data={
        "user_id": "test_hack",
        "name": "Hack User",
        "phone": "9999999999",
        "password": "Password123"
    })
    # Must reject unauthenticated creation
    assert response.status in [400, 401, 403], f"Expected rejection, got {response.status}"

def test_farmer_passbook_api_requires_auth(farmer_context):
    page: Page = farmer_context.new_page()
    response = page.request.get(f"{BASE_URL}/api/farmer/passbook")
    assert response.status in [401, 403, 302], f"Expected 401/403/302, got {response.status}"
