import os
import sys
if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
import shutil
import re
import py_compile

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
app_path = os.path.join(backend_dir, "app.py")
bak_path = os.path.join(os.path.dirname(__file__), "app.py.bak")

# Create backup
shutil.copyfile(app_path, bak_path)
print(f"Backed up {app_path} to {bak_path}")

with open(app_path, "r", encoding="utf-8") as f:
    content = f.read()

# -------------------------------------------------------------------
# 1. REPLACE TOP OF APP.PY
# -------------------------------------------------------------------
top_old = """from flask import Flask, request, jsonify, send_file, send_from_directory, session
import mysql.connector
from flask_cors import CORS
import pandas as pd
import os
from decimal import Decimal
from dotenv import load_dotenv
load_dotenv()

from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "milkhub_secure_session_key_secret_2026")
CORS(app, supports_credentials=True)"""

top_new = """import os
import sys
import re
import time
import hmac
import secrets
import uuid
import traceback
from datetime import datetime, timedelta
from decimal import Decimal
from functools import wraps

from flask import Flask, request, jsonify, send_file, send_from_directory, session
import mysql.connector
from flask_cors import CORS
import pandas as pd
from dotenv import load_dotenv
load_dotenv()

from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from cryptography.fernet import Fernet
from PIL import Image

app = Flask(__name__)

# Strict SECRET_KEY enforcement
FLASK_DEBUG = os.getenv("FLASK_DEBUG", "false").lower() in ["true", "1", "yes"]
_secret_key = os.getenv("SECRET_KEY")
if not _secret_key:
    if not FLASK_DEBUG:
        raise RuntimeError(
            "CRITICAL SECURITY CONFIGURATION ERROR: SECRET_KEY environment variable is not set. "
            "Set SECRET_KEY in your .env or environment before running in production."
        )
    _secret_key = "dev-insecure-secret-key-change-in-prod"
    print("⚠️  WARNING: Running with insecure default SECRET_KEY in DEBUG mode. Set SECRET_KEY in .env!")

app.secret_key = _secret_key

# Session cookie configuration
SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "false").lower() in ["true", "1", "yes"]
app.config.update(
    PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=SESSION_COOKIE_SECURE
)

# CORS Configuration with explicit origins (No wildcard allowed)
cors_env = os.getenv("CORS_ORIGINS", "http://localhost:8080,http://127.0.0.1:8080")
ALLOWED_CORS_ORIGINS = [orig.strip() for orig in cors_env.split(",") if orig.strip()]
ALLOWED_ORIGIN_SET = set(ALLOWED_CORS_ORIGINS)

CORS(
    app,
    origins=ALLOWED_CORS_ORIGINS,
    supports_credentials=True,
    methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
    allow_headers=["Content-Type", "Authorization", "X-Requested-With"]
)

# Rate Limiter setup
limiter = Limiter(
    key_func=get_remote_address,
    app=app,
    default_limits=[],
    storage_uri=os.getenv("RATELIMIT_STORAGE_URI", "memory://")
)

@app.errorhandler(429)
def ratelimit_handler(e):
    retry_after = getattr(e, "retry_after", None)
    retry_sec = int(retry_after) if retry_after else 60
    resp = jsonify({"error": "Too many attempts. Try again later."})
    resp.status_code = 429
    resp.headers["Retry-After"] = str(retry_sec)
    return resp

# In-memory tracker for failed login attempts per phone number: max 5 per 15 min (900 sec)
_failed_login_attempts = {}

def record_failed_login(phone):
    if not phone:
        return
    norm = "".join(ch for ch in str(phone) if ch.isdigit())
    if not norm:
        return
    now = time.time()
    attempts = [t for t in _failed_login_attempts.get(norm, []) if now - t < 900]
    attempts.append(now)
    _failed_login_attempts[norm] = attempts

def is_phone_locked_out(phone):
    if not phone:
        return False
    norm = "".join(ch for ch in str(phone) if ch.isdigit())
    if not norm:
        return False
    now = time.time()
    attempts = [t for t in _failed_login_attempts.get(norm, []) if now - t < 900]
    _failed_login_attempts[norm] = attempts
    return len(attempts) >= 5

def clear_failed_logins(phone):
    if not phone:
        return
    norm = "".join(ch for ch in str(phone) if ch.isdigit())
    if norm in _failed_login_attempts:
        del _failed_login_attempts[norm]

# Simple CSRF protection for cookie sessions
@app.before_request
def csrf_protect():
    if request.method in ["POST", "PUT", "DELETE", "PATCH"]:
        origin = request.headers.get("Origin")
        if origin:
            clean_origin = origin.rstrip("/")
            req_host = request.host_url.rstrip("/")
            if clean_origin not in ALLOWED_ORIGIN_SET and clean_origin != req_host:
                return jsonify({"error": "Forbidden: Cross-site request rejected"}), 403

# Response security headers
@app.after_request
def add_security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if request.path.startswith("/api/") or response.mimetype == "application/json":
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    if SESSION_COOKIE_SECURE:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response

# Global Error Handlers (No raw MySQL or internal stack trace leaks)
@app.errorhandler(500)
def handle_500(err):
    app.logger.error("Internal Server Error (500): %s\\n%s", str(err), traceback.format_exc())
    return jsonify({"error": "Something went wrong"}), 500

@app.errorhandler(Exception)
def handle_unhandled_exception(err):
    from werkzeug.exceptions import HTTPException
    if isinstance(err, HTTPException):
        return err
    app.logger.error("Unhandled Exception: %s\\n%s", str(err), traceback.format_exc())
    return jsonify({"error": "Something went wrong"}), 500

# ==============================
# SECURITY HELPERS & ENCRYPTION
# ==============================
def mask(v, keep=4):
    \"\"\"
    Mask sensitive strings keeping last `keep` characters.
    Handles None, empty, or short strings safely.
    \"\"\"
    if v is None:
        return ""
    s = str(v).strip()
    if not s:
        return ""
    if len(s) <= keep:
        return s
    return "•" * (len(s) - keep) + s[-keep:]

def get_aadhaar_cipher():
    key = os.getenv("AADHAAR_ENC_KEY")
    if not key:
        return None
    try:
        return Fernet(key.strip().encode("utf-8"))
    except Exception as e:
        app.logger.error("Fernet initialization failed: %s", e)
        return None

def encrypt_aadhaar(plain):
    if not plain:
        return None
    cipher = get_aadhaar_cipher()
    if not cipher:
        return None
    return cipher.encrypt(str(plain).strip().encode("utf-8")).decode("utf-8")

def decrypt_aadhaar(enc_val, fallback=None):
    if not enc_val:
        return fallback
    cipher = get_aadhaar_cipher()
    if not cipher:
        return fallback
    try:
        return cipher.decrypt(str(enc_val).strip().encode("utf-8")).decode("utf-8")
    except Exception:
        return fallback

IFSC_REGEX = re.compile(r"^[A-Z]{4}0[A-Z0-9]{6}$")

def is_masked(val):
    if not val:
        return False
    return "•" in str(val)

def validate_aadhaar(val):
    s = str(val).strip()
    return bool(re.match(r"^\\d{12}$", s))

def validate_ifsc(val):
    s = str(val).strip().upper()
    return bool(IFSC_REGEX.match(s))

def validate_bank_account(val):
    s = str(val).strip()
    return bool(re.match(r"^\\d{9,18}$", s))

def verify_and_upgrade(cur, table, row_id_col, row_id, stored, supplied, con=None):
    \"\"\"
    Verify password and lazily upgrade legacy plaintext passwords to secure hashes.
    1. If stored starts with 'scrypt:' or 'pbkdf2:', uses check_password_hash.
    2. Otherwise legacy plain-text: compare with hmac.compare_digest on UTF-8 bytes.
       On success, rewrites row with generate_password_hash and commits.
    \"\"\"
    if not stored or not supplied:
        return False
        
    if stored.startswith("scrypt:") or stored.startswith("pbkdf2:"):
        return check_password_hash(stored, supplied)
        
    stored_bytes = stored.encode("utf-8")
    supplied_bytes = supplied.encode("utf-8")
    if hmac.compare_digest(stored_bytes, supplied_bytes):
        try:
            new_hash = generate_password_hash(supplied)
            cur.execute(f"UPDATE {table} SET password = %s WHERE {row_id_col} = %s", (new_hash, row_id))
            if con:
                con.commit()
        except Exception as e:
            app.logger.warning("Auto-upgrade password failed for %s %s: %s", table, row_id, e)
        return True
        
    return False

# Authorization Decorators
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        role = session.get("role")
        user_id = session.get("user_id")
        author_id = session.get("author_id")
        if not role or (not user_id and not author_id):
            return jsonify({"success": False, "error": "Unauthorized: Active login session required"}), 401
        return f(*args, **kwargs)
    return decorated_function

def role_required(required_role):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            role = session.get("role")
            author_id = session.get("author_id")
            user_id = session.get("user_id")
            
            if required_role == "admin":
                if role not in ("admin", "author") or not author_id:
                    return jsonify({"success": False, "error": "Forbidden: Admin access required"}), 403
            elif required_role == "farmer":
                if role not in ("farmer", "user") or not user_id:
                    return jsonify({"success": False, "error": "Forbidden: Farmer access required"}), 403
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# File Upload Security Helpers
IMAGE_EXTENSIONS = {'jpg', 'jpeg', 'png', 'webp'}
EXCEL_EXTENSIONS = {'xlsx', 'xls'}
MAX_IMAGE_SIZE = 5 * 1024 * 1024
MAX_EXCEL_SIZE = 10 * 1024 * 1024

def validate_image_upload(file_storage):
    filename = secure_filename(file_storage.filename or "")
    if '.' not in filename or filename.rsplit('.', 1)[1].lower() not in IMAGE_EXTENSIONS:
        return False, "Invalid image format. Allowed formats: jpg, jpeg, png, webp", None
    ext = filename.rsplit('.', 1)[1].lower()
    
    file_storage.seek(0, os.SEEK_END)
    size = file_storage.tell()
    file_storage.seek(0)
    if size > MAX_IMAGE_SIZE:
        return False, "Image file exceeds 5 MB limit", None
        
    try:
        img = Image.open(file_storage)
        img.verify()
        file_storage.seek(0)
    except Exception:
        return False, "Corrupted or invalid image file", None
        
    random_filename = f"{uuid.uuid4().hex}.{ext}"
    return True, "", random_filename

def validate_excel_upload(file_storage):
    filename = secure_filename(file_storage.filename or "")
    if '.' not in filename:
        return False, "Invalid Excel file"
    ext = filename.rsplit('.', 1)[1].lower()
    if ext == 'xlsm':
        return False, "Macro-enabled spreadsheets (.xlsm) are not permitted"
    if ext not in EXCEL_EXTENSIONS:
        return False, "Invalid Excel format. Allowed formats: .xlsx, .xls"
        
    file_storage.seek(0, os.SEEK_END)
    size = file_storage.tell()
    file_storage.seek(0)
    if size > MAX_EXCEL_SIZE:
        return False, "Excel file exceeds 10 MB limit"
    return True, ""
"""

assert top_old in content, "top_old not found in content"
content = content.replace(top_old, top_new, 1)
print("✔ Replaced top of app.py with security core")

# -------------------------------------------------------------------
# 2. REPLACE LOGIN AND AUTH ROUTES
# -------------------------------------------------------------------
auth_old_pattern = re.compile(
    r'# ==============================\s+# USER LOGIN\s+# ==============================.*?'
    r'# ==============================\s+# ADD USER \(AUTHOR\)',
    re.DOTALL
)

auth_new = """# ==============================
# USER LOGIN
# ==============================
@app.route("/user_login", methods=["POST"])
@limiter.limit("5 per minute; 30 per hour")
def user_login():
    data = request.json or {}
    user_input = (data.get("user_id") or "").strip()
    password = data.get("password") or ""

    if not user_input or not password:
        return jsonify(success=False, message="Missing credentials"), 400

    if is_phone_locked_out(user_input):
        resp = jsonify({"error": "Too many attempts. Try again later."})
        resp.status_code = 429
        resp.headers["Retry-After"] = "900"
        return resp

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute(\"\"\"
            SELECT user_id, user_name, author_id, password
            FROM users
            WHERE phone=%s
        \"\"\", (user_input,))
        user = cur.fetchone()

        if not user or not verify_and_upgrade(cur, "users", "user_id", user["user_id"], user["password"], password, con):
            record_failed_login(user_input)
            return jsonify(success=False, message="Invalid phone or password"), 401

        clear_failed_logins(user_input)
        session.clear()
        session.permanent = True
        session["user_id"] = user["user_id"]
        session["author_id"] = user["author_id"]
        session["user_name"] = user["user_name"]
        session["role"] = "farmer"
        return jsonify(
            success=True,
            user_id=user["user_id"],
            user_name=user["user_name"],
            author_id=user["author_id"]
        )
    finally:
        cur.close()
        con.close()


# ==============================
# UNIFIED LOGIN (USER OR AUTHOR)
# ==============================
@app.route("/login", methods=["POST"])
@limiter.limit("5 per minute; 30 per hour")
def unified_login():
    data = request.json or {}
    credential = (data.get("credential") or "").strip()
    password = data.get("password") or ""

    if not credential or not password:
        return jsonify(success=False, message="Missing credentials"), 400

    if is_phone_locked_out(credential):
        resp = jsonify({"error": "Too many attempts. Try again later."})
        resp.status_code = 429
        resp.headers["Retry-After"] = "900"
        return resp

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        # Check users table first (login by phone)
        cur.execute(\"\"\"
            SELECT user_id, user_name, author_id, password
            FROM users
            WHERE phone=%s
        \"\"\", (credential,))
        user = cur.fetchone()
        if user and verify_and_upgrade(cur, "users", "user_id", user["user_id"], user["password"], password, con):
            clear_failed_logins(credential)
            session.clear()
            session.permanent = True
            session["user_id"] = user["user_id"]
            session["author_id"] = user["author_id"]
            session["user_name"] = user["user_name"]
            session["role"] = "farmer"
            return jsonify(
                success=True,
                role="user",
                user_id=user["user_id"],
                user_name=user["user_name"],
                author_id=user["author_id"]
            )

        # Check authors table (login by email, phone, or name)
        cur.execute(\"\"\"
            SELECT author_id, author_name, email, phone, password
            FROM authors
            WHERE (email=%s OR phone=%s OR author_name=%s)
        \"\"\", (credential, credential, credential))
        author = cur.fetchone()
        if author and verify_and_upgrade(cur, "authors", "author_id", author["author_id"], author["password"], password, con):
            clear_failed_logins(credential)
            session.clear()
            session.permanent = True
            session["author_id"] = author["author_id"]
            session["author_name"] = author["author_name"]
            session["role"] = "admin"
            return jsonify(
                success=True,
                role="author",
                author_id=author["author_id"],
                author_name=author["author_name"],
                email=author["email"]
            )

        record_failed_login(credential)
        return jsonify(success=False, message="Invalid phone or password"), 401
    finally:
        cur.close()
        con.close()


# ==============================
# AUTHOR LOGIN
# ==============================
@app.route("/author_login", methods=["POST"])
@limiter.limit("5 per minute; 30 per hour")
def author_login():
    data = request.json or {}
    author_input = (data.get("author_input") or "").strip()
    password = data.get("password") or ""

    if not author_input or not password:
        return jsonify(success=False, message="Missing credentials"), 400

    if is_phone_locked_out(author_input):
        resp = jsonify({"error": "Too many attempts. Try again later."})
        resp.status_code = 429
        resp.headers["Retry-After"] = "900"
        return resp

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute(\"\"\"
            SELECT author_id, author_name, email, phone, password
            FROM authors
            WHERE (email=%s OR phone=%s OR author_name=%s)
        \"\"\", (author_input, author_input, author_input))
        author = cur.fetchone()

        if not author or not verify_and_upgrade(cur, "authors", "author_id", author["author_id"], author["password"], password, con):
            record_failed_login(author_input)
            return jsonify(success=False, message="Invalid phone or password"), 401

        clear_failed_logins(author_input)
        session.clear()
        session.permanent = True
        session["author_id"] = author["author_id"]
        session["author_name"] = author["author_name"]
        session["role"] = "admin"
        return jsonify(
            success=True,
            author={
                "author_id": author["author_id"],
                "author_name": author["author_name"],
                "email": author["email"]
            }
        )
    finally:
        cur.close()
        con.close()


@app.route("/logout", methods=["POST", "GET"])
def app_logout():
    session.clear()
    return jsonify(success=True, message="Logged out successfully")


# ==============================
# AUTHOR SIGNUP
# ==============================
@app.route("/author_signup", methods=["POST"])
def author_signup():
    data = request.json or {}

    author_name = clean_str(data.get("author_name"))
    milk_center_name = clean_str(data.get("milk_center_name"))
    author_id = uuid.uuid4().hex[:8].upper()
    email = clean_str(data.get("email"))
    phone = clean_str(data.get("phone"))
    password = data.get("password") or ""

    if not all([author_name, email, phone, password]):
        return jsonify(success=False, message="All fields required"), 400

    if len(password) < 8:
        return jsonify(success=False, message="Password must be at least 8 characters"), 400

    hashed_pw = generate_password_hash(password)

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute(
            "SELECT author_id FROM authors WHERE author_id=%s OR email=%s OR phone=%s",
            (author_id, email, phone)
        )
        if cur.fetchone():
            return jsonify(success=False, message="Author with this email or phone already exists"), 409

        cur2 = con.cursor()
        cur2.execute(\"\"\"
            INSERT INTO authors (author_name, milk_center_name, author_id, email, phone, password)
            VALUES (%s,%s,%s,%s,%s,%s)
        \"\"\", (author_name, milk_center_name, author_id, email, phone, hashed_pw))

        con.commit()
        cur2.close()

        return jsonify(success=True, message="Author signup successful", author_id=author_id)
    finally:
        cur.close()
        con.close()


# ==============================
# PASSWORD CHANGE & RESET APIS
# ==============================
@app.route("/api/change_password", methods=["POST"])
@login_required
@limiter.limit("5 per minute")
def change_password():
    data = request.json or {}
    current_password = data.get("current_password") or ""
    new_password = data.get("new_password") or ""

    if not current_password or not new_password:
        return jsonify(success=False, message="Current and new password are required"), 400

    if len(new_password) < 8:
        return jsonify(success=False, message="New password must be at least 8 characters"), 400

    role = session.get("role")
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        if role in ("admin", "author"):
            author_id = session.get("author_id")
            cur.execute("SELECT password FROM authors WHERE author_id=%s", (author_id,))
            row = cur.fetchone()
            if not row or not verify_and_upgrade(cur, "authors", "author_id", author_id, row["password"], current_password, con):
                return jsonify(success=False, message="Invalid current password"), 401
            hashed = generate_password_hash(new_password)
            cur.execute("UPDATE authors SET password=%s WHERE author_id=%s", (hashed, author_id))
            con.commit()
            return jsonify(success=True, message="Password changed successfully")
        else:
            user_id = session.get("user_id")
            author_id = session.get("author_id")
            cur.execute("SELECT password FROM users WHERE user_id=%s AND author_id=%s", (user_id, author_id))
            row = cur.fetchone()
            if not row or not verify_and_upgrade(cur, "users", "user_id", user_id, row["password"], current_password, con):
                return jsonify(success=False, message="Invalid current password"), 401
            hashed = generate_password_hash(new_password)
            cur.execute("UPDATE users SET password=%s WHERE user_id=%s AND author_id=%s", (hashed, user_id, author_id))
            con.commit()
            return jsonify(success=True, message="Password changed successfully")
    finally:
        cur.close()
        con.close()


@app.route("/api/admin/farmers/<user_id>/reset-password", methods=["POST"])
@role_required("admin")
@limiter.limit("5 per minute")
def admin_reset_farmer_password(user_id):
    author_id = session.get("author_id")
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("SELECT id, user_name FROM users WHERE user_id=%s AND author_id=%s", (user_id, author_id))
        user = cur.fetchone()
        if not user:
            return jsonify(success=False, message="Farmer not found"), 404

        temp_password = secrets.token_urlsafe(10)
        hashed = generate_password_hash(temp_password)
        cur.execute("UPDATE users SET password=%s WHERE user_id=%s AND author_id=%s", (hashed, user_id, author_id))
        con.commit()
        return jsonify(
            success=True,
            message="Temporary password generated. It will only be shown once.",
            temporary_password=temp_password
        )
    finally:
        cur.close()
        con.close()


@app.route("/api/admin/farmers/<user_id>/reveal-kyc", methods=["POST"])
@role_required("admin")
@limiter.limit("5 per minute")
def admin_reveal_kyc(user_id):
    author_id = session.get("author_id")
    data = request.json or {}
    admin_password = data.get("password") or ""

    if not admin_password:
        return jsonify(success=False, message="Admin password is required to reveal sensitive KYC data"), 400

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        # Verify admin password
        cur.execute("SELECT password FROM authors WHERE author_id=%s", (author_id,))
        author = cur.fetchone()
        if not author:
            return jsonify(success=False, message="Author session invalid"), 401

        if not verify_and_upgrade(cur, "authors", "author_id", author_id, author["password"], admin_password, con):
            return jsonify(success=False, message="Invalid admin password"), 401

        # Fetch farmer KYC details
        cur.execute(\"\"\"
            SELECT user_id, user_name, aadhar_no, aadhar_enc, aadhar_last4,
                   bank_account_no, ifsc_code, bank_name
            FROM users
            WHERE user_id=%s AND author_id=%s
        \"\"\", (user_id, author_id))
        user = cur.fetchone()
        if not user:
            return jsonify(success=False, message="Farmer not found"), 404

        full_aadhaar = decrypt_aadhaar(user.get("aadhar_enc"), fallback=user.get("aadhar_no")) or ""

        # Log reveal action
        ip = get_remote_address()
        cur.execute(\"\"\"
            INSERT INTO kyc_reveal_log (author_id, user_id, ip)
            VALUES (%s, %s, %s)
        \"\"\", (author_id, user_id, ip))
        con.commit()

        return jsonify(
            success=True,
            aadhar_no=full_aadhaar,
            bank_account_no=user.get("bank_account_no") or "",
            ifsc_code=user.get("ifsc_code") or "",
            bank_name=user.get("bank_name") or ""
        )
    finally:
        cur.close()
        con.close()


# ==============================
# ADD USER (AUTHOR)"""

assert auth_old_pattern.search(content) is not None, "auth_old_pattern did not match"
content = auth_old_pattern.sub(auth_new, content)
print("✔ Replaced authentication, signup, and added reset-password / reveal-kyc routes")

# -------------------------------------------------------------------
# 3. REPLACE ADD_USER, GET_USERS_BY_AUTHOR, GET_USER_PROFILE
# -------------------------------------------------------------------
user_block_pattern = re.compile(
    r'@app\.route\("/add_user", methods=\["POST"\]\)\s+def add_user\(\):.*?'
    r'# ============================================================\s+# ✅ GET MILK RECORDS \(FIXED\)',
    re.DOTALL
)

user_block_new = """@app.route("/add_user", methods=["POST"])
@role_required("admin")
def add_user():
    data = request.json or {}

    author_id = session.get("author_id") # Strictly scoped from admin session
    user_id = clean_str(data.get("user_id"))
    name = clean_str(data.get("name"))
    phone = clean_str(data.get("phone"))
    password = data.get("password") or ""
    aadhar_no = clean_str(data.get("aadhar_no"))
    bank_account_no = clean_str(data.get("bank_account_no"))
    ifsc_code = clean_str(data.get("ifsc_code")).upper()
    bank_name = clean_str(data.get("bank_name"))

    if not all([user_id, name, phone, password]):
        return jsonify(success=False, message="All fields required"), 400

    if len(password) < 8:
        return jsonify(success=False, message="Password must be at least 8 characters"), 400

    # KYC validations
    aadhar_enc = None
    aadhar_last4 = None
    if aadhar_no:
        if not validate_aadhaar(aadhar_no):
            return jsonify(success=False, message="Aadhaar must be exactly 12 digits"), 400
        aadhar_last4 = aadhar_no[-4:]
        aadhar_enc = encrypt_aadhaar(aadhar_no)

    if bank_account_no and not validate_bank_account(bank_account_no):
        return jsonify(success=False, message="Bank account must be 9 to 18 digits"), 400

    if ifsc_code and not validate_ifsc(ifsc_code):
        return jsonify(success=False, message="Invalid IFSC format (e.g. SBIN0001234)"), 400

    hashed_pw = generate_password_hash(password)
    login_id = user_id.upper()

    con = get_db()
    cur = con.cursor()
    try:
        cur.execute(\"\"\"
            SELECT user_id FROM users
            WHERE author_id=%s AND user_id=%s
        \"\"\", (author_id, user_id))

        if cur.fetchone():
            return jsonify(success=False, message="User already exists"), 409

        cur.execute(\"\"\"
            INSERT INTO users (user_id, login_id, user_name, phone, password, author_id,
                               aadhar_no, aadhar_enc, aadhar_last4, bank_account_no, ifsc_code, bank_name, rfid_tag)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        \"\"\", (user_id, login_id, name, phone, hashed_pw, author_id,
              None, aadhar_enc, aadhar_last4, bank_account_no, ifsc_code, bank_name, data.get("rfid_tag")))

        con.commit()
        return jsonify(success=True, message="User added successfully")
    finally:
        cur.close()
        con.close()


# ==============================
# GET USERS BY AUTHOR
# ==============================
@app.route("/get_users_by_author/<author_id>")
@role_required("admin")
def get_users_by_author(author_id):
    # Enforce session author_id to prevent IDOR
    logged_aid = session.get("author_id")
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute(\"\"\"
            SELECT u.user_id, u.login_id, u.user_name, u.phone,
                   u.aadhar_no, u.aadhar_enc, u.aadhar_last4,
                   u.bank_account_no, u.ifsc_code, u.bank_name, u.rfid_tag,
                   COALESCE(an.animal_count, 0) AS animal_count
            FROM users u
            LEFT JOIN (
                SELECT author_id, user_id, COUNT(*) AS animal_count
                FROM animals
                GROUP BY author_id, user_id
            ) an ON an.author_id = u.author_id AND an.user_id = u.user_id
            WHERE u.author_id=%s
            ORDER BY u.user_id ASC
        \"\"\", (logged_aid,))
        rows = cur.fetchall()
        for r in rows:
            last4 = r.get("aadhar_last4")
            if last4:
                r["aadhar_no"] = f"••••••••{last4}"
            elif r.get("aadhar_no"):
                r["aadhar_no"] = mask(r["aadhar_no"], keep=4)
            else:
                r["aadhar_no"] = ""

            r["bank_account_no"] = mask(r.get("bank_account_no"), keep=4)
            r.pop("aadhar_enc", None)
            r.pop("aadhar_last4", None)
            r.pop("password", None)
        return jsonify(rows)
    finally:
        cur.close()
        con.close()


# ==============================
# GET USER PROFILE
# ==============================
@app.route("/get_user_profile/<user_id>")
@login_required
def get_user_profile(user_id):
    role = session.get("role")
    logged_uid = session.get("user_id")
    logged_aid = session.get("author_id")

    # If farmer: strictly scope to self
    if role in ("farmer", "user"):
        if str(user_id) != str(logged_uid):
            return jsonify(success=False, error="Forbidden: You cannot access another farmer's profile"), 403

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        if role in ("admin", "author"):
            cur.execute(\"\"\"
                SELECT user_id, user_name, phone, profile_photo,
                       aadhar_no, aadhar_enc, aadhar_last4, bank_account_no, ifsc_code, bank_name, rfid_tag
                FROM users
                WHERE user_id=%s AND author_id=%s
            \"\"\", (user_id, logged_aid))
        else:
            cur.execute(\"\"\"
                SELECT user_id, user_name, phone, profile_photo,
                       aadhar_no, aadhar_enc, aadhar_last4, bank_account_no, ifsc_code, bank_name, rfid_tag
                FROM users
                WHERE user_id=%s AND author_id=%s
            \"\"\", (logged_uid, logged_aid))

        user = cur.fetchone()
        if not user:
            return jsonify(success=False, message="User not found"), 404

        last4 = user.get("aadhar_last4")
        if last4:
            user["aadhar_no"] = f"••••••••{last4}"
        elif user.get("aadhar_no"):
            user["aadhar_no"] = mask(user["aadhar_no"], keep=4)
        else:
            user["aadhar_no"] = ""

        user["bank_account_no"] = mask(user.get("bank_account_no"), keep=4)
        user.pop("aadhar_enc", None)
        user.pop("aadhar_last4", None)
        user.pop("password", None)
        return jsonify(user)
    finally:
        cur.close()
        con.close()


# ============================================================
# ✅ GET MILK RECORDS (FIXED)"""

assert user_block_pattern.search(content) is not None, "user_block_pattern did not match"
content = user_block_pattern.sub(user_block_new, content)
print("✔ Replaced add_user, get_users_by_author, and get_user_profile")

# -------------------------------------------------------------------
# 4. REPLACE UPDATE_USER & GET_USER_BY_RFID
# -------------------------------------------------------------------
rfid_old_pattern = re.compile(
    r'@app\.route\("/get_user_by_rfid"\)\s+def get_user_by_rfid\(\):.*?'
    r'@app\.route\("/export_accounting"\)',
    re.DOTALL
)

rfid_new = """@app.route("/get_user_by_rfid")
@role_required("admin")
def get_user_by_rfid():
    rfid_tag = request.args.get("rfid_tag", "").strip()
    author_id = session.get("author_id") # Strictly scoped
    if not rfid_tag:
        return jsonify(success=False, message="rfid_tag is required"), 400

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute(\"\"\"
            SELECT user_id, user_name, phone, aadhar_no, aadhar_enc, aadhar_last4,
                   bank_account_no, ifsc_code, bank_name, rfid_tag
            FROM users
            WHERE rfid_tag=%s AND author_id=%s
            LIMIT 1
        \"\"\", (rfid_tag, author_id))
        user = cur.fetchone()
        if user:
            last4 = user.get("aadhar_last4")
            if last4:
                user["aadhar_no"] = f"••••••••{last4}"
            elif user.get("aadhar_no"):
                user["aadhar_no"] = mask(user["aadhar_no"], keep=4)
            else:
                user["aadhar_no"] = ""
            user["bank_account_no"] = mask(user.get("bank_account_no"), keep=4)
            user.pop("aadhar_enc", None)
            user.pop("aadhar_last4", None)
            user.pop("password", None)
            return jsonify(success=True, user=user)
        return jsonify(success=False, message="User not found for this RFID tag"), 404
    finally:
        cur.close()
        con.close()


@app.route("/update_user", methods=["POST"])
@role_required("admin")
def update_user():
    data = request.json or {}
    author_id = session.get("author_id") # Strictly from session
    user_id = clean_str(data.get("user_id"))
    rfid_tag = clean_str(data.get("rfid_tag"))
    name = clean_str(data.get("name"))
    phone = clean_str(data.get("phone"))
    raw_password = data.get("password")
    aadhar_no = clean_str(data.get("aadhar_no"))
    bank_account_no = clean_str(data.get("bank_account_no"))
    ifsc_code = clean_str(data.get("ifsc_code")).upper()
    bank_name = clean_str(data.get("bank_name"))

    if not user_id:
        return jsonify(success=False, message="User ID required"), 400

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute(\"\"\"
            SELECT id, aadhar_no, aadhar_enc, aadhar_last4, bank_account_no, ifsc_code, bank_name
            FROM users
            WHERE user_id=%s AND author_id=%s
        \"\"\", (user_id, author_id))
        existing = cur.fetchone()
        if not existing:
            return jsonify(success=False, message="User not found"), 404

        updates = ["user_name=%s", "phone=%s", "rfid_tag=%s"]
        params = [name, phone, rfid_tag]

        # Password handling: only update if explicitly provided
        if raw_password and raw_password.strip():
            if len(raw_password) < 8:
                return jsonify(success=False, message="Password must be at least 8 characters"), 400
            updates.append("password=%s")
            params.append(generate_password_hash(raw_password))

        # Aadhaar handling: reject/ignore masked values
        if aadhar_no and not is_masked(aadhar_no):
            if not validate_aadhaar(aadhar_no):
                return jsonify(success=False, message="Aadhaar must be exactly 12 digits"), 400
            updates.append("aadhar_enc=%s")
            params.append(encrypt_aadhaar(aadhar_no))
            updates.append("aadhar_last4=%s")
            params.append(aadhar_no[-4:])
            updates.append("aadhar_no=%s")
            params.append(None)

        # Bank account handling: reject/ignore masked values
        if bank_account_no and not is_masked(bank_account_no):
            if not validate_bank_account(bank_account_no):
                return jsonify(success=False, message="Bank account must be 9 to 18 digits"), 400
            updates.append("bank_account_no=%s")
            params.append(bank_account_no)

        if ifsc_code:
            if not validate_ifsc(ifsc_code):
                return jsonify(success=False, message="Invalid IFSC format (e.g. SBIN0001234)"), 400
            updates.append("ifsc_code=%s")
            params.append(ifsc_code)

        if bank_name:
            updates.append("bank_name=%s")
            params.append(bank_name)

        params.extend([user_id, author_id])
        sql = f"UPDATE users SET {', '.join(updates)} WHERE user_id=%s AND author_id=%s"
        cur.execute(sql, tuple(params))
        con.commit()
        return jsonify(success=True, message="User updated successfully")
    finally:
        cur.close()
        con.close()


@app.route("/export_accounting")"""

assert rfid_old_pattern.search(content) is not None, "rfid_old_pattern did not match"
content = rfid_old_pattern.sub(rfid_new, content)
print("✔ Replaced get_user_by_rfid and update_user")

# -------------------------------------------------------------------
# 5. SECURE EXPORT_ACCOUNTING WITH ADMIN AUTH
# -------------------------------------------------------------------
exp_old = """@app.route("/export_accounting")
def export_accounting():
    author_id = request.args.get("author_id", "").strip()"""

exp_new = """@app.route("/export_accounting")
@role_required("admin")
def export_accounting():
    author_id = session.get("author_id")"""

assert exp_old in content, "exp_old not found"
content = content.replace(exp_old, exp_new, 1)
print("✔ Secured export_accounting with @role_required('admin') and session author_id")

# -------------------------------------------------------------------
# 6. FIX SQL INJECTIONS
# -------------------------------------------------------------------
# 6a. approve_request (line 982)
approve_old = """        # Only update user fields if it's a direct user table column
        user_updatable_fields = {"user_name", "phone", "bank_account_no", "ifsc_code", "aadhar_no", "bank_name"}
        if r["field_name"] in user_updatable_fields:
            cur2.execute(f"UPDATE users SET {r['field_name']}=%s WHERE user_id=%s AND author_id=%s",
                         (r["new_value"], r["user_id"], r["author_id"]))"""

approve_new = """        # Only update user fields if it's a direct user table column (parameterized / whitelisted)
        fn = r["field_name"]
        nv = r["new_value"]
        uid = r["user_id"]
        aid = r["author_id"]

        if fn == "aadhar_no":
            if not is_masked(nv) and validate_aadhaar(nv):
                enc = encrypt_aadhaar(nv)
                last4 = nv[-4:]
                cur2.execute(
                    "UPDATE users SET aadhar_enc=%s, aadhar_last4=%s, aadhar_no=NULL WHERE user_id=%s AND author_id=%s",
                    (enc, last4, uid, aid)
                )
        elif fn == "bank_account_no":
            if not is_masked(nv) and validate_bank_account(nv):
                cur2.execute("UPDATE users SET bank_account_no=%s WHERE user_id=%s AND author_id=%s", (nv, uid, aid))
        elif fn == "ifsc_code":
            if validate_ifsc(nv):
                cur2.execute("UPDATE users SET ifsc_code=%s WHERE user_id=%s AND author_id=%s", (nv.upper(), uid, aid))
        elif fn == "user_name":
            cur2.execute("UPDATE users SET user_name=%s WHERE user_id=%s AND author_id=%s", (nv, uid, aid))
        elif fn == "phone":
            cur2.execute("UPDATE users SET phone=%s WHERE user_id=%s AND author_id=%s", (nv, uid, aid))
        elif fn == "bank_name":
            cur2.execute("UPDATE users SET bank_name=%s WHERE user_id=%s AND author_id=%s", (nv, uid, aid))"""

assert approve_old in content, "approve_old not found"
content = content.replace(approve_old, approve_new, 1)
print("✔ Fixed SQL injection in approve_request")

# 6b. update_center_settings (line 1991)
update_center_old = """        params.append(author_id)
        cur.execute(f"UPDATE authors SET {', '.join(updates)} WHERE author_id=%s", tuple(params))"""

update_center_new = """        # Whitelist dynamic updates for SQL injection prevention
        ALLOWED_SETTINGS = {"advance_cap_percent=%s", "latitude=%s", "longitude=%s"}
        safe_updates = [u for u in updates if u in ALLOWED_SETTINGS]
        if not safe_updates:
            return jsonify(success=True, message="No changes provided")
        params.append(author_id)
        cur.execute(f"UPDATE authors SET {', '.join(safe_updates)} WHERE author_id=%s", tuple(params))"""

assert update_center_old in content, "update_center_old not found"
content = content.replace(update_center_old, update_center_new, 1)
print("✔ Fixed SQL injection in update_center_settings")

# 6c. animal events (line 7263)
events_old = """        params = [author_id]
        user_clause = ""
        if user_id:
            user_clause = "AND e.user_id = %s"
            params.append(user_id)
        params.append(days)

        query = f\"\"\"
            SELECT e.id, e.animal_id, e.user_id, e.author_id, e.event_type,
                   e.due_date, e.done_date, e.status, e.notes, e.notified_at, e.created_at,
                   a.name AS animal_name, a.tag_no AS animal_tag, a.species AS animal_species,
                   CASE WHEN e.due_date < CURDATE() THEN 1 ELSE 0 END AS is_overdue,
                   DATEDIFF(e.due_date, CURDATE()) AS days_until_due
            FROM animal_events e
            JOIN animals a ON e.animal_id = a.id
            WHERE e.author_id = %s {user_clause}
              AND e.status = 'PLANNED'
              AND e.due_date <= DATE_ADD(CURDATE(), INTERVAL %s DAY)
            ORDER BY e.due_date ASC, e.id ASC
        \"\"\"
        cur.execute(query, tuple(params))"""

events_new = """        if user_id:
            query = \"\"\"
                SELECT e.id, e.animal_id, e.user_id, e.author_id, e.event_type,
                       e.due_date, e.done_date, e.status, e.notes, e.notified_at, e.created_at,
                       a.name AS animal_name, a.tag_no AS animal_tag, a.species AS animal_species,
                       CASE WHEN e.due_date < CURDATE() THEN 1 ELSE 0 END AS is_overdue,
                       DATEDIFF(e.due_date, CURDATE()) AS days_until_due
                FROM animal_events e
                JOIN animals a ON e.animal_id = a.id
                WHERE e.author_id = %s AND e.user_id = %s
                  AND e.status = 'PLANNED'
                  AND e.due_date <= DATE_ADD(CURDATE(), INTERVAL %s DAY)
                ORDER BY e.due_date ASC, e.id ASC
            \"\"\"
            cur.execute(query, (author_id, user_id, days))
        else:
            query = \"\"\"
                SELECT e.id, e.animal_id, e.user_id, e.author_id, e.event_type,
                       e.due_date, e.done_date, e.status, e.notes, e.notified_at, e.created_at,
                       a.name AS animal_name, a.tag_no AS animal_tag, a.species AS animal_species,
                       CASE WHEN e.due_date < CURDATE() THEN 1 ELSE 0 END AS is_overdue,
                       DATEDIFF(e.due_date, CURDATE()) AS days_until_due
                FROM animal_events e
                JOIN animals a ON e.animal_id = a.id
                WHERE e.author_id = %s
                  AND e.status = 'PLANNED'
                  AND e.due_date <= DATE_ADD(CURDATE(), INTERVAL %s DAY)
                ORDER BY e.due_date ASC, e.id ASC
            \"\"\"
            cur.execute(query, (author_id, days))"""

assert events_old in content, "events_old not found in content"
content = content.replace(events_old, events_new, 1)
print("✔ Fixed SQL injection in upcoming animal events query")

# -------------------------------------------------------------------
# 7. UPDATE REQUEST_UPDATE & API_FARMER_REQUEST_UPDATE VALIDATIONS
# -------------------------------------------------------------------
req_up_old = """    allowed_fields = {"user_name", "phone", "bank_account_no", "ifsc_code", "aadhar_no", "bank_name", "card_reissue", "cash_advance", "feed_advance"}
    if field not in allowed_fields:
        return jsonify(success=False, message="Invalid field"), 400"""

req_up_new = """    allowed_fields = {"user_name", "phone", "bank_account_no", "ifsc_code", "aadhar_no", "bank_name", "card_reissue", "cash_advance", "feed_advance"}
    if field not in allowed_fields:
        return jsonify(success=False, message="Invalid field"), 400
    if is_masked(value):
        return jsonify(success=False, message="Masked values cannot be submitted for updates"), 400
    if field == "aadhar_no" and not validate_aadhaar(value):
        return jsonify(success=False, message="Aadhaar must be exactly 12 digits"), 400
    if field == "bank_account_no" and not validate_bank_account(value):
        return jsonify(success=False, message="Bank account must be 9 to 18 digits"), 400
    if field == "ifsc_code" and not validate_ifsc(value):
        return jsonify(success=False, message="Invalid IFSC format (e.g. SBIN0001234)"), 400"""

assert req_up_old in content, "req_up_old not found"
content = content.replace(req_up_old, req_up_new, 1)

farmer_req_old = """    if not field or field not in allowed_fields:
        return jsonify(success=False, error="Invalid field requested for update"), 400
    if not value:
        return jsonify(success=False, error="New value cannot be empty"), 400"""

farmer_req_new = """    if not field or field not in allowed_fields:
        return jsonify(success=False, error="Invalid field requested for update"), 400
    if not value:
        return jsonify(success=False, error="New value cannot be empty"), 400
    if is_masked(value):
        return jsonify(success=False, error="Masked values cannot be submitted for updates"), 400
    if field == "aadhar_no" and not validate_aadhaar(value):
        return jsonify(success=False, error="Aadhaar must be exactly 12 digits"), 400
    if field == "bank_account_no" and not validate_bank_account(value):
        return jsonify(success=False, error="Bank account must be 9 to 18 digits"), 400
    if field == "ifsc_code" and not validate_ifsc(value):
        return jsonify(success=False, error="Invalid IFSC format (e.g. SBIN0001234)"), 400"""

assert farmer_req_old in content, "farmer_req_old not found"
content = content.replace(farmer_req_old, farmer_req_new, 1)
print("✔ Added KYC masking & format validations to request_update and api_farmer_request_update")

# -------------------------------------------------------------------
# 8. SECURE UPLOAD ROUTES (PHOTO & EXCEL)
# -------------------------------------------------------------------
photo_old_pattern = re.compile(
    r'@app\.route\("/upload_user_photo", methods=\["POST"\]\)\s+def upload_user_photo\(\):.*?'
    r'# USER WEEKLY MILK REPORT',
    re.DOTALL
)

photo_new = """@app.route("/upload_user_photo", methods=["POST"])
@login_required
def upload_user_photo():
    role = session.get("role")
    logged_aid = session.get("author_id")
    logged_uid = session.get("user_id")

    user_id = request.form.get("user_id")
    if not user_id:
        return jsonify(success=False, message="User ID is missing"), 400

    if role in ("farmer", "user"):
        if str(user_id) != str(logged_uid):
            return jsonify(success=False, message="Forbidden: You can only upload your own photo"), 403

    if 'photo' not in request.files:
        return jsonify(success=False, message="No photo part"), 400

    file = request.files['photo']
    if not file or file.filename == '':
        return jsonify(success=False, message="No selected file"), 400

    valid, err_msg, random_filename = validate_image_upload(file)
    if not valid:
        return jsonify(success=False, message=err_msg), 400

    filepath = os.path.join(app.config['UPLOAD_FOLDER'], random_filename)
    file.save(filepath)

    con = get_db()
    cur = con.cursor()
    try:
        if role in ("admin", "author"):
            cur.execute("UPDATE users SET profile_photo=%s WHERE user_id=%s AND author_id=%s", (random_filename, user_id, logged_aid))
        else:
            cur.execute("UPDATE users SET profile_photo=%s WHERE user_id=%s AND author_id=%s", (random_filename, logged_uid, logged_aid))
        con.commit()
        return jsonify(success=True, message="Photo uploaded successfully", filename=random_filename)
    finally:
        cur.close()
        con.close()


@app.route("/upload_author_photo", methods=["POST"])
@role_required("admin")
def upload_author_photo():
    author_id = session.get("author_id")
    if 'photo' not in request.files:
        return jsonify(success=False, message="No photo part"), 400

    file = request.files['photo']
    if not file or file.filename == '':
        return jsonify(success=False, message="No selected file"), 400

    valid, err_msg, random_filename = validate_image_upload(file)
    if not valid:
        return jsonify(success=False, message=err_msg), 400

    filepath = os.path.join(app.config['UPLOAD_FOLDER'], random_filename)
    file.save(filepath)

    con = get_db()
    cur = con.cursor()
    try:
        cur.execute("UPDATE authors SET profile_photo=%s WHERE author_id=%s", (random_filename, author_id))
        con.commit()
        return jsonify(success=True, message="Photo uploaded successfully", filename=random_filename)
    finally:
        cur.close()
        con.close()

# USER WEEKLY MILK REPORT"""

assert photo_old_pattern.search(content) is not None, "photo_old_pattern did not match"
content = photo_old_pattern.sub(photo_new, content)
print("✔ Replaced photo uploads with strict Pillow validation and UUID storage")

# Excel upload checks
upload_excel_old = """    logged_author_id = (request.form.get("author_id") or "").strip()
    commit_db = request.form.get("commit") == "true"
    
    if not logged_author_id:
        return jsonify(success=False, message="Missing author_id"), 400

    try:
        df = pd.read_excel(request.files["file"])
    except Exception:
        return jsonify(success=False, message="Invalid Excel file format"), 400"""

upload_excel_new = """    logged_author_id = session.get("author_id")
    commit_db = request.form.get("commit") == "true"

    valid, err_msg = validate_excel_upload(request.files["file"])
    if not valid:
        return jsonify(success=False, message=err_msg), 400

    try:
        df = pd.read_excel(request.files["file"])
    except Exception:
        return jsonify(success=False, message="Invalid Excel file format"), 400"""

assert upload_excel_old in content, "upload_excel_old not found"
content = content.replace(upload_excel_old, upload_excel_new, 1)

feed_excel_old = """    # 2️⃣ Get logged-in author_id
    logged_author_id = (request.form.get("author_id") or "").strip()
    if not logged_author_id:
        return jsonify(success=False, message="Missing author_id"), 400

    # 3️⃣ Read Excel
    try:
        df = pd.read_excel(request.files["file"])
    except Exception:
        return jsonify(success=False, message="Invalid Excel file"), 400"""

feed_excel_new = """    # 2️⃣ Get logged-in author_id strictly from session
    logged_author_id = session.get("author_id")

    # 3️⃣ Validate & Read Excel
    valid, err_msg = validate_excel_upload(request.files["file"])
    if not valid:
        return jsonify(success=False, message=err_msg), 400

    try:
        df = pd.read_excel(request.files["file"])
    except Exception:
        return jsonify(success=False, message="Invalid Excel file"), 400"""

assert feed_excel_old in content, "feed_excel_old not found"
content = content.replace(feed_excel_old, feed_excel_new, 1)
print("✔ Secured upload_excel and upload_feed_excel")

# -------------------------------------------------------------------
# 9. MASK KYC IN API_FARMER_PROFILE & API_ADMIN_MEMBERS_PAYMENT_DETAILS
# -------------------------------------------------------------------
farmer_prof_old = """        cur.execute(\"\"\"
            SELECT u.user_id, u.user_name, u.phone, u.profile_photo,
                   u.aadhar_no, u.bank_account_no, u.ifsc_code, u.bank_name,
                   u.rfid_tag, u.user_name_local, u.collection_agent,
                   a.author_name, a.milk_center_name, a.phone AS center_phone
            FROM users u
            LEFT JOIN authors a ON u.author_id = a.author_id
            WHERE u.user_id = %s AND u.author_id = %s
        \"\"\", (user_id, author_id))
        row = cur.fetchone()
        if not row:
            return jsonify(success=False, error="Farmer record not found"), 404
        return jsonify(success=True, data=row)"""

farmer_prof_new = """        cur.execute(\"\"\"
            SELECT u.user_id, u.user_name, u.phone, u.profile_photo,
                   u.aadhar_no, u.aadhar_enc, u.aadhar_last4, u.bank_account_no, u.ifsc_code, u.bank_name,
                   u.rfid_tag, u.user_name_local, u.collection_agent,
                   a.author_name, a.milk_center_name, a.phone AS center_phone
            FROM users u
            LEFT JOIN authors a ON u.author_id = a.author_id
            WHERE u.user_id = %s AND u.author_id = %s
        \"\"\", (user_id, author_id))
        row = cur.fetchone()
        if not row:
            return jsonify(success=False, error="Farmer record not found"), 404

        last4 = row.get("aadhar_last4")
        if last4:
            row["aadhar_no"] = f"••••••••{last4}"
        elif row.get("aadhar_no"):
            row["aadhar_no"] = mask(row["aadhar_no"], keep=4)
        else:
            row["aadhar_no"] = ""
        row["bank_account_no"] = mask(row.get("bank_account_no"), keep=4)
        row.pop("aadhar_enc", None)
        row.pop("aadhar_last4", None)
        row.pop("password", None)
        return jsonify(success=True, data=row)"""

assert farmer_prof_old in content, "farmer_prof_old not found"
content = content.replace(farmer_prof_old, farmer_prof_new, 1)

content = re.sub(
    r'"bank_account_no":\s*u\.get\("bank_account_no"\)\s*or\s*"--"',
    '"bank_account_no": mask(u.get("bank_account_no"), keep=4) or "--"',
    content
)
print("✔ Masked sensitive fields in api_farmer_profile and api_admin_members_payment_details")

# Write out changes
with open(app_path, "w", encoding="utf-8") as f:
    f.write(content)

# Validate compilation
py_compile.compile(app_path, doraise=True)
print("✔ Compilation verified: app.py compiles cleanly!")
