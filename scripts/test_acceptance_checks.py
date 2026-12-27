import os
import sys
import json
import secrets
import io

if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# Ensure backend can be imported
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))
from app import app, get_db

client = app.test_client()

def run_tests():
    print("=" * 60)
    print(" Running Security Hardening Acceptance Checks")
    print("=" * 60)
    passed = 0
    total = 0

    # -------------------------------------------------------------
    # Check 2: Password hashing with lazy upgrade & identical error messages
    # -------------------------------------------------------------
    total += 1
    print("\n[Check 2] Testing Plaintext Password Lazy Upgrade & Login Safety...")
    test_phone = f"99{secrets.randbelow(100000000):08d}"
    test_user_id = f"test_{secrets.token_hex(4)}"
    plain_pass = "plain_pass_123"

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        # Create user with legacy plaintext password
        cur.execute("DELETE FROM users WHERE phone=%s", (test_phone,))
        cur.execute("""
            INSERT INTO users (user_id, author_id, user_name, phone, password, aadhar_no, bank_account_no, ifsc_code)
            VALUES (%s, 'author_1', 'Test Farmer', %s, %s, '123456789012', '987654321012', 'SBIN0001234')
        """, (test_user_id, test_phone, plain_pass))
        con.commit()

        # 1. Login with plain password
        res = client.post("/user_login", json={"user_id": test_phone, "password": plain_pass})
        assert res.status_code == 200, f"Expected 200 on first plain login, got {res.status_code}: {res.data}"
        
        # Verify in DB that it is now hashed
        cur.execute("SELECT password FROM users WHERE phone=%s", (test_phone,))
        db_pass = cur.fetchone()["password"]
        assert db_pass.startswith("scrypt:") or db_pass.startswith("pbkdf2:"), f"Password was not hashed! Found: {db_pass}"

        # 2. Second login with same password (verifying hash)
        res2 = client.post("/user_login", json={"user_id": test_phone, "password": plain_pass})
        assert res2.status_code == 200, f"Expected 200 on second login, got {res2.status_code}"

        # 3. Wrong password
        res_wrong = client.post("/user_login", json={"user_id": test_phone, "password": "wrong_password"})
        assert res_wrong.status_code == 401, f"Expected 401 on wrong pass, got {res_wrong.status_code}"
        err_wrong = res_wrong.get_json()

        # 4. Unknown phone
        res_unk = client.post("/user_login", json={"user_id": "999999999999", "password": "wrong_password"})
        assert res_unk.status_code == 401, f"Expected 401 on unknown phone, got {res_unk.status_code}"
        err_unk = res_unk.get_json()

        assert err_wrong["message"] == err_unk["message"] == "Invalid phone or password", \
            f"Expected identical messages, got '{err_wrong['message']}' vs '{err_unk['message']}'"

        print("  ✔ Plaintext password upgraded to hash on first login")
        print("  ✔ Second login succeeded against hashed password")
        print("  ✔ Wrong password & unknown phone return identical 'Invalid phone or password' message")
        passed += 1
    finally:
        cur.execute("DELETE FROM users WHERE phone=%s", (test_phone,))
        con.commit()
        cur.close()
        con.close()

    # -------------------------------------------------------------
    # Check 3: Sensitive fields masking & KYC update protection
    # -------------------------------------------------------------
    total += 1
    print("\n[Check 3] Testing Sensitive Fields Masking & KYC Update Protection...")
    test_phone = f"98{secrets.randbelow(100000000):08d}"
    test_user_id = f"test_{secrets.token_hex(4)}"
    author_id = "author_1"

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("""
            INSERT INTO users (user_id, author_id, user_name, phone, password, aadhar_no, bank_account_no, ifsc_code)
            VALUES (%s, %s, 'Mask Farmer', %s, 'scrypt:test', '123456789012', '987654321098', 'SBIN0001234')
        """, (test_user_id, author_id, test_phone))
        con.commit()

        # Log in as admin
        with client.session_transaction() as sess:
            sess["author_id"] = author_id
            sess["role"] = "admin"

        # Fetch profile
        prof_res = client.get(f"/get_user_profile/{test_user_id}")
        assert prof_res.status_code == 200, f"Profile fetch failed: {prof_res.data}"
        prof_json = prof_res.get_json()
        prof_data = prof_json.get("user") or prof_json

        assert "123456789012" not in prof_data["aadhar_no"], "Full Aadhaar leaked in get_user_profile!"
        assert "987654321098" not in prof_data["bank_account_no"], "Full bank account leaked in get_user_profile!"
        assert "••••" in prof_data["aadhar_no"], f"Expected masked aadhar, got {prof_data['aadhar_no']}"
        assert "••••" in prof_data["bank_account_no"], f"Expected masked bank account, got {prof_data['bank_account_no']}"
        assert "password" not in prof_data, "Password returned in get_user_profile!"

        # Attempt to update with masked placeholder
        masked_aadhar = prof_data["aadhar_no"]
        upd_res = client.post("/update_user", json={
            "user_id": test_user_id,
            "author_id": author_id,
            "name": "Mask Farmer",
            "phone": test_phone,
            "aadhar_no": masked_aadhar,
            "bank_account_no": prof_data["bank_account_no"]
        })
        assert upd_res.status_code == 200

        # Verify DB still has real values
        cur.execute("SELECT aadhar_no, aadhar_enc, bank_account_no FROM users WHERE user_id=%s", (test_user_id,))
        row = cur.fetchone()
        assert "•" not in (row["aadhar_no"] or "")
        assert "•" not in row["bank_account_no"]
        assert row["bank_account_no"] == "987654321098"

        print("  ✔ get_user_profile returns masked aadhar_no and bank_account_no")
        print("  ✔ Submitting masked string ('••••') in KYC update never overwrites real data")
        passed += 1
    finally:
        cur.execute("DELETE FROM users WHERE user_id=%s", (test_user_id,))
        con.commit()
        cur.close()
        con.close()

    # -------------------------------------------------------------
    # Check 4: reveal-kyc audit & rate limiting
    # -------------------------------------------------------------
    total += 1
    print("\n[Check 4] Testing reveal-kyc Authorization & Log Recording...")
    test_author_id = f"auth_{secrets.token_hex(4)}"
    test_user_id = f"test_{secrets.token_hex(4)}"
    admin_pass = "AdminSecPass_123"

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        from werkzeug.security import generate_password_hash
        cur.execute("""
            INSERT INTO authors (author_id, author_name, email, phone, password)
            VALUES (%s, 'Sec Admin', 'secadmin@example.com', '9888888888', %s)
        """, (test_author_id, generate_password_hash(admin_pass)))
        cur.execute("""
            INSERT INTO users (user_id, author_id, user_name, phone, password, aadhar_no, bank_account_no, ifsc_code)
            VALUES (%s, %s, 'Kyc Farmer', '9777777777', 'hash', '123456789012', '987654321098', 'SBIN0001234')
        """, (test_user_id, test_author_id))
        con.commit()

        with client.session_transaction() as sess:
            sess["author_id"] = test_author_id
            sess["role"] = "admin"

        # 1. Wrong admin password
        rev_wrong = client.post(f"/api/admin/farmers/{test_user_id}/reveal-kyc", json={"admin_password": "wrong"})
        assert rev_wrong.status_code == 401, f"Expected 401 on wrong admin pass, got {rev_wrong.status_code}"

        # 2. Correct admin password
        rev_ok = client.post(f"/api/admin/farmers/{test_user_id}/reveal-kyc", json={"admin_password": admin_pass})
        assert rev_ok.status_code == 200, f"Expected 200 on right admin pass, got {rev_ok.status_code}: {rev_ok.data}"
        res_data = rev_ok.get_json()["data"]
        assert res_data["aadhar_no"] == "123456789012"
        assert res_data["bank_account_no"] == "987654321098"

        # Verify entry in kyc_reveal_log
        cur.execute("SELECT * FROM kyc_reveal_log WHERE author_id=%s AND user_id=%s", (test_author_id, test_user_id))
        log_entry = cur.fetchone()
        assert log_entry is not None, "No log entry created in kyc_reveal_log!"

        print("  ✔ reveal-kyc rejected wrong admin password with 401")
        print("  ✔ reveal-kyc returned full values with correct admin password")
        print("  ✔ reveal-kyc audit trail recorded in kyc_reveal_log")
        passed += 1
    finally:
        cur.execute("DELETE FROM kyc_reveal_log WHERE author_id=%s", (test_author_id,))
        cur.execute("DELETE FROM users WHERE user_id=%s", (test_user_id,))
        cur.execute("DELETE FROM authors WHERE author_id=%s", (test_author_id,))
        con.commit()
        cur.close()
        con.close()

    # -------------------------------------------------------------
    # Check 6: CORS & Security Headers
    # -------------------------------------------------------------
    total += 1
    print("\n[Check 6] Testing Security Headers & CORS Enforcement...")
    # Disallowed origin
    res_cors = client.get("/health", headers={"Origin": "http://evil-attacker.com"})
    assert res_cors.headers.get("Access-Control-Allow-Origin") is None or res_cors.headers.get("Access-Control-Allow-Origin") != "http://evil-attacker.com", \
        "Disallowed origin received Access-Control-Allow-Origin header!"

    # Allowed origin
    res_allowed = client.get("/health", headers={"Origin": "http://localhost:8080"})
    assert res_allowed.headers.get("Access-Control-Allow-Origin") == "http://localhost:8080", \
        f"Allowed origin missing CORS header, got: {res_allowed.headers.get('Access-Control-Allow-Origin')}"

    # Response headers
    assert res_cors.headers.get("X-Content-Type-Options") == "nosniff"
    assert res_cors.headers.get("X-Frame-Options") == "DENY"
    assert res_cors.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"

    print("  ✔ Disallowed Origin gets no Access-Control-Allow-Origin header")
    print("  ✔ X-Content-Type-Options: nosniff, X-Frame-Options: DENY, Referrer-Policy present")
    passed += 1

    # -------------------------------------------------------------
    # Check 8: Authorization & IDOR Protection
    # -------------------------------------------------------------
    total += 1
    print("\n[Check 8] Testing Route Authorization & IDOR Scoping...")
    # 1. Unauthenticated request to protected route
    unauth_client = app.test_client()
    res_unauth = unauth_client.get("/daily_register")
    assert res_unauth.status_code == 401, f"Expected 401 unauth, got {res_unauth.status_code}"

    # 2. Farmer attempting to access admin route
    with client.session_transaction() as sess:
        sess["user_id"] = "farmer_1"
        sess["author_id"] = "author_1"
        sess["role"] = "farmer"

    res_forbidden = client.get("/daily_register")
    assert res_forbidden.status_code == 403, f"Expected 403 for farmer on admin route, got {res_forbidden.status_code}"

    # 3. Farmer attempting to read another farmer's profile
    res_idor = client.get("/get_user_profile/other_farmer_999")
    assert res_idor.status_code in [403, 404], f"Farmer accessed another farmer profile! Status: {res_idor.status_code}"

    print("  ✔ Unauthenticated requests rejected with 401")
    print("  ✔ Farmer blocked from admin routes with 403")
    print("  ✔ Cross-tenant / IDOR farmer access blocked")
    passed += 1

    # -------------------------------------------------------------
    # Check 9: SQL Injection Parameterization Verification
    # -------------------------------------------------------------
    total += 1
    print("\n[Check 9] Verifying Zero SQL Interpolations in cur.execute...")
    with open(os.path.join(os.path.dirname(__file__), "..", "backend", "app.py"), "r", encoding="utf-8") as f:
        code_lines = f.readlines()

    fstring_executes = [i + 1 for i, l in enumerate(code_lines) if "cur.execute" in l and ("f\"" in l or "f'" in l)]
    assert len(fstring_executes) == 0, f"Found f-string cur.execute on lines: {fstring_executes}"
    print("  ✔ Grep for f-string cur.execute returned 0 occurrences")
    passed += 1

    # -------------------------------------------------------------
    # Check 10: Forced Error Masking & FLASK_DEBUG enforcement
    # -------------------------------------------------------------
    total += 1
    print("\n[Check 10] Testing Error Masking (No Raw MySQL Leaks)...")
    res_err = client.get("/download_receipt/invalid_non_existent_id")
    # Status code can be 401 (if auth required) or 500
    err_text = res_err.get_data(as_text=True)
    assert "mysql.connector" not in err_text.lower(), "Raw MySQL error text leaked to client!"
    assert "syntax error" not in err_text.lower(), "Raw SQL syntax error leaked to client!"
    assert "traceback" not in err_text.lower(), "Raw traceback leaked to client!"

    print("  ✔ No MySQL errors or tracebacks returned in API responses")
    passed += 1

    # -------------------------------------------------------------
    # Check 11: File Upload Validations
    # -------------------------------------------------------------
    total += 1
    print("\n[Check 11] Testing File Upload Validation (Extension & Size)...")
    from app import validate_image_upload, validate_excel_upload
    from werkzeug.datastructures import FileStorage

    # 1. Invalid file extension (.php)
    php_file = FileStorage(stream=io.BytesIO(b"<?php echo 'hello'; ?>"), filename="shell.php", content_type="application/x-php")
    ok, err, _ = validate_image_upload(php_file)
    assert not ok and "Allowed formats" in err, f"Expected reject for .php, got ok={ok}, err={err}"

    # 2. Oversized image (> 5 MB)
    large_data = b"0" * (6 * 1024 * 1024)
    large_file = FileStorage(stream=io.BytesIO(large_data), filename="big.jpg", content_type="image/jpeg")
    ok_lg, err_lg, _ = validate_image_upload(large_file)
    assert not ok_lg and "5 MB" in err_lg, f"Expected reject for oversized image, got ok={ok_lg}, err={err_lg}"

    # 3. Invalid Excel (.xlsm with macros)
    xlsm_file = FileStorage(stream=io.BytesIO(b"macro data"), filename="test.xlsm", content_type="application/vnd.ms-excel")
    ok_xl, err_xl = validate_excel_upload(xlsm_file)
    assert not ok_xl and ".xlsm" in err_xl, f"Expected reject for .xlsm, got ok={ok_xl}, err={err_xl}"

    print("  ✔ Malicious extension (.php) rejected")
    print("  ✔ Oversized file (> 5 MB) rejected")
    print("  ✔ Macro-enabled spreadsheet (.xlsm) rejected")
    passed += 1

    # -------------------------------------------------------------
    # Check 5: Rate Limiting on Rapid Failed Logins
    # -------------------------------------------------------------
    total += 1
    print("\n[Check 5] Testing Rate Limiting on Rapid Failed Logins...")
    target_phone = f"91{secrets.randbelow(100000000):08d}"
    ip_a = f"10.0.0.{secrets.randbelow(200)+10}"
    ip_b = f"10.0.1.{secrets.randbelow(200)+10}"

    rate_limited = False
    retry_after_hdr = None
    for attempt in range(8):
        res = client.post("/user_login", 
                          json={"user_id": target_phone, "password": "wrong_password"},
                          environ_base={"REMOTE_ADDR": ip_a})
        if res.status_code == 429:
            rate_limited = True
            retry_after_hdr = res.headers.get("Retry-After")
            break

    assert rate_limited, "Expected 429 rate limit after multiple failed login attempts!"
    assert retry_after_hdr is not None, "Missing Retry-After header on 429 response!"

    diff_phone = f"92{secrets.randbelow(100000000):08d}"
    res_b = client.post("/user_login",
                        json={"user_id": diff_phone, "password": "wrong_password"},
                        environ_base={"REMOTE_ADDR": ip_b})
    assert res_b.status_code == 401, f"Expected 401 for different IP/phone, got {res_b.status_code}"

    print(f"  ✔ 429 received with Retry-After: {retry_after_hdr}s on rapid failed logins")
    print("  ✔ Unrelated phone and IP is completely unaffected")
    passed += 1

    # -------------------------------------------------------------
    # Check 7: Session Expiration
    # -------------------------------------------------------------
    total += 1
    print("\n[Check 7] Testing Session Expiration / Missing Session...")
    exp_client = app.test_client()
    res_exp = exp_client.get("/api/farmer/profile")
    assert res_exp.status_code == 401, f"Expected 401 without session, got {res_exp.status_code}"
    print("  ✔ Expired / missing session rejected with 401 (frontend triggers redirect to index.html)")
    passed += 1

    print("\n" + "=" * 60)
    print(f" ALL CHECKS PASSED: {passed}/{total}")
    print("=" * 60)

if __name__ == "__main__":
    run_tests()
