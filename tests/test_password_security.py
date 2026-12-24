import pytest
from backend.app import app, validate_password_security, get_db
from werkzeug.security import check_password_hash, generate_password_hash

@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c

def test_validate_password_security_rules():
    # Empty / None
    assert validate_password_security("")[0] is False
    assert validate_password_security(None)[0] is False

    # Too short (< 8 chars)
    ok, msg = validate_password_security("Pass1")
    assert ok is False
    assert "8 characters" in msg

    # Too long (> 128 chars)
    ok, msg = validate_password_security("A" * 129 + "1")
    assert ok is False
    assert "128 characters" in msg

    # Missing numbers
    ok, msg = validate_password_security("OnlyLettersHere")
    assert ok is False
    assert "at least one number" in msg

    # Missing letters
    ok, msg = validate_password_security("123456789012")
    assert ok is False
    assert "at least one letter" in msg

    # Common weak passwords
    for weak in ["password", "password123", "12345678", "123456789", "qwertyui", "adminadmin", "milkhub123"]:
        ok, msg = validate_password_security(weak)
        assert ok is False
        assert "too common" in msg or "characters" in msg or "number" in msg or "letter" in msg

    # General valid passwords (for farmers)
    ok, msg = validate_password_security("Milkhub2026")
    assert ok is True
    assert msg == ""


def test_admin_strongest_password_policy_rules():
    # Admin policy requires: Uppercase, Lowercase, Number, and Special character
    # 1. Missing uppercase
    ok, msg = validate_password_security("strong@pass123", is_admin=True)
    assert ok is False
    assert "uppercase letter" in msg

    # 2. Missing lowercase
    ok, msg = validate_password_security("STRONG@PASS123", is_admin=True)
    assert ok is False
    assert "lowercase letter" in msg

    # 3. Missing number
    ok, msg = validate_password_security("Strong@Password", is_admin=True)
    assert ok is False
    assert "number" in msg

    # 4. Missing special character
    ok, msg = validate_password_security("StrongPass1234", is_admin=True)
    assert ok is False
    assert "special character" in msg

    # 5. All 4 satisfied -> Strongest!
    ok, msg = validate_password_security("StrongPass@1234", is_admin=True)
    assert ok is True
    assert msg == ""


def test_api_check_password_strength(client):
    res_weak = client.post("/api/check_password_strength", json={"password": "short"})
    assert res_weak.status_code == 200
    data_weak = res_weak.get_json()
    assert data_weak["valid"] is False

    # Strong for farmer
    res_farmer = client.post("/api/check_password_strength", json={"password": "FarmerPass2026"})
    assert res_farmer.status_code == 200
    assert res_farmer.get_json()["valid"] is True

    # But not strong enough for admin without special character
    res_admin_no_spec = client.post("/api/check_password_strength", json={"password": "FarmerPass2026", "is_admin": True})
    assert res_admin_no_spec.status_code == 200
    assert res_admin_no_spec.get_json()["valid"] is False
    assert "special character" in res_admin_no_spec.get_json()["message"]

    # Strongest for admin with all 4 classes
    res_strong = client.post("/api/check_password_strength", json={"password": "StrongSecret@2026", "is_admin": True})
    assert res_strong.status_code == 200
    assert res_strong.get_json()["valid"] is True


def test_author_signup_enforces_strongest_password(client):
    import uuid
    uid_tag = uuid.uuid4().hex[:6]
    test_email = f"mgr_{uid_tag}@example.com"
    test_phone = f"987{uid_tag.zfill(7)[:7]}"

    # Weak password
    res = client.post("/author_signup", json={
        "author_name": "New Manager",
        "milk_center_name": "Test Hub",
        "email": test_email,
        "phone": test_phone,
        "password": "weak"
    })
    assert res.status_code == 400
    assert "8 characters" in res.get_json()["message"]

    # Missing special character
    res_no_spec = client.post("/author_signup", json={
        "author_name": "New Manager",
        "milk_center_name": "Test Hub",
        "email": test_email,
        "phone": test_phone,
        "password": "SecurePassword123"
    })
    assert res_no_spec.status_code == 400
    assert "special character" in res_no_spec.get_json()["message"]

    # Strongest password succeeds
    res_ok = client.post("/author_signup", json={
        "author_name": "New Manager",
        "milk_center_name": "Test Hub",
        "email": test_email,
        "phone": test_phone,
        "password": "StrongestPassword@123"
    })
    assert res_ok.status_code == 200
    assert res_ok.get_json()["success"] is True


def test_change_password_enforces_admin_strongest_policy(client):
    # Setup author in DB
    con = get_db()
    cur = con.cursor(dictionary=True)
    author_id = "AUTH_SEC_2"
    cur.execute("DELETE FROM authors WHERE author_id=%s", (author_id,))
    cur.execute("""
        INSERT INTO authors (author_id, author_name, milk_center_name, email, phone, password)
        VALUES (%s, 'Sec Author', 'Sec Dairy', 'sec2@test.com', '9988776656', %s)
    """, (author_id, generate_password_hash("CurrentPass@123")))
    con.commit()
    cur.close()
    con.close()

    with client.session_transaction() as sess:
        sess.clear()
        sess["author_id"] = author_id
        sess["role"] = "admin"

    # Attempt to change with wrong current password
    res1 = client.post("/api/change_password", json={
        "current_password": "WrongPassword@999",
        "new_password": "BrandNewPass@2026"
    })
    assert res1.status_code == 401

    # Attempt to change with same password as current
    res2 = client.post("/api/change_password", json={
        "current_password": "CurrentPass@123",
        "new_password": "CurrentPass@123"
    })
    assert res2.status_code == 400
    assert "different" in res2.get_json()["message"]

    # Attempt to change without special characters
    res3 = client.post("/api/change_password", json={
        "current_password": "CurrentPass@123",
        "new_password": "BrandNewPassword2026"
    })
    assert res3.status_code == 400
    assert "special character" in res3.get_json()["message"]

    # Valid strongest password change
    res4 = client.post("/api/change_password", json={
        "current_password": "CurrentPass@123",
        "new_password": "BrandNewPass@2026!"
    })
    assert res4.status_code == 200
    assert res4.get_json()["success"] is True

    # Verify new password in DB works with check_password_hash
    con = get_db()
    cur = con.cursor(dictionary=True)
    cur.execute("SELECT password FROM authors WHERE author_id=%s", (author_id,))
    row = cur.fetchone()
    assert check_password_hash(row["password"], "BrandNewPass@2026!")
    cur.close()
    con.close()
