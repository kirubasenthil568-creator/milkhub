"""
Comprehensive Automated Multi-Tenant Isolation Security Test Suite
Tests isolation between Tenant A and Tenant B across:
- Admin member queries, profiles, and listings
- IDOR on receipts, GST invoices, and audit logs
- Deletes, updates, and creation of milk records, feed types, rate charts
- Financial reports, passbooks, registers, ledgers, exports
- Farmer self-service, certificates, requests, advances, disputes
"""

import pytest
import json
import uuid
from decimal import Decimal
from datetime import date, datetime
import sys
import os

# Add backend directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

from app import app, get_db
from werkzeug.security import generate_password_hash

@pytest.fixture(scope="module")
def client():
    app.config["TESTING"] = True
    app.config["RATELIMIT_ENABLED"] = False
    with app.test_client() as c:
        yield c

@pytest.fixture(scope="module")
def test_data():
    """
    Sets up two distinct tenants (Author A and Author B) in the MySQL database,
    each with their own farmers, milk records, feed records, rate charts, etc.
    """
    prefix = uuid.uuid4().hex[:6]
    aid_a = f"tenant_a_{prefix}"
    aid_b = f"tenant_b_{prefix}"
    
    uid_shared = f"F_{prefix}" # Same user_id in both tenants!
    uid_b_only = f"F2_{prefix}"
    
    con = get_db()
    cur = con.cursor(dictionary=True)
    
    try:
        pw_hash = generate_password_hash("SecretPassword123!")
        
        # 1. Create Authors
        cur.execute("""
            INSERT INTO authors (author_id, author_name, phone, password, email, milk_center_name)
            VALUES (%s, %s, %s, %s, %s, %s),
                   (%s, %s, %s, %s, %s, %s)
        """, (
            aid_a, f"Admin A {prefix}", f"91000{prefix[:5]}", pw_hash, f"admin_a_{prefix}@test.com", f"Dairy Center A {prefix}",
            aid_b, f"Admin B {prefix}", f"92000{prefix[:5]}", pw_hash, f"admin_b_{prefix}@test.com", f"Dairy Center B {prefix}"
        ))
        
        # 2. Create Farmers: Shared UID in both tenants, plus one in Tenant B
        cur.execute("""
            INSERT INTO users (user_id, login_id, user_name, phone, password, author_id, bank_account_no, ifsc_code)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s),
                   (%s, %s, %s, %s, %s, %s, %s, %s),
                   (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            uid_shared, uid_shared, f"Farmer A1 {prefix}", f"93000{prefix[:5]}", pw_hash, aid_a, "11112222333344", "SBIN0001111",
            uid_shared, uid_shared, f"Farmer B1 {prefix}", f"94000{prefix[:5]}", pw_hash, aid_b, "55556666777788", "SBIN0002222",
            uid_b_only, uid_b_only, f"Farmer B2 {prefix}", f"95000{prefix[:5]}", pw_hash, aid_b, "99990000111122", "SBIN0003333"
        ))
        
        # 3. Create Milk Records for Tenant A and Tenant B
        today = date.today()
        cur.execute("""
            INSERT INTO milk_records (author_id, user_id, user_name, date, shift, milk_type, quantity, fat, snf, per_litre, total_amount)
            VALUES (%s, %s, %s, %s, 'Morning', 'Cow', 10.0, 4.0, 8.5, 40.0, 400.0)
        """, (aid_a, uid_shared, f"Farmer A1 {prefix}", today))
        rec_id_a = cur.lastrowid

        cur.execute("""
            INSERT INTO milk_records (author_id, user_id, user_name, date, shift, milk_type, quantity, fat, snf, per_litre, total_amount)
            VALUES (%s, %s, %s, %s, 'Evening', 'Cow', 25.0, 4.5, 8.8, 45.0, 1125.0)
        """, (aid_b, uid_shared, f"Farmer B1 {prefix}", today))
        rec_id_b = cur.lastrowid
        
        # 4. Create Feed Details
        cur.execute("""
            INSERT INTO feed_details (author_id, user_id, date, feed_type, quantity, amount)
            VALUES (%s, %s, %s, 'Cattle Feed A', 2.0, 500.0)
        """, (aid_a, uid_shared, today))
        feed_id_a = cur.lastrowid

        cur.execute("""
            INSERT INTO feed_details (author_id, user_id, date, feed_type, quantity, amount)
            VALUES (%s, %s, %s, 'Premium Cattle Feed B', 5.0, 1500.0)
        """, (aid_b, uid_shared, today))
        feed_id_b = cur.lastrowid
        
        # 5. Create Rate Charts
        cur.execute("""
            INSERT INTO rate_charts (author_id, milk_type, ts1, ts2, kgfat, rate_inc)
            VALUES (%s, 'Cow', 9.0, 10.0, 8.0, 1.0),
                   (%s, 'Cow', 9.0, 10.0, 9.0, 1.5)
        """, (aid_a, aid_b))
        
        # 6. Create Feed Types
        cur.execute("""
            INSERT INTO feed_types (author_id, feed_name, feed_type, stock_quantity, unit_price)
            VALUES (%s, 'Feed A Type', 'Pellet', 50.0, 250.0),
                   (%s, 'Feed B Type', 'Mash', 100.0, 300.0)
        """, (aid_a, aid_b))
        feed_type_id_b = cur.lastrowid
        
        # 7. Create Update Requests
        cur.execute("""
            INSERT INTO update_requests (author_id, user_id, field_name, new_value, status)
            VALUES (%s, %s, 'user_name', 'Renamed Farmer B', 'pending')
        """, (aid_b, uid_shared))
        update_req_id_b = cur.lastrowid

        # 8. Create Disputes
        cur.execute("""
            INSERT INTO disputes (author_id, user_id, record_id, query_text, status)
            VALUES (%s, %s, %s, 'Wrong fat content for evening shift', 'open')
        """, (aid_b, uid_shared, rec_id_b))
        dispute_id_b = cur.lastrowid
        
        # 9. Create Supply Certificates
        cert_code_b = f"cert_{prefix}"
        cur.execute("""
            INSERT INTO supply_certificates (cert_code, author_id, user_id, period_from, period_to, total_litres, avg_fat, avg_snf, total_earnings)
            VALUES (%s, %s, %s, %s, %s, 100.0, 4.5, 8.5, 4500.0)
        """, (cert_code_b, aid_b, uid_shared, today, today))
        
        # 10. Create Farmer Requests
        cur.execute("""
            INSERT INTO farmer_requests (author_id, user_id, request_type, amount, status)
            VALUES (%s, %s, 'CASH_ADVANCE', 1000.0, 'PENDING')
        """, (aid_b, uid_shared))
        farmer_req_id_b = cur.lastrowid
        
        con.commit()
        
        data = {
            "aid_a": aid_a,
            "aid_b": aid_b,
            "uid_shared": uid_shared,
            "uid_b_only": uid_b_only,
            "rec_id_a": rec_id_a,
            "rec_id_b": rec_id_b,
            "feed_id_a": feed_id_a,
            "feed_id_b": feed_id_b,
            "feed_type_id_b": feed_type_id_b,
            "update_req_id_b": update_req_id_b,
            "dispute_id_b": dispute_id_b,
            "cert_code_b": cert_code_b,
            "farmer_req_id_b": farmer_req_id_b
        }
        return data
    finally:
        cur.close()
        con.close()

def login_as_admin(client, author_id):
    with client.session_transaction() as sess:
        sess.clear()
        sess["author_id"] = author_id
        sess["author_name"] = f"Admin {author_id}"
        sess["role"] = "admin"

def login_as_farmer(client, user_id, author_id):
    with client.session_transaction() as sess:
        sess.clear()
        sess["user_id"] = user_id
        sess["author_id"] = author_id
        sess["user_name"] = f"Farmer {user_id}"
        sess["role"] = "farmer"


# ==============================================================================
# 1. NEGATIVE TESTS: Tenant A Admin attempting to access Tenant B Resources
# ==============================================================================

def test_negative_admin_cannot_fetch_other_tenant_users(client, test_data):
    """Admin A tries to call /get_users_by_author/tenant_B"""
    login_as_admin(client, test_data["aid_a"])
    res = client.get(f"/get_users_by_author/{test_data['aid_b']}")
    assert res.status_code == 403, f"Expected 403 Forbidden, got {res.status_code}: {res.get_json()}"

def test_negative_admin_cannot_search_other_tenant_members(client, test_data):
    """Admin A tries to search members of Tenant B"""
    login_as_admin(client, test_data["aid_a"])
    res = client.get(f"/search_members/{test_data['aid_b']}?q=Farmer")
    assert res.status_code == 403, f"Expected 403 Forbidden, got {res.status_code}: {res.get_json()}"

def test_negative_admin_cannot_view_other_tenant_daily_register(client, test_data):
    """Admin A tries to view Tenant B daily register via query param"""
    login_as_admin(client, test_data["aid_a"])
    today = str(date.today())
    res = client.get(f"/daily_register?author_id={test_data['aid_b']}&date={today}")
    assert res.status_code == 403, f"Expected 403 Forbidden, got {res.status_code}: {res.get_json()}"

def test_negative_admin_cannot_view_other_tenant_member_ledger(client, test_data):
    """Admin A tries to view Member Ledger of Farmer in Tenant B"""
    login_as_admin(client, test_data["aid_a"])
    res = client.get(f"/member_ledger/{test_data['uid_shared']}?author_id={test_data['aid_b']}")
    assert res.status_code == 403, f"Expected 403 Forbidden, got {res.status_code}: {res.get_json()}"

def test_negative_admin_cannot_view_other_tenant_financial_details(client, test_data):
    """Admin A tries to dump members payment details of Tenant B"""
    login_as_admin(client, test_data["aid_a"])
    res = client.get(f"/api/admin/members_payment_details?author_id={test_data['aid_b']}")
    assert res.status_code == 403, f"Expected 403 Forbidden, got {res.status_code}: {res.get_json()}"

def test_negative_admin_cannot_download_other_tenant_receipt(client, test_data):
    """Admin A attempts IDOR to download Tenant B's milk collection receipt"""
    login_as_admin(client, test_data["aid_a"])
    res = client.get(f"/download_receipt/{test_data['rec_id_b']}")
    assert res.status_code in (403, 404), f"Expected 403 or 404, got {res.status_code}"

def test_negative_admin_cannot_generate_gst_invoice_other_tenant(client, test_data):
    """Admin A attempts IDOR to generate GST invoice for Tenant B's feed sale"""
    login_as_admin(client, test_data["aid_a"])
    res = client.get(f"/generate_gst_invoice/{test_data['feed_id_b']}")
    assert res.status_code in (403, 404), f"Expected 403 or 404, got {res.status_code}"

def test_negative_admin_cannot_delete_other_tenant_milk_record(client, test_data):
    """Admin A attempts to delete Tenant B's milk record"""
    login_as_admin(client, test_data["aid_a"])
    res = client.post("/delete_milk_record", json={
        "record_id": test_data["rec_id_b"],
        "author_id": test_data["aid_b"]
    })
    assert res.status_code in (403, 404), f"Expected 403 or 404, got {res.status_code}"
    
    # Verify record was NOT deleted in database
    con = get_db()
    cur = con.cursor(dictionary=True)
    cur.execute("SELECT id FROM milk_records WHERE id=%s", (test_data["rec_id_b"],))
    assert cur.fetchone() is not None, "VULNERABILITY: Record was deleted across tenants!"
    cur.close()
    con.close()

def test_negative_admin_cannot_delete_other_tenant_feed_type(client, test_data):
    """Admin A attempts to delete Tenant B's feed type"""
    login_as_admin(client, test_data["aid_a"])
    res = client.post(f"/delete_feed_type/{test_data['feed_type_id_b']}", json={
        "author_id": test_data["aid_b"]
    })
    assert res.status_code in (403, 404), f"Expected 403 or 404, got {res.status_code}"

def test_negative_admin_cannot_overwrite_other_tenant_rate_chart(client, test_data):
    """Admin A attempts to wipe & overwrite Tenant B's rate chart"""
    login_as_admin(client, test_data["aid_a"])
    res = client.post("/save_manual_rate_chart", json={
        "author_id": test_data["aid_b"],
        "milk_type": "Cow",
        "chart": [{"ts1": 9.0, "ts2": 10.0, "kgfat": 1.0, "rate_inc": 0.0}]
    })
    assert res.status_code == 403, f"Expected 403 Forbidden, got {res.status_code}"

def test_negative_admin_cannot_approve_other_tenant_update_request(client, test_data):
    """Admin A attempts IDOR to approve Tenant B's update request"""
    login_as_admin(client, test_data["aid_a"])
    res = client.post("/approve_request", json={
        "request_id": test_data["update_req_id_b"]
    })
    assert res.status_code in (403, 404), f"Expected 403 or 404, got {res.status_code}"

def test_negative_admin_cannot_resolve_other_tenant_dispute(client, test_data):
    """Admin A attempts IDOR to resolve Tenant B's dispute"""
    login_as_admin(client, test_data["aid_a"])
    res = client.post("/resolve_dispute", json={
        "dispute_id": test_data["dispute_id_b"],
        "resolution_note": "Illegitimate resolution by Admin A"
    })
    assert res.status_code in (403, 404), f"Expected 403 or 404, got {res.status_code}"

def test_negative_admin_cannot_export_other_tenant_register(client, test_data):
    """Admin A attempts to export Tenant B's daily register"""
    login_as_admin(client, test_data["aid_a"])
    today = str(date.today())
    res = client.get(f"/export_register?author_id={test_data['aid_b']}&date={today}")
    assert res.status_code == 403, f"Expected 403 Forbidden, got {res.status_code}"


# ==============================================================================
# 2. NEGATIVE TESTS: Farmer A attempting to access Tenant B / Farmer B Resources
# ==============================================================================

def test_negative_farmer_cannot_view_other_tenant_passbook(client, test_data):
    """Farmer A attempts to view passbook specifying Tenant B or Farmer B"""
    login_as_farmer(client, test_data["uid_shared"], test_data["aid_a"])
    res = client.get(f"/api/farmer/passbook?author_id={test_data['aid_b']}")
    assert res.status_code == 403, f"Expected 403 Forbidden, got {res.status_code}"

def test_negative_farmer_cannot_view_other_farmer_records(client, test_data):
    """Farmer A attempts to fetch records of another farmer"""
    login_as_farmer(client, test_data["uid_shared"], test_data["aid_a"])
    res = client.get(f"/get_milk_records/{test_data['uid_b_only']}")
    assert res.status_code == 403, f"Expected 403 Forbidden, got {res.status_code}"

def test_negative_farmer_cannot_download_other_certificate_pdf(client, test_data):
    """Farmer A attempts to download Farmer B's supply certificate PDF"""
    login_as_farmer(client, test_data["uid_shared"], test_data["aid_a"])
    res = client.get(f"/api/farmer/certificates/{test_data['cert_code_b']}/pdf")
    assert res.status_code in (403, 404), f"Expected 403 or 404, got {res.status_code}"

def test_negative_farmer_cannot_cancel_other_farmer_request(client, test_data):
    """Farmer A attempts to cancel Tenant B's farmer request"""
    login_as_farmer(client, test_data["uid_shared"], test_data["aid_a"])
    res = client.post(f"/api/farmer/requests/{test_data['farmer_req_id_b']}/cancel")
    assert res.status_code in (403, 404), f"Expected 403 or 404, got {res.status_code}"


# ==============================================================================
# 3. POSITIVE TESTS: Legitimate same-tenant operations work as expected
# ==============================================================================

def test_positive_admin_can_access_own_members(client, test_data):
    """Admin A legitimately reads members of Tenant A"""
    login_as_admin(client, test_data["aid_a"])
    res = client.get(f"/get_users_by_author/{test_data['aid_a']}")
    assert res.status_code == 200
    users = res.get_json()
    assert isinstance(users, list)
    user_ids = [u["user_id"] for u in users]
    assert test_data["uid_shared"] in user_ids
    assert test_data["uid_b_only"] not in user_ids # Must NOT see Tenant B's unique user!

def test_positive_admin_can_download_own_receipt(client, test_data):
    """Admin A legitimately downloads Tenant A's milk receipt"""
    login_as_admin(client, test_data["aid_a"])
    res = client.get(f"/download_receipt/{test_data['rec_id_a']}")
    assert res.status_code == 200
    assert res.mimetype == "application/pdf"

def test_positive_farmer_can_view_own_records(client, test_data):
    """Farmer A legitimately views their own milk records"""
    login_as_farmer(client, test_data["uid_shared"], test_data["aid_a"])
    res = client.get(f"/get_milk_records/{test_data['uid_shared']}")
    assert res.status_code == 200
    body = res.get_json()
    assert body.get("success") is True
    records = body.get("data", [])
    # Verify records belong to Tenant A (10.0L), not Tenant B (25.0L)
    quantities = [float(r["quantity"]) for r in records]
    assert 10.0 in quantities
    assert 25.0 not in quantities
