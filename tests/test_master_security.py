"""
Master Security Test Suite for Milk Hub.
Verifies all 12 backend security requirements, zero regressions, and full tenant isolation.
"""
import io
import pytest
import xml.etree.ElementTree as ET
from decimal import Decimal
from werkzeug.security import generate_password_hash
from backend.app import app, get_db, compute_member_financial_balance, is_phone_locked_out, record_failed_login, clear_failed_logins


@pytest.fixture(scope="module")
def client():
    app.config["TESTING"] = True
    app.config["WTF_CSRF_ENABLED"] = False
    with app.test_client() as c:
        yield c


@pytest.fixture(scope="module", autouse=True)
def setup_master_test_data():
    """Ensure test authors, users, and records exist across tenants A and B."""
    con = get_db()
    cur = con.cursor(dictionary=True)

    # 1. Authors
    cur.execute("REPLACE INTO authors (author_id, author_name, phone, password, milk_center_name, address) VALUES (%s, %s, %s, %s, %s, %s)",
                ("AUTH_MSTR_A", "Admin Master A", "9000000001", generate_password_hash("AdminPass1!"), "Center A", "Village A"))
    cur.execute("REPLACE INTO authors (author_id, author_name, phone, password, milk_center_name, address) VALUES (%s, %s, %s, %s, %s, %s)",
                ("AUTH_MSTR_B", "Admin Master B", "9000000002", generate_password_hash("AdminPass2!"), "Center B", "Village B"))

    # 2. Users (Farmers)
    cur.execute("DELETE FROM users WHERE author_id IN ('AUTH_MSTR_A', 'AUTH_MSTR_B')")
    cur.execute("""
        INSERT INTO users (user_id, user_name, phone, password, author_id)
        VALUES (%s, %s, %s, %s, %s)
    """, ("FARM_A1", "=Formula Farmer A1", "9111111111", generate_password_hash("FarmerPass1!"), "AUTH_MSTR_A"))
    cur.execute("""
        INSERT INTO users (user_id, user_name, phone, password, author_id)
        VALUES (%s, %s, %s, %s, %s)
    """, ("FARM_B1", "Farmer B1 <script>", "9222222222", generate_password_hash("FarmerPass2!"), "AUTH_MSTR_B"))

    # 3. Milk Records
    cur.execute("DELETE FROM milk_records WHERE author_id IN ('AUTH_MSTR_A', 'AUTH_MSTR_B')")
    cur.execute("""
        INSERT INTO milk_records (author_id, user_id, user_name, date, shift, milk_type, quantity, fat, snf, per_litre, total_amount)
        VALUES (%s, %s, %s, CURDATE(), 'AM', 'Cow', 10.0, 4.0, 8.5, 40.0, 400.0)
    """, ("AUTH_MSTR_A", "FARM_A1", "=Formula Farmer A1"))
    rec_a_id = cur.lastrowid

    cur.execute("""
        INSERT INTO milk_records (author_id, user_id, user_name, date, shift, milk_type, quantity, fat, snf, per_litre, total_amount)
        VALUES (%s, %s, %s, CURDATE(), 'AM', 'Cow', 15.0, 4.2, 8.6, 42.0, 630.0)
    """, ("AUTH_MSTR_B", "FARM_B1", "Farmer B1 <script>"))
    rec_b_id = cur.lastrowid

    # 4. Update Requests for separation of duties
    cur.execute("DELETE FROM update_requests WHERE author_id IN ('AUTH_MSTR_A', 'AUTH_MSTR_B')")
    cur.execute("""
        INSERT INTO update_requests (author_id, user_id, field_name, new_value, status)
        VALUES (%s, %s, 'user_name', 'Farmer A1 Renamed', 'pending')
    """, ("AUTH_MSTR_A", "FARM_A1"))
    req_a_id = cur.lastrowid

    cur.execute("""
        INSERT INTO update_requests (author_id, user_id, field_name, new_value, status)
        VALUES (%s, %s, 'user_name', 'Farmer B1 Renamed', 'pending')
    """, ("AUTH_MSTR_B", "FARM_B1"))
    req_b_id = cur.lastrowid

    con.commit()
    cur.close()
    con.close()

    yield {
        "rec_a_id": rec_a_id,
        "rec_b_id": rec_b_id,
        "req_a_id": req_a_id,
        "req_b_id": req_b_id
    }


# ==============================================================================
# 1. CENTRALIZED TENANT AUTHORIZATION TESTS
# ==============================================================================

def test_admin_cannot_access_other_tenant_milk_records(client, setup_master_test_data):
    """Negative test: Admin A cannot read Tenant B's milk records."""
    rec_b_id = setup_master_test_data["rec_b_id"]
    with client.session_transaction() as sess:
        sess.clear()
        sess["author_id"] = "AUTH_MSTR_A"
        sess["role"] = "admin"

    res = client.get(f"/download_receipt/{rec_b_id}")
    assert res.status_code == 404

    # Negative test: Admin A cannot edit Tenant B's milk record
    res = client.post("/edit_milk_record", json={
        "record_id": rec_b_id,
        "quantity": 20.0,
        "per_litre": 50.0,
        "total_amount": 1000.0
    })
    assert res.status_code == 404


def test_admin_identity_never_falls_back_to_untrusted_params(client):
    """Negative test: Supplying a foreign author_id in payload is rejected with 403."""
    with client.session_transaction() as sess:
        sess.clear()
        sess["author_id"] = "AUTH_MSTR_A"
        sess["role"] = "admin"

    res = client.post("/amcu_upload", json={
        "author_id": "AUTH_MSTR_B",
        "user_id": "FARM_A1",
        "quantity": 10.0,
        "date": "2026-01-01"
    })
    assert res.status_code == 403
    assert b"Forbidden" in res.data


def test_farmer_cannot_access_cross_tenant_or_other_farmer_records(client, setup_master_test_data):
    """Negative test: Farmer A1 cannot access Farmer B1's records or receipts."""
    rec_b_id = setup_master_test_data["rec_b_id"]
    with client.session_transaction() as sess:
        sess.clear()
        sess["author_id"] = "AUTH_MSTR_A"
        sess["user_id"] = "FARM_A1"
        sess["role"] = "farmer"

    # Farmer A1 attempts to read FARM_B1's records
    res = client.get("/get_milk_records/FARM_B1")
    assert res.status_code == 403

    # Farmer A1 attempts to download Farmer B1's receipt
    res = client.get(f"/download_receipt/{rec_b_id}")
    assert res.status_code == 404


# ==============================================================================
# 2. SEPARATION OF DUTIES & REQUEST LIFECYCLE TESTS
# ==============================================================================

def test_separation_of_duties_blocks_self_approval(client, setup_master_test_data):
    """Negative test: User cannot approve their own update request."""
    req_a_id = setup_master_test_data["req_a_id"]
    with client.session_transaction() as sess:
        sess.clear()
        sess["author_id"] = "AUTH_MSTR_A"
        sess["user_id"] = "FARM_A1"  # Matches request user_id
        sess["role"] = "admin"

    res = client.post("/approve_request", json={"request_id": req_a_id})
    assert res.status_code == 403
    assert b"Separation of duties violation" in res.data


def test_approve_request_strictly_tenant_scoped(client, setup_master_test_data):
    """Negative test: Admin A cannot approve Tenant B's request."""
    req_b_id = setup_master_test_data["req_b_id"]
    with client.session_transaction() as sess:
        sess.clear()
        sess["author_id"] = "AUTH_MSTR_A"
        sess["role"] = "admin"

    res = client.post("/approve_request", json={"request_id": req_b_id})
    assert res.status_code == 404


def test_reject_request_lifecycle_and_idempotency(client, setup_master_test_data):
    """Positive & Negative test: Rejection works, but cannot re-reject non-pending request."""
    req_a_id = setup_master_test_data["req_a_id"]
    with client.session_transaction() as sess:
        sess.clear()
        sess["author_id"] = "AUTH_MSTR_A"
        sess["role"] = "admin"

    # First rejection succeeds
    res = client.post("/reject_request", json={"request_id": req_a_id})
    assert res.status_code == 200
    assert res.json.get("success") is True

    # Second rejection fails (already rejected, no longer pending)
    res2 = client.post("/reject_request", json={"request_id": req_a_id})
    assert res2.status_code == 404


# ==============================================================================
# 3. AUTHENTICATION & IP+CREDENTIAL LOCKOUT TESTS
# ==============================================================================

def test_lockout_keyed_on_ip_and_credential_prevents_dos():
    """Security test: Lockout of Attacker IP does NOT block legitimate user on different IP."""
    cred = "9999988888"
    ip_attacker = "198.51.100.1"
    ip_legitimate = "203.0.113.50"

    clear_failed_logins(cred, ip=ip_attacker)
    clear_failed_logins(cred, ip=ip_legitimate)

    # Attacker fails 5 times
    for _ in range(5):
        record_failed_login(cred, ip=ip_attacker)

    # Attacker is locked out
    assert is_phone_locked_out(cred, ip=ip_attacker) is True

    # Legitimate user from another IP is NOT locked out
    assert is_phone_locked_out(cred, ip=ip_legitimate) is False

    clear_failed_logins(cred, ip=ip_attacker)


def test_ambiguous_credentials_across_tenants_returns_409(client):
    """Auth test: When multiple accounts share a phone, return 409 {require_center: true}."""
    con = get_db()
    cur = con.cursor()
    # Create duplicate phone across Center A and Center B
    cur.execute("REPLACE INTO users (user_id, user_name, phone, password, author_id) VALUES ('DUP_A', 'Dup User', '9777777777', %s, 'AUTH_MSTR_A')",
                (generate_password_hash("DupPass123!"),))
    cur.execute("REPLACE INTO users (user_id, user_name, phone, password, author_id) VALUES ('DUP_B', 'Dup User', '9777777777', %s, 'AUTH_MSTR_B')",
                (generate_password_hash("DupPass123!"),))
    con.commit()
    cur.close()
    con.close()

    res = client.post("/user_login", json={"user_id": "9777777777", "password": "DupPass123!"})
    assert res.status_code == 409
    assert res.json.get("require_center") is True


# ==============================================================================
# 4. FILES & ACCOUNTING EXPORT SANITIZATION TESTS
# ==============================================================================

def test_accounting_csv_export_neutralizes_formula_injection(client):
    """Security test: CSV export neutralizes formula prefixes (=, +, -, @)."""
    with client.session_transaction() as sess:
        sess.clear()
        sess["author_id"] = "AUTH_MSTR_A"
        sess["role"] = "admin"

    res = client.get("/export_accounting?format=zoho&from_date=2020-01-01&to_date=2030-01-01")
    assert res.status_code == 200
    content = res.data.decode("utf-8")
    # Farmer name has "=Formula", in CSV it must be prepended with a single quote
    assert "'=Formula Farmer A1" in content or "Farmer A1 '=Formula" in content or "'=" in content
    assert not any(line.startswith("=") for line in content.splitlines())


def test_accounting_tally_xml_export_escapes_xml(client):
    """Security test: Tally XML export escapes <script> and special characters."""
    with client.session_transaction() as sess:
        sess.clear()
        sess["author_id"] = "AUTH_MSTR_B"
        sess["role"] = "admin"

    res = client.get("/export_accounting?format=tally&from_date=2020-01-01&to_date=2030-01-01")
    assert res.status_code == 200
    xml_data = res.data.decode("utf-8")
    assert "<script>" not in xml_data
    assert "&lt;script&gt;" in xml_data


def test_static_file_serving_blocks_sensitive_extensions(client):
    """Security test: Static file server blocks .py, .sql, .env, and schema.txt."""
    assert client.get("/backend/app.py").status_code == 403
    assert client.get("/backend/schema.sql").status_code == 403
    assert client.get("/.env").status_code == 403
    assert client.get("/schema.txt").status_code == 403
    assert client.get("/../backend/app.py").status_code == 403


# ==============================================================================
# 5. MONEY & QUALITY INPUT VALIDATION TESTS
# ==============================================================================

def test_edit_milk_record_validates_money_and_quality(client, setup_master_test_data):
    """Security test: Negative values or out-of-range quality percentages are rejected."""
    rec_a_id = setup_master_test_data["rec_a_id"]
    with client.session_transaction() as sess:
        sess.clear()
        sess["author_id"] = "AUTH_MSTR_A"
        sess["role"] = "admin"

    # Quantity <= 0 rejected
    res = client.post("/edit_milk_record", json={"record_id": rec_a_id, "quantity": -5.0, "per_litre": 40.0})
    assert res.status_code == 400

    # Rate < 0 rejected
    res = client.post("/edit_milk_record", json={"record_id": rec_a_id, "quantity": 10.0, "per_litre": -10.0})
    assert res.status_code == 400

    # Fat > 100 rejected
    res = client.post("/edit_milk_record", json={"record_id": rec_a_id, "quantity": 10.0, "per_litre": 40.0, "fat": 150.0})
    assert res.status_code == 400

    # Server authoritatively recalculates total_amount ignoring client spoofed total
    res = client.post("/edit_milk_record", json={
        "record_id": rec_a_id,
        "quantity": 10.0,
        "per_litre": 40.0,
        "fat": 4.5,
        "snf": 8.5,
        "total_amount": 9999.0  # Spoofed client total
    })
    assert res.status_code == 200

    con = get_db()
    cur = con.cursor(dictionary=True)
    cur.execute("SELECT total_amount FROM milk_records WHERE id=%s", (rec_a_id,))
    row = cur.fetchone()
    cur.close()
    con.close()
    assert float(row["total_amount"]) == 400.0  # 10.0 * 40.0


# ==============================================================================
# 6. CSRF ORIGIN ENFORCEMENT TESTS
# ==============================================================================

def test_csrf_rejects_disallowed_foreign_origin(client):
    """Security test: Mutating request from malicious origin is rejected with 403."""
    res = client.post("/user_login", json={"user_id": "9000000001", "password": "any"}, headers={"Origin": "http://malicious-attacker.com"})
    assert res.status_code == 403
    assert b"Forbidden: Cross-site request rejected" in res.data


# ==============================================================================
# 7. FARMER-PERMITTED ENDPOINTS TESTS
# ==============================================================================

def test_farmer_permitted_endpoints(client):
    """Positive test: Farmer can access farmer-scoped rate chart, peer averages, settings, and weekly report."""
    with client.session_transaction() as sess:
        sess.clear()
        sess["author_id"] = "AUTH_MSTR_A"
        sess["user_id"] = "FARM_A1"
        sess["role"] = "farmer"

    # Rate chart
    res_rc = client.get("/api/farmer/rate_chart")
    assert res_rc.status_code == 200

    # Peer averages
    res_pa = client.get("/api/farmer/peer_averages")
    assert res_pa.status_code == 200

    # Center settings
    res_cs = client.get("/api/farmer/center_settings")
    assert res_cs.status_code == 200
    assert res_cs.json.get("data", {}).get("milk_center_name") == "Center A"

    # Weekly report
    res_wr = client.get("/api/farmer/weekly_report")
    assert res_wr.status_code == 200


# ==============================================================================
# 8. SHARED FINANCIAL BALANCE CONSISTENCY TEST
# ==============================================================================

def test_shared_financial_balance_helper():
    """Financial test: compute_member_financial_balance returns accurate credits, debits, and net balance."""
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        balance = compute_member_financial_balance(cur, "AUTH_MSTR_A", "FARM_A1")
        assert "milk_credits" in balance
        assert "feed_debits" in balance
        assert "payouts_settled" in balance
        assert "net_balance" in balance
        assert balance["milk_credits"] >= Decimal("400.00")
        assert balance["net_balance"] == balance["milk_credits"] - balance["feed_debits"] - balance["payouts_settled"]
    finally:
        cur.close()
        con.close()


# ==============================================================================
# 9. DB_PASSWORD ENFORCEMENT TEST (B-01)
# ==============================================================================

def test_db_password_required_in_production(monkeypatch):
    """B-01: When DB_PASSWORD is unset in non-debug mode, get_db_connection raises RuntimeError."""
    from backend.app import get_db_connection
    monkeypatch.delenv("DB_PASSWORD", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("MYSQL_URL", raising=False)
    monkeypatch.setenv("FLASK_DEBUG", "False")
    monkeypatch.setattr("backend.app.FLASK_DEBUG", False)
    monkeypatch.setattr(app, "debug", False)

    with pytest.raises(RuntimeError, match="DB_PASSWORD environment variable must be set"):
        get_db_connection()


# ==============================================================================
# 10. SIGNUP SPAM RATE LIMIT TEST (B-02)
# ==============================================================================

def test_author_signup_rate_limit(client):
    """B-02: 4th POST to /author_signup within an hour returns 429; GET is not rate limited."""
    from backend.app import limiter
    limiter.reset()

    # Form loading (GET) is not limited
    for _ in range(5):
        get_res = client.get("/author_signup")
        assert get_res.status_code == 200

    # First 3 POSTs are allowed through to handler (returning 400 validation error on empty payload)
    for _ in range(3):
        res = client.post("/author_signup", json={})
        assert res.status_code == 400

    # 4th POST must be blocked with HTTP 429 Too Many Requests
    fourth_res = client.post("/author_signup", json={})
    assert fourth_res.status_code == 429
    assert "Retry-After" in fourth_res.headers

    limiter.reset()


