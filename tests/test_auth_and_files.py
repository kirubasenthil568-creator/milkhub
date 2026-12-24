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
def test_setup():
    tag = uuid.uuid4().hex[:6]
    aid_1 = f"auth1_{tag}"
    aid_2 = f"auth2_{tag}"
    shared_phone = f"987{tag[:6].zfill(7)}"
    
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        # Create Center 1
        cur.execute("""
            INSERT INTO authors (author_id, author_name, milk_center_name, email, phone, password)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (aid_1, f"Center {tag}", f"Dairy 1 {tag}", f"c1_{tag}@test.com", f"911{tag.zfill(7)}", generate_password_hash("admin1_pass")))

        # Create Center 2 with identical author_name to test duplicate name resolution
        cur.execute("""
            INSERT INTO authors (author_id, author_name, milk_center_name, email, phone, password)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (aid_2, f"Center {tag}", f"Dairy 2 {tag}", f"c2_{tag}@test.com", f"922{tag.zfill(7)}", generate_password_hash("admin2_pass")))

        # Create Farmer 1 under Center 1 with shared phone and pass1
        cur.execute("""
            INSERT INTO users (author_id, user_id, user_name, phone, password, aadhar_last4, bank_account_no, ifsc_code)
            VALUES (%s, %s, %s, %s, %s, '1111', '1234567890', 'SBIN0001111')
        """, (aid_1, f"F1_{tag}", f"Farmer One {tag}", shared_phone, generate_password_hash("pass_farmer_1")))
        cur.execute("SELECT LAST_INSERT_ID() AS id")
        f1_pk = cur.fetchone()["id"]

        # Create Farmer 2 under Center 2 with SAME shared phone and pass2
        cur.execute("""
            INSERT INTO users (author_id, user_id, user_name, phone, password, aadhar_last4, bank_account_no, ifsc_code)
            VALUES (%s, %s, %s, %s, %s, '2222', '0987654321', 'SBIN0002222')
        """, (aid_2, f"F2_{tag}", f"Farmer Two {tag}", shared_phone, generate_password_hash("pass_farmer_2")))
        cur.execute("SELECT LAST_INSERT_ID() AS id")
        f2_pk = cur.fetchone()["id"]

        # Create Feed record for invoice test under Center 1
        cur.execute("""
            INSERT INTO feed_details (author_id, user_id, date, feed_type, quantity, amount)
            VALUES (%s, %s, %s, 'Super Pellets', 10.0, 500.0)
        """, (aid_1, f"F1_{tag}", str(date.today())))
        cur.execute("SELECT LAST_INSERT_ID() AS id")
        feed_record_id = cur.fetchone()["id"]

        # Create Milk record for accounting export test
        cur.execute("""
            INSERT INTO milk_records (author_id, user_id, user_name, date, shift, milk_type, quantity, fat, snf, per_litre, total_amount)
            VALUES (%s, %s, %s, %s, 'Morning', 'Cow', 20.0, 4.0, 8.5, 40.0, 800.0)
        """, (aid_1, f"F1_{tag}", f"Farmer One {tag}", str(date.today())))

        # Create Farmer Request under Center 1 for self-approval test
        cur.execute("""
            INSERT INTO farmer_requests (author_id, user_id, request_type, amount, status)
            VALUES (%s, %s, 'CASH_ADVANCE', 1000.0, 'PENDING')
        """, (aid_1, f"F1_{tag}"))
        cur.execute("SELECT LAST_INSERT_ID() AS id")
        farmer_req_id = cur.fetchone()["id"]

        con.commit()

        yield {
            "aid_1": aid_1,
            "aid_2": aid_2,
            "shared_phone": shared_phone,
            "f1_uid": f"F1_{tag}",
            "f2_uid": f"F2_{tag}",
            "f1_pk": f1_pk,
            "f2_pk": f2_pk,
            "tag": tag,
            "feed_record_id": feed_record_id,
            "farmer_req_id": farmer_req_id
        }
    finally:
        try:
            cur.execute("DELETE FROM farmer_requests WHERE author_id IN (%s, %s)", (aid_1, aid_2))
            cur.execute("DELETE FROM feed_details WHERE author_id IN (%s, %s)", (aid_1, aid_2))
            cur.execute("DELETE FROM milk_records WHERE author_id IN (%s, %s)", (aid_1, aid_2))
            cur.execute("DELETE FROM users WHERE author_id IN (%s, %s)", (aid_1, aid_2))
            cur.execute("DELETE FROM authors WHERE author_id IN (%s, %s)", (aid_1, aid_2))
            con.commit()
        except Exception:
            pass
        cur.close()
        con.close()


def test_login_with_duplicate_phone_resolves_correct_account(client, test_setup):
    """
    Candidate 1 and Candidate 2 share the same phone number but have different passwords.
    Submitting Candidate 2's password must resolve to Candidate 2, NOT fail or log in as Candidate 1.
    """
    # 1. Login with Farmer 2's password
    res2 = client.post("/user_login", json={
        "user_id": test_setup["shared_phone"],
        "password": "pass_farmer_2"
    })
    assert res2.status_code == 200, f"Expected 200 for Farmer 2, got {res2.status_code}: {res2.get_json()}"
    data2 = res2.get_json()
    assert data2["success"] is True
    assert data2["user_id"] == test_setup["f2_uid"]
    assert data2["author_id"] == test_setup["aid_2"]

    # 2. Login with Farmer 1's password
    res1 = client.post("/user_login", json={
        "user_id": test_setup["shared_phone"],
        "password": "pass_farmer_1"
    })
    assert res1.status_code == 200, f"Expected 200 for Farmer 1, got {res1.status_code}: {res1.get_json()}"
    data1 = res1.get_json()
    assert data1["success"] is True
    assert data1["user_id"] == test_setup["f1_uid"]
    assert data1["author_id"] == test_setup["aid_1"]


def test_unified_login_resolves_duplicate_phone(client, test_setup):
    """
    Unified /login endpoint must also resolve the correct candidate when phone is shared.
    """
    res = client.post("/login", json={
        "credential": test_setup["shared_phone"],
        "password": "pass_farmer_2"
    })
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True
    assert data["role"] == "user"
    assert data["user_id"] == test_setup["f2_uid"]


def test_author_login_with_duplicate_name_resolves_correct_author(client, test_setup):
    """
    Two centers have identical author_name ("Center {tag}").
    Providing Center 2's password logs in as Center 2, not Center 1.
    """
    center_name = f"Center {test_setup['tag']}"
    res = client.post("/author_login", json={
        "author_input": center_name,
        "password": "admin2_pass"
    })
    assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.get_json()}"
    data = res.get_json()
    assert data["success"] is True
    assert data["author"]["author_id"] == test_setup["aid_2"]


def test_download_templates_require_auth(client):
    """
    Unauthenticated downloads of milk and feed templates must be rejected with 401.
    """
    # Clear session
    with client.session_transaction() as sess:
        sess.clear()

    res_milk = client.get("/download_milk_template")
    assert res_milk.status_code == 401, f"Expected 401 for unauthenticated milk template, got {res_milk.status_code}"

    res_feed = client.get("/download_feed_template")
    assert res_feed.status_code == 401, f"Expected 401 for unauthenticated feed template, got {res_feed.status_code}"

    # Authenticate as admin
    with client.session_transaction() as sess:
        sess["role"] = "admin"
        sess["author_id"] = "any_center"

    res_auth = client.get("/download_milk_template")
    assert res_auth.status_code == 200


def test_gst_invoice_in_memory_streaming_no_file_on_disk(client, test_setup):
    """
    PDF generation must stream in-memory via io.BytesIO and NOT create static/invoice_{id}.pdf.
    """
    rec_id = test_setup["feed_record_id"]
    disk_path = os.path.join("backend", "static", f"invoice_{rec_id}.pdf")
    disk_path_alt = os.path.join("static", f"invoice_{rec_id}.pdf")

    # Ensure no lingering file prior to test
    if os.path.exists(disk_path):
        os.remove(disk_path)
    if os.path.exists(disk_path_alt):
        os.remove(disk_path_alt)

    with client.session_transaction() as sess:
        sess["role"] = "admin"
        sess["author_id"] = test_setup["aid_1"]

    res = client.get(f"/generate_gst_invoice/{rec_id}")
    assert res.status_code == 200
    assert res.mimetype == "application/pdf"
    assert len(res.data) > 0

    # Verify no file exists in static/
    assert not os.path.exists(disk_path), "VULNERABILITY: PDF invoice was written to static/ disk!"
    assert not os.path.exists(disk_path_alt), "VULNERABILITY: PDF invoice was written to static/ disk!"


def test_accounting_export_in_memory_streaming_no_file_on_disk(client, test_setup):
    """
    Tally XML and Zoho CSV exports must stream in-memory and NOT create static/*.csv or static/*.xml files.
    """
    zoho_path = os.path.join("backend", "static", "zoho_export.csv")
    tally_path = os.path.join("backend", "static", "tally_export.xml")

    # Clean beforehand if any
    for p in [zoho_path, tally_path, "static/zoho_export.csv", "static/tally_export.xml"]:
        if os.path.exists(p):
            os.remove(p)

    with client.session_transaction() as sess:
        sess["role"] = "admin"
        sess["author_id"] = test_setup["aid_1"]

    today = str(date.today())

    # 1. Test Zoho export
    res_zoho = client.get(f"/export_accounting?format=zoho&from_date={today}&to_date={today}")
    assert res_zoho.status_code == 200
    assert "text/csv" in res_zoho.mimetype or "csv" in res_zoho.content_type
    assert not os.path.exists(zoho_path), "VULNERABILITY: zoho_export.csv was written to static/ disk!"
    assert not os.path.exists("static/zoho_export.csv"), "VULNERABILITY: zoho_export.csv was written to static/ disk!"

    # 2. Test Tally export
    res_tally = client.get(f"/export_accounting?format=tally&from_date={today}&to_date={today}")
    assert res_tally.status_code == 200
    assert "xml" in res_tally.mimetype
    assert not os.path.exists(tally_path), "VULNERABILITY: tally_export.xml was written to static/ disk!"
    assert not os.path.exists("static/tally_export.xml"), "VULNERABILITY: tally_export.xml was written to static/ disk!"


def test_static_file_server_blocks_sensitive_files(client):
    """
    Static route /<path:filename> must block dotfiles, path traversal, and dangerous extensions.
    """
    # 1. Dotfile / .env
    res_env = client.get("/.env")
    assert res_env.status_code == 403

    # 2. Python source code
    res_py = client.get("/backend/app.py")
    assert res_py.status_code == 403

    # 3. Database dumps
    res_sql = client.get("/schema.sql")
    assert res_sql.status_code == 403

    # 4. Path traversal
    res_trav = client.get("/..%2f.env")
    assert res_trav.status_code in (400, 403, 404)


def test_security_headers_present(client):
    """
    Every response must contain Content-Security-Policy and protective headers.
    """
    res = client.get("/")
    assert "Content-Security-Policy" in res.headers
    assert "frame-ancestors 'none'" in res.headers["Content-Security-Policy"]
    assert res.headers.get("X-Frame-Options") == "DENY"
    assert res.headers.get("X-Content-Type-Options") == "nosniff"


def test_admin_cannot_self_approve_request(client, test_setup):
    """
    Separation of duties: An admin who is also the requester (user_id matches) cannot approve their own request.
    """
    req_id = test_setup["farmer_req_id"]
    requester_uid = test_setup["f1_uid"]

    with client.session_transaction() as sess:
        sess["role"] = "admin"
        sess["author_id"] = test_setup["aid_1"]
        # Simulate admin acting as or linked to farmer F1
        sess["user_id"] = requester_uid

    # Attempt to self-approve
    res = client.post(f"/api/admin/requests/{req_id}/approve", json={})
    assert res.status_code == 403, f"Expected 403 Self-Approval rejection, got {res.status_code}: {res.get_json()}"
    data = res.get_json()
    assert "Separation of duties violation" in data.get("error", "")
