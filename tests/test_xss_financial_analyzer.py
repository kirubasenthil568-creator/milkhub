import os
import sys
import uuid
import pytest
from datetime import date
from werkzeug.security import generate_password_hash

# Ensure project root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from backend.app import app, get_db

@pytest.fixture(scope="module")
def client():
    app.config["TESTING"] = True
    app.config["SECRET_KEY"] = "test-secret-key-12345"
    with app.test_client() as c:
        yield c

@pytest.fixture(scope="module")
def setup_data():
    tag = uuid.uuid4().hex[:6]
    aid = f"t_xss_{tag}"
    uid = f"F_xss_{tag}"
    phone = f"955{tag.zfill(7)}"

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        # Create author
        cur.execute("""
            INSERT INTO authors (author_id, author_name, milk_center_name, email, phone, password)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (aid, f"XSS Test Center {tag}", f"XSS Dairy {tag}", f"xss_{tag}@test.com", phone, generate_password_hash("admin_pw_123")))

        # Create user with potential XSS in user_name
        xss_payload_name = f"<script>alert(1)</script> Farmer {tag}"
        cur.execute("""
            INSERT INTO users (author_id, user_id, user_name, phone, password)
            VALUES (%s, %s, %s, %s, %s)
        """, (aid, uid, xss_payload_name, phone, generate_password_hash("user_pw_123")))

        con.commit()
        yield {"aid": aid, "uid": uid, "xss_name": xss_payload_name}
    finally:
        try:
            cur.execute("DELETE FROM feed_details WHERE author_id=%s", (aid,))
            cur.execute("DELETE FROM milk_records WHERE author_id=%s", (aid,))
            cur.execute("DELETE FROM users WHERE author_id=%s", (aid,))
            cur.execute("DELETE FROM authors WHERE author_id=%s", (aid,))
            con.commit()
        except Exception:
            pass
        cur.close()
        con.close()


# ============================================================
# FINANCIAL INTEGRITY TESTS
# ============================================================

def test_add_feed_rejects_zero_or_negative_values(client, setup_data):
    """Feed additions must strictly reject zero or negative quantity or amount."""
    with client.session_transaction() as sess:
        sess["role"] = "admin"
        sess["author_id"] = setup_data["aid"]

    # 1. Negative quantity
    res = client.post("/feed_manual_upload", json={
        "author_id": setup_data["aid"],
        "user_id": setup_data["uid"],
        "feed_type": "Mash",
        "date": str(date.today()),
        "quantity": -5.0,
        "amount": 250.0
    })
    assert res.status_code == 400
    assert "Quantity must be greater than zero" in res.get_json()["message"]

    # 2. Negative amount
    res = client.post("/feed_manual_upload", json={
        "author_id": setup_data["aid"],
        "user_id": setup_data["uid"],
        "feed_type": "Mash",
        "date": str(date.today()),
        "quantity": 5.0,
        "amount": -250.0
    })
    assert res.status_code == 400
    assert "Amount must be greater than zero" in res.get_json()["message"]

    # 3. Positive values succeed
    res = client.post("/feed_manual_upload", json={
        "author_id": setup_data["aid"],
        "user_id": setup_data["uid"],
        "feed_type": "Mash",
        "date": str(date.today()),
        "quantity": 2.0,
        "amount": 100.0
    })
    assert res.status_code == 200
    assert res.get_json()["success"] is True


def test_amcu_upload_rejects_negative_or_invalid_values(client, setup_data):
    """Milk entries must reject negative quantity, negative rate, or impossible fat/snf."""
    with client.session_transaction() as sess:
        sess["role"] = "admin"
        sess["author_id"] = setup_data["aid"]

    # 1. Negative quantity
    res = client.post("/amcu_upload", json={
        "author_id": setup_data["aid"],
        "user_id": setup_data["uid"],
        "date": str(date.today()),
        "shift": "Morning",
        "quantity": -10.0,
        "fat": 4.5,
        "snf": 8.5
    })
    assert res.status_code == 400
    assert "Quantity must be greater than zero" in res.get_json()["message"]

    # 2. Negative rate per litre
    res = client.post("/amcu_upload", json={
        "author_id": setup_data["aid"],
        "user_id": setup_data["uid"],
        "date": str(date.today()),
        "shift": "Morning",
        "quantity": 10.0,
        "per_litre": -35.0
    })
    assert res.status_code == 400
    assert "Rate per litre cannot be negative" in res.get_json()["message"]

    # 3. Impossible Fat > 100%
    res = client.post("/amcu_upload", json={
        "author_id": setup_data["aid"],
        "user_id": setup_data["uid"],
        "date": str(date.today()),
        "shift": "Morning",
        "quantity": 10.0,
        "fat": 105.0
    })
    assert res.status_code == 400
    assert "Fat percentage must be between 0 and 100" in res.get_json()["message"]


def test_amcu_upload_recalculates_authoritative_total_amount(client, setup_data):
    """Backend must recompute total_amount = per_litre * quantity, ignoring tampered client totals."""
    with client.session_transaction() as sess:
        sess["role"] = "admin"
        sess["author_id"] = setup_data["aid"]

    # Client attempts to send total_amount = 99999.00 for 10L @ Rs. 40/L
    res = client.post("/amcu_upload", json={
        "author_id": setup_data["aid"],
        "user_id": setup_data["uid"],
        "date": str(date.today()),
        "shift": "Morning",
        "quantity": 10.0,
        "per_litre": 40.0,
        "total_amount": 99999.0, # Tampered amount
        "milk_type": "Cow"
    })
    assert res.status_code == 200
    assert res.get_json()["success"] is True

    # Verify database has authoritative recalculated total (400.00, NOT 99999.00)
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT total_amount FROM milk_records
            WHERE author_id=%s AND user_id=%s
            ORDER BY id DESC LIMIT 1
        """, (setup_data["aid"], setup_data["uid"]))
        row = cur.fetchone()
        assert float(row["total_amount"]) == 400.00
    finally:
        cur.close()
        con.close()


# ============================================================
# ANALYZER DIAGNOSTICS & TEST-PARSE TESTS
# ============================================================

def test_analyzer_test_parse_schema_and_boundaries(client, setup_data):
    """Analyzer test-parse endpoint validates regex pattern and line bounds."""
    with client.session_transaction() as sess:
        sess["role"] = "admin"
        sess["author_id"] = setup_data["aid"]

    # 1. Invalid regex pattern
    res_inv = client.post("/api/admin/analyzer/test-parse", json={
        "pattern": "[invalid(regex",
        "lines": ["FAT: 4.5"]
    })
    assert res_inv.status_code == 400

    # 2. Oversized lines list (>50)
    res_large = client.post("/api/admin/analyzer/test-parse", json={
        "pattern": r"(?P<fat>\d+\.\d+)",
        "lines": ["FAT: 4.5"] * 55
    })
    assert res_large.status_code == 400
    assert "Maximum 50 lines allowed" in res_large.get_json()["error"]

    # 3. Line exceeding 256 characters
    res_long = client.post("/api/admin/analyzer/test-parse", json={
        "pattern": r"(?P<fat>\d+\.\d+)",
        "lines": ["A" * 300]
    })
    assert res_long.status_code == 400
    assert "exceeds maximum length of 256 characters" in res_long.get_json()["error"]

    # 4. Valid parse
    res_ok = client.post("/api/admin/analyzer/test-parse", json={
        "pattern": r"FAT[:\s]*(?P<fat>\d+\.\d+).*SNF[:\s]*(?P<snf>\d+\.\d+)",
        "lines": [
            "FAT: 4.25 SNF: 8.75",
            "UNMATCHED TELEMETRY GARBAGE"
        ]
    })
    assert res_ok.status_code == 200
    data = res_ok.get_json()
    assert data["success"] is True
    assert data["matched_count"] == 1
    assert data["unmatched_count"] == 1
    assert data["results"][0]["parsed"]["fat"] == 4.25
    assert data["results"][0]["parsed"]["snf"] == 8.75


def test_analyzer_unauthorized_access_rejected(client):
    """Unauthenticated or farmer sessions must be rejected from admin analyzer endpoints."""
    with client.session_transaction() as sess:
        sess.clear()

    res = client.get("/api/admin/analyzer/config")
    assert res.status_code == 401

    with client.session_transaction() as sess:
        sess["role"] = "farmer"
        sess["user_id"] = "F1"
        sess["author_id"] = "A1"

    res = client.get("/api/admin/analyzer/config")
    assert res.status_code == 403


# ============================================================
# API SECRETS & LEAKAGE CHECK
# ============================================================

def test_api_responses_do_not_leak_passwords_or_hashes(client, setup_data):
    """Ensure user query responses strip password hashes and encrypted secrets."""
    with client.session_transaction() as sess:
        sess["role"] = "admin"
        sess["author_id"] = setup_data["aid"]

    res = client.get(f"/get_users/{setup_data['aid']}")
    assert res.status_code == 200
    users = res.get_json()
    assert len(users) > 0
    for u in users:
        assert "password" not in u
        assert "aadhar_enc" not in u
