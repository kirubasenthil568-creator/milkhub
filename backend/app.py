import os
import io
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
import sys
import re
import time
import hmac
import secrets
import uuid
import traceback
import json
from datetime import datetime, date, timedelta
from decimal import Decimal
import xml.sax.saxutils as xml_sax
from functools import wraps

from flask import Flask, request, jsonify, send_file, send_from_directory, session
from markupsafe import escape
import mysql.connector
from flask_cors import CORS
import pandas as pd
from dotenv import load_dotenv
_base_dir = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(_base_dir, ".env"))
load_dotenv(os.path.join(os.path.dirname(_base_dir), ".env"))
load_dotenv()

from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from cryptography.fernet import Fernet
from PIL import Image

app = Flask(__name__)

# Register Legal, Privacy & Compliance Blueprint (Nexafo Tech Private Limited)
from legal_module import legal_bp, record_acceptance_in_tx, ensure_legal_tables
app.register_blueprint(legal_bp)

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

# Session cookie configuration (Secure defaults to True in non-debug/production mode)
_secure_env = os.getenv("SESSION_COOKIE_SECURE")
SESSION_COOKIE_SECURE = (
    (not FLASK_DEBUG)
    if _secure_env is None
    else (_secure_env.lower() in ["true", "1", "yes"])
)
app.config.update(
    PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=SESSION_COOKIE_SECURE
)

# Strict AADHAAR_ENC_KEY enforcement in production
if not FLASK_DEBUG and not os.getenv("AADHAAR_ENC_KEY"):
    app.logger.warning(
        "SECURITY WARNING: AADHAAR_ENC_KEY is not set in non-debug mode. "
        "Set AADHAAR_ENC_KEY (Fernet key) before storing Aadhaar data."
    )

def security_event(event_type, **details):
    """Emit structured security audit log without secrets/PII values."""
    payload = {
        "event": event_type,
        "ip": request.remote_addr if request else None,
        "path": request.path if request else None,
        **{k: v for k, v in details.items() if k.lower() not in ("password", "secret", "token", "aadhar_no", "aadhaar")}
    }
    app.logger.info("SECURITY_AUDIT %s", json.dumps(payload, default=str))

# CORS Configuration with explicit origins (No wildcard allowed)
cors_env = os.getenv("CORS_ORIGINS", "http://localhost:5000,http://127.0.0.1:5000,http://localhost:5500,http://127.0.0.1:5500,http://localhost:8080,http://127.0.0.1:8080,http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173")
ALLOWED_CORS_ORIGINS = [orig.strip() for orig in cors_env.split(",") if orig.strip()]
ALLOWED_ORIGIN_SET = set(ALLOWED_CORS_ORIGINS)

LAN_ORIGIN_REGEX = re.compile(r"^https?://(localhost|127\.0\.0\.1|10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(1[6-9]|2\d|3[0-1])\.\d{1,3}\.\d{1,3})(:\d+)?$")

_cors_origins = ALLOWED_CORS_ORIGINS + ([LAN_ORIGIN_REGEX] if FLASK_DEBUG else [])

CORS(
    app,
    origins=_cors_origins,
    supports_credentials=True,
    methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
    allow_headers=["Content-Type", "Authorization", "X-Requested-With", "X-User-Id", "X-Author-Id"]
)

# Rate Limiter setup
limiter = Limiter(
    key_func=get_remote_address,
    app=app,
    default_limits=[],
    enabled=os.getenv("RATELIMIT_ENABLED", "true").lower() in ["true", "1", "yes"],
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

# ==============================
# MILK ANALYZER CONFIG & CONSTANTS
# ==============================
ANALYZER_READING_TTL_SECONDS = int(os.getenv("ANALYZER_READING_TTL_SECONDS", "90"))
ANALYZER_SIMULATOR = os.getenv("ANALYZER_SIMULATOR", "false").lower() in ["true", "1", "yes"]

ALLOWED_BAUD_RATES = {1200, 2400, 4800, 9600, 19200, 38400, 57600, 115200}
ALLOWED_DATA_BITS = {7, 8}
ALLOWED_PARITIES = {"none", "even", "odd"}
ALLOWED_STOP_BITS = {1, 2}
ALLOWED_FLOW_CONTROLS = {"none", "hardware"}
ALLOWED_LINE_ENDINGS = {"LF", "CRLF", "CR"}
ALLOWED_ANALYZER_GROUPS = {
    "fat", "snf", "clr", "density", "protein", "lactose", "added_water", "temperature", "quantity"
}
ANALYZER_VALUE_RANGES = {
    "fat": (0.0, 15.0),
    "snf": (0.0, 15.0),
    "clr": (0.0, 50.0),
    "temperature": (0.0, 60.0),
    "added_water": (0.0, 100.0),
    "quantity": (0.0, 1000.0),
    "density": (0.9, 1.2),
    "protein": (0.0, 10.0),
    "lactose": (0.0, 10.0)
}

_REDOS_NESTED_QUANTIFIER = re.compile(r"\((?:[^()\\]|\\.)*[+*](?:[^()\\]|\\.)*\)\s*(?:[+*]|\{\d+,)")

try:
    import regex as _safe_regex_lib
except ImportError:
    _safe_regex_lib = None

def compile_analyzer_regex(pattern_str):
    if _safe_regex_lib is not None:
        return _safe_regex_lib.compile(pattern_str)
    return re.compile(pattern_str)

def safe_regex_search(compiled, text, timeout=0.05):
    if _safe_regex_lib is not None:
        try:
            return compiled.search(text, timeout=timeout)
        except TimeoutError:
            return None
    return compiled.search(text)

def validate_analyzer_pattern(pattern_str):
    if not pattern_str or len(pattern_str) > 300:
        return False, "Pattern must be between 1 and 300 characters", None
    if _REDOS_NESTED_QUANTIFIER.search(pattern_str):
        return False, "Unsafe regex pattern rejected (nested quantifiers may cause catastrophic backtracking)", None
    try:
        compiled = compile_analyzer_regex(pattern_str)
    except Exception as e:
        return False, f"Invalid regex pattern: {str(e)}", None

    groups = set(compiled.groupindex.keys())
    if not groups:
        return False, "Pattern must include at least one named capture group (e.g. (?P<fat>...))", None

    invalid = groups - ALLOWED_ANALYZER_GROUPS
    if invalid:
        return False, f"Invalid group name(s): {', '.join(sorted(invalid))}. Allowed groups: {', '.join(sorted(ALLOWED_ANALYZER_GROUPS))}", None

    return True, "", compiled

# Lockout storage: Keyed on IP + Credential (prevents credential-targeted DoS)
# Uses Redis storage if configured; falls back to in-memory dictionary.
_failed_login_attempts = {}
_redis_client = None
_redis_url = os.getenv("REDIS_URL") or os.getenv("RATELIMIT_STORAGE_URI", "")
if _redis_url.startswith("redis://"):
    try:
        import redis
        _redis_client = redis.from_url(_redis_url)
    except Exception as e:
        app.logger.warning("Redis not available for lockout storage: %s", e)

def get_lockout_key(credential, ip=None):
    if not credential:
        return None
    if ip is None:
        try:
            ip = get_remote_address()
        except Exception:
            ip = "127.0.0.1"
    clean_ip = str(ip or "127.0.0.1").strip()
    norm = "".join(ch for ch in str(credential) if ch.isalnum() or ch in "@._-").lower()
    if not norm:
        return None
    return f"lockout:{clean_ip}:{norm}"

def _get_global_lockout_key(credential):
    if not credential:
        return None
    norm = "".join(ch for ch in str(credential) if ch.isalnum() or ch in "@._-").lower()
    return f"lockout_global:{norm}" if norm else None

def record_failed_login(phone, ip=None):
    key = get_lockout_key(phone, ip)
    gkey = _get_global_lockout_key(phone)
    if not key:
        return
    now = time.time()
    if _redis_client:
        try:
            pipe = _redis_client.pipeline()
            pipe.rpush(key, str(now))
            pipe.expire(key, 900)
            if gkey:
                pipe.rpush(gkey, str(now))
                pipe.expire(gkey, 900)
            pipe.execute()
            return
        except Exception as e:
            app.logger.warning("Redis record_failed_login error: %s", e)
    attempts = [t for t in _failed_login_attempts.get(key, []) if now - t < 900]
    attempts.append(now)
    _failed_login_attempts[key] = attempts
    if gkey:
        g_attempts = [t for t in _failed_login_attempts.get(gkey, []) if now - t < 900]
        g_attempts.append(now)
        _failed_login_attempts[gkey] = g_attempts

def is_phone_locked_out(phone, ip=None):
    key = get_lockout_key(phone, ip)
    gkey = _get_global_lockout_key(phone)
    if not key:
        return False
    now = time.time()
    if _redis_client:
        try:
            items = _redis_client.lrange(key, 0, -1)
            valid = [float(t) for t in items if now - float(t) < 900]
            if len(valid) >= 5:
                return True
            if gkey:
                g_items = _redis_client.lrange(gkey, 0, -1)
                g_valid = [float(t) for t in g_items if now - float(t) < 900]
                if len(g_valid) >= 20:
                    return True
            return False
        except Exception as e:
            app.logger.warning("Redis is_phone_locked_out error: %s", e)
    attempts = [t for t in _failed_login_attempts.get(key, []) if now - t < 900]
    _failed_login_attempts[key] = attempts
    if len(attempts) >= 5:
        return True
    if gkey:
        g_attempts = [t for t in _failed_login_attempts.get(gkey, []) if now - t < 900]
        _failed_login_attempts[gkey] = g_attempts
        if len(g_attempts) >= 20:
            return True
    return False

def clear_failed_logins(phone, ip=None):
    key = get_lockout_key(phone, ip)
    if not key:
        return
    if _redis_client:
        try:
            _redis_client.delete(key)
        except Exception as e:
            app.logger.warning("Redis clear_failed_logins error: %s", e)
    if key in _failed_login_attempts:
        del _failed_login_attempts[key]

# CSRF protection: Origin verification against ALLOWED_ORIGIN_SET and X-Requested-With fallback
@app.before_request
def csrf_protect():
    if request.method in ["POST", "PUT", "DELETE", "PATCH"]:
        origin = request.headers.get("Origin")
        if origin:
            clean_origin = origin.rstrip("/")
            req_host = request.host_url.rstrip("/")
            is_local_dev = FLASK_DEBUG and (
                clean_origin.startswith("http://localhost:") or
                clean_origin.startswith("http://127.0.0.1:")
            )
            is_lan = FLASK_DEBUG and bool(LAN_ORIGIN_REGEX.match(clean_origin))
            if clean_origin not in ALLOWED_ORIGIN_SET and clean_origin != req_host and not is_local_dev and not is_lan:
                app.logger.warning("CSRF rejected origin: %s, req_host: %s", clean_origin, req_host)
                return jsonify({"error": "Forbidden: Cross-site request rejected"}), 403
        else:
            x_requested_with = request.headers.get("X-Requested-With")
            if not app.testing and not FLASK_DEBUG:
                if not x_requested_with or x_requested_with.lower() != "xmlhttprequest":
                    return jsonify({"error": "Forbidden: Missing CSRF protection header"}), 403

# Response security headers
@app.after_request
def add_security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    _connect_src = "connect-src 'self' http: https: ws: wss:; " if FLASK_DEBUG else "connect-src 'self' https: wss:; "
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://cdnjs.cloudflare.com https://unpkg.com; "
        "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://cdnjs.cloudflare.com https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com https://cdnjs.cloudflare.com data:; "
        "img-src 'self' data: blob:; "
        + _connect_src +
        "frame-ancestors 'none'; "
        "object-src 'none'; "
        "base-uri 'self';"
    )
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if request.path.startswith("/api/") or response.mimetype == "application/json":
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    if SESSION_COOKIE_SECURE:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response

# Global Error Handlers (No raw MySQL or internal stack trace leaks)
@app.errorhandler(500)
def handle_500(err):
    app.logger.error("Internal Server Error (500): %s\n%s", str(err), traceback.format_exc())
    return jsonify({"error": "Something went wrong"}), 500

@app.errorhandler(Exception)
def handle_unhandled_exception(err):
    from werkzeug.exceptions import HTTPException
    if isinstance(err, HTTPException):
        return err
    app.logger.error("Unhandled Exception: %s\n%s", str(err), traceback.format_exc())
    return jsonify({"error": "Something went wrong"}), 500

# ==============================
# SECURITY HELPERS & ENCRYPTION
# ==============================
def mask(v, keep=4):
    """
    Mask sensitive strings keeping last `keep` characters.
    Handles None, empty, or short strings safely.
    """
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
    return bool(re.match(r"^\d{12}$", s))

def validate_ifsc(val):
    s = str(val).strip().upper()
    return bool(IFSC_REGEX.match(s))

def validate_bank_account(val):
    s = str(val).strip()
    return bool(re.match(r"^\d{9,18}$", s))

COMMON_WEAK_PASSWORDS = {
    "password", "password123", "12345678", "123456789", "1234567890",
    "qwertyui", "adminadmin", "milkhub123", "welcome1", "pass1234"
}

def validate_password_security(password, is_admin=False):
    if not password or not isinstance(password, str):
        return False, "Password is required."
    if len(password) > 128:
        return False, "Password cannot exceed 128 characters."
    min_len = 10 if is_admin else 8
    if len(password) < min_len:
        return False, f"Password must be at least {min_len} characters long."
    if password.strip().lower() in COMMON_WEAK_PASSWORDS:
        return False, "Password is too common. Please choose a stronger password."
    return True, ""

def verify_and_upgrade(cur, table, row_id_col, row_id, stored, supplied, con=None):
    """
    Verify password and lazily upgrade legacy plaintext passwords to secure hashes.
    1. If stored starts with 'scrypt:' or 'pbkdf2:', uses check_password_hash.
    2. Otherwise legacy plain-text: compare with hmac.compare_digest on UTF-8 bytes.
       On success, rewrites row with generate_password_hash and commits.
    Uses row_id_col ('id', 'user_id', or 'author_id') to prevent cross-tenant password overwrites.
    """
    if not stored or not supplied:
        return False
        
    if stored.startswith("scrypt:") or stored.startswith("pbkdf2:"):
        return check_password_hash(stored, supplied)
        
    stored_bytes = stored.encode("utf-8")
    supplied_bytes = supplied.encode("utf-8")
    if hmac.compare_digest(stored_bytes, supplied_bytes):
        try:
            new_hash = generate_password_hash(supplied)
            allowed_cols = {"id", "user_id", "author_id"}
            col = row_id_col if row_id_col in allowed_cols else ("id" if table == "users" else "author_id")
            if table == "users":
                cur.execute(f"UPDATE users SET password = %s WHERE {col} = %s", (new_hash, row_id))
            elif table == "authors":
                cur.execute(f"UPDATE authors SET password = %s WHERE {col} = %s", (new_hash, row_id))
            else:
                raise ValueError("Unauthorized table for password upgrade")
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
            
            if not role or (not author_id and not user_id):
                return jsonify({"success": False, "error": "Unauthorized: Active login session required"}), 401
            
            if required_role == "admin":
                if role not in ("admin", "author") or not author_id:
                    app.logger.warning("role_required('admin') 403: role=%s, author_id=%s, user_id=%s", role, author_id, user_id)
                    return jsonify({"success": False, "error": "Forbidden: Admin access required"}), 403
            elif required_role == "farmer":
                if role in ("farmer", "user"):
                    if not user_id:
                        app.logger.warning("role_required('farmer') 403: role=%s, user_id=%s", role, user_id)
                        return jsonify({"success": False, "error": "Forbidden: Farmer access required"}), 403
                elif role in ("admin", "author"):
                    if not author_id:
                        app.logger.warning("role_required('farmer') 403: role=%s, author_id=%s", role, author_id)
                        return jsonify({"success": False, "error": "Forbidden: Admin access required"}), 403
                else:
                    app.logger.warning("role_required('farmer') 403: role=%s, author_id=%s, user_id=%s", role, author_id, user_id)
                    return jsonify({"success": False, "error": "Forbidden: Farmer access required"}), 403
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def get_admin_tenant_id(author_id=None):
    sess_aid = session.get("author_id")
    if not sess_aid:
        return None, (jsonify(success=False, error="Unauthorized: Active session required"), 401)
    if author_id is not None and str(author_id).strip() != "" and str(author_id).strip().lower() != str(sess_aid).lower():
        return None, (jsonify(success=False, error="Forbidden: Cross-tenant access not permitted"), 403)
    return sess_aid, None

def get_tenant_and_farmer(user_id=None, author_id=None):
    role = str(session.get("role") or "").lower()
    sess_aid = session.get("author_id")
    sess_uid = session.get("user_id")

    if not role or (not sess_aid and not sess_uid):
        return None, None, (jsonify(success=False, error="Unauthorized: Active login session required"), 401)

    if role in ("farmer", "user"):
        return sess_uid, sess_aid, None

    if role in ("admin", "author"):
        if not sess_aid:
            return None, None, (jsonify(success=False, error="Forbidden: Admin access required"), 403)
        if author_id is not None and str(author_id).strip() != "" and str(author_id).strip().lower() != str(sess_aid).lower():
            return None, None, (jsonify(success=False, error="Forbidden: Cross-tenant access not permitted"), 403)
        target_uid = user_id if (user_id is not None and str(user_id).strip() != "") else None
        return target_uid, sess_aid, None

    return None, None, (jsonify(success=False, error="Forbidden: Access denied"), 403)

def get_db_connection():
    if not FLASK_DEBUG and not app.debug:
        if not os.environ.get("DB_PASSWORD") and not os.environ.get("DATABASE_URL") and not os.environ.get("MYSQL_URL"):
            raise RuntimeError("DB_PASSWORD environment variable must be set in production mode")
    return get_db()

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


# Auto-migrate database on launch if configured (or in production)
if os.getenv("AUTO_MIGRATE", "false").lower() in ["true", "1", "yes"]:
    try:
        from migrate_db import run_migration
        print("[AUTO-MIGRATE] Running consolidated database migrations...")
        run_migration()
    except Exception as e:
        print(f"[AUTO-MIGRATE NOTICE] Migration check error: {e}")

# ==============================
# DATABASE CONNECTION
# ==============================
def get_db():
    from db_pool import get_primary_connection
    return get_primary_connection(flask_debug=FLASK_DEBUG or app.debug)

@app.route("/")
def home():
    # If static frontend folder is present, serve index.html for unified deployment
    for f_dir in [
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend")),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "frontend")),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "static"))
    ]:
        index_file = os.path.join(f_dir, "index.html")
        if os.path.exists(index_file):
            return send_from_directory(f_dir, "index.html")
    return jsonify({"status": "online", "service": "Milk Hub Backend API"})

@app.route("/favicon.ico")
def favicon():
    return ("", 204)

@app.route("/health")
def health():
    db_status = "disconnected"
    try:
        con = get_db()
        cur = con.cursor()
        cur.execute("SELECT 1")
        cur.fetchone()
        cur.close()
        con.close()
        db_status = "connected"
    except Exception as e:
        app.logger.error("Health check DB error: %s", str(e))
        db_status = "unavailable"

    is_healthy = (db_status == "connected")
    try:
        from db_pool import check_secondary_db_health
        secondary_status = check_secondary_db_health()
    except Exception:
        secondary_status = "unavailable"
    return jsonify({
        "status": "healthy" if is_healthy else "degraded",
        "service": "Milk Hub Backend API",
        "database": db_status,
        "secondary_database": secondary_status
    }), (200 if is_healthy else 503)


# ==============================
# HELPERS
# ==============================
def clean_user_id(val):
    """
    Fix Excel numeric IDs like 721024149001.0 and spaces.
    Always return string.
    """
    if val is None:
        return ""
    s = str(val).strip()

    # if excel read as float-like "12345.0"
    if s.endswith(".0"):
        s = s[:-2]

    return s.strip()


def clean_str(val):
    return "" if val is None else str(val).strip()


def clean_float(val, default=0.0):
    try:
        if pd.isna(val):
            return default
        return float(val)
    except Exception:
        return default


# ==============================
# USER LOGIN
# ==============================
@app.route("/user_login", methods=["POST"])
@limiter.limit("5 per minute; 30 per hour")
def user_login():
    data = request.json or {}
    user_input = (data.get("user_id") or "").strip()
    password = data.get("password") or ""
    req_author_id = clean_str(data.get("author_id"))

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
        cur.execute("""
            SELECT id, user_id, user_name, author_id, password
            FROM users
            WHERE phone=%s OR user_id=%s OR login_id=%s
        """, (user_input, user_input, user_input))
        candidates = cur.fetchall()

        if not candidates:
            record_failed_login(user_input)
            return jsonify(success=False, message="Invalid phone or password"), 401

        if req_author_id:
            candidates = [c for c in candidates if str(c.get("author_id")) == str(req_author_id)]
            if not candidates:
                record_failed_login(user_input)
                return jsonify(success=False, message="Invalid phone or password for specified center"), 401

        matching_users = []
        for cand in candidates:
            if verify_and_upgrade(cur, "users", "id", cand["id"], cand["password"], password, con):
                matching_users.append(cand)

        if not matching_users:
            record_failed_login(user_input)
            return jsonify(success=False, message="Invalid phone or password"), 401

        if len(matching_users) > 1:
            return jsonify(
                success=False,
                message="Multiple accounts match these credentials. Please specify your center or dairy ID.",
                require_center=True,
                centers=[{"author_id": u["author_id"], "user_id": u["user_id"], "user_name": u["user_name"]} for u in matching_users]
            ), 409

        user = matching_users[0]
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
    req_author_id = clean_str(data.get("author_id"))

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
        # Check users table first (match phone, user_id, or login_id)
        cur.execute("""
            SELECT id, user_id, user_name, author_id, password
            FROM users
            WHERE phone=%s OR user_id=%s OR login_id=%s
        """, (credential, credential, credential))
        user_candidates = cur.fetchall()

        if req_author_id and user_candidates:
            user_candidates = [c for c in user_candidates if str(c.get("author_id")) == str(req_author_id)]

        matching_users = []
        for cand in user_candidates:
            if verify_and_upgrade(cur, "users", "id", cand["id"], cand["password"], password, con):
                matching_users.append(cand)

        if len(matching_users) == 1:
            user = matching_users[0]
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
        elif len(matching_users) > 1:
            return jsonify(
                success=False,
                message="Multiple farmer accounts match these credentials. Please specify your center or dairy ID.",
                require_center=True,
                centers=[{"author_id": u["author_id"], "user_id": u["user_id"], "user_name": u["user_name"]} for u in matching_users]
            ), 409

        # Check authors table (login by email, phone, or name)
        cur.execute("""
            SELECT author_id, author_name, email, phone, password
            FROM authors
            WHERE (email=%s OR phone=%s OR author_name=%s)
        """, (credential, credential, credential))
        author_candidates = cur.fetchall()

        matching_authors = []
        for cand in author_candidates:
            if verify_and_upgrade(cur, "authors", "author_id", cand["author_id"], cand["password"], password, con):
                matching_authors.append(cand)

        if len(matching_authors) == 1:
            author = matching_authors[0]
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
        elif len(matching_authors) > 1:
            return jsonify(
                success=False,
                message="Multiple dairy center accounts match this name. Please log in using your registered email or phone.",
                require_unique=True
            ), 409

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
        cur.execute("""
            SELECT author_id, author_name, email, phone, password
            FROM authors
            WHERE (email=%s OR phone=%s OR author_name=%s)
        """, (author_input, author_input, author_input))
        candidates = cur.fetchall()

        if not candidates:
            record_failed_login(author_input)
            return jsonify(success=False, message="Invalid phone or password"), 401

        matching_authors = []
        for cand in candidates:
            if verify_and_upgrade(cur, "authors", "author_id", cand["author_id"], cand["password"], password, con):
                matching_authors.append(cand)

        if not matching_authors:
            record_failed_login(author_input)
            return jsonify(success=False, message="Invalid phone or password"), 401

        if len(matching_authors) > 1:
            return jsonify(
                success=False,
                message="Multiple centers match this name. Please log in using your registered email or phone number.",
                require_unique=True
            ), 409

        author = matching_authors[0]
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
@app.route("/author_signup", methods=["GET", "POST"])
@limiter.limit("3 per hour", methods=["POST"])
def author_signup():
    if request.method == "GET":
        return jsonify(success=True, message="Author signup form"), 200
    data = request.json or {}

    author_name = clean_str(data.get("author_name"))
    milk_center_name = clean_str(data.get("milk_center_name"))
    author_id = uuid.uuid4().hex[:8].upper()
    email = clean_str(data.get("email"))
    phone = clean_str(data.get("phone"))
    password = data.get("password") or ""

    if not all([author_name, email, phone, password]):
        return jsonify(success=False, message="All fields required"), 400

    if not data.get("terms_accepted"):
        return jsonify(success=False, message="You must agree to the Terms & Conditions and acknowledge the Privacy Policy to create an account."), 400

    terms_version = clean_str(data.get("terms_version") or "1.0")[:32]
    privacy_version = clean_str(data.get("privacy_version") or "1.0")[:32]
    marketing_consent = bool(data.get("marketing_consent", False))

    is_valid, msg = validate_password_security(password, is_admin=True)
    if not is_valid:
        return jsonify(success=False, message=msg), 400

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
        cur2.execute("""
            INSERT INTO authors (author_name, milk_center_name, author_id, email, phone, password)
            VALUES (%s,%s,%s,%s,%s,%s)
        """, (author_name, milk_center_name, author_id, email, phone, hashed_pw))

        ensure_legal_tables(cur2)
        record_acceptance_in_tx(cur2, author_id, "admin", author_id, "terms", terms_version, request.remote_addr)
        record_acceptance_in_tx(cur2, author_id, "admin", author_id, "privacy", privacy_version, request.remote_addr)
        if marketing_consent:
            cur2.execute("""
                INSERT INTO privacy_consents (user_id, user_role, centre_id, consent_type, purpose, policy_version, consent_status)
                VALUES (%s, 'admin', %s, 'product_updates', 'Optional product announcements and feature updates', %s, 'GRANTED')
            """, (author_id, author_id, privacy_version))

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

    role = session.get("role")
    is_admin_user = (role in ("admin", "author"))
    is_valid, msg = validate_password_security(new_password, is_admin=is_admin_user)
    if not is_valid:
        return jsonify(success=False, message=msg), 400

    if current_password == new_password:
        return jsonify(success=False, message="New password must be different from current password"), 400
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
            cur.execute("SELECT id, password FROM users WHERE user_id=%s AND author_id=%s", (user_id, author_id))
            row = cur.fetchone()
            if not row or not verify_and_upgrade(cur, "users", "id", row["id"], row["password"], current_password, con):
                return jsonify(success=False, message="Invalid current password"), 401
            hashed = generate_password_hash(new_password)
            cur.execute("UPDATE users SET password=%s WHERE id=%s", (hashed, row["id"]))
            con.commit()
            return jsonify(success=True, message="Password changed successfully")
    finally:
        cur.close()
        con.close()


@app.route("/api/check_password_strength", methods=["POST"])
@limiter.limit("30 per minute")
def api_check_password_strength():
    data = request.json or {}
    password = data.get("password") or ""
    is_admin = bool(data.get("is_admin", False))
    is_valid, msg = validate_password_security(password, is_admin=is_admin)
    return jsonify(valid=is_valid, message=msg)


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
    admin_password = data.get("password") or data.get("admin_password") or ""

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
        cur.execute("""
            SELECT user_id, user_name, aadhar_no, aadhar_enc, aadhar_last4,
                   bank_account_no, ifsc_code, bank_name
            FROM users
            WHERE user_id=%s AND author_id=%s
        """, (user_id, author_id))
        user = cur.fetchone()
        if not user:
            return jsonify(success=False, message="Farmer not found"), 404

        full_aadhaar = decrypt_aadhaar(user.get("aadhar_enc"), fallback=user.get("aadhar_no")) or ""

        # Log reveal action
        ip = get_remote_address()
        cur.execute("""
            INSERT INTO kyc_reveal_log (author_id, user_id, ip)
            VALUES (%s, %s, %s)
        """, (author_id, user_id, ip))
        con.commit()

        kyc_data = {
            "aadhar_no": full_aadhaar,
            "bank_account_no": user.get("bank_account_no") or "",
            "ifsc_code": user.get("ifsc_code") or "",
            "bank_name": user.get("bank_name") or ""
        }
        return jsonify(
            success=True,
            data=kyc_data,
            **kyc_data
        )
    finally:
        cur.close()
        con.close()


# ==============================
# ADD USER (AUTHOR)
# ==============================
@app.route("/add_user", methods=["POST"])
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

    is_valid, msg = validate_password_security(password)
    if not is_valid:
        return jsonify(success=False, message=msg), 400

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
        cur.execute("""
            SELECT user_id FROM users
            WHERE author_id=%s AND user_id=%s
        """, (author_id, user_id))

        if cur.fetchone():
            return jsonify(success=False, message="User already exists"), 409

        cur.execute("""
            INSERT INTO users (user_id, login_id, user_name, phone, password, author_id,
                               aadhar_no, aadhar_enc, aadhar_last4, bank_account_no, ifsc_code, bank_name, rfid_tag)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (user_id, login_id, name, phone, hashed_pw, author_id,
              None, aadhar_enc, aadhar_last4, bank_account_no, ifsc_code, bank_name, data.get("rfid_tag")))

        con.commit()
        return jsonify(success=True, message="User added successfully")
    finally:
        cur.close()
        con.close()


# ==============================
# GET USERS BY AUTHOR
# ==============================
@app.route("/get_users/<author_id>")
@app.route("/get_users_by_author/<author_id>")
@role_required("admin")
def get_users_by_author(author_id):
    aid, err = get_admin_tenant_id(author_id)
    if err:
        return err
    logged_aid = aid
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("""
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
        """, (logged_aid,))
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
            cur.execute("""
                SELECT user_id, user_name, phone, profile_photo,
                       aadhar_no, aadhar_enc, aadhar_last4, bank_account_no, ifsc_code, bank_name, rfid_tag
                FROM users
                WHERE user_id=%s AND author_id=%s
            """, (user_id, logged_aid))
        else:
            cur.execute("""
                SELECT user_id, user_name, phone, profile_photo,
                       aadhar_no, aadhar_enc, aadhar_last4, bank_account_no, ifsc_code, bank_name, rfid_tag
                FROM users
                WHERE user_id=%s AND author_id=%s
            """, (logged_uid, logged_aid))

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
@app.route("/get_milk_records", methods=["GET"])
@app.route("/get_milk_records/<user_id>", methods=["GET"])
@app.route("/get-milk_records/<user_id>", methods=["GET"])
@login_required
def get_milk_records(user_id=None):
    role = session.get("role")
    logged_uid = session.get("user_id")
    logged_aid = session.get("author_id")

    if role in ("farmer", "user"):
        if user_id and str(user_id) != str(logged_uid):
            return jsonify(success=False, error="Forbidden: You cannot access another farmer's records"), 403
        target_uid = logged_uid
        target_aid = logged_aid
        con = get_db()
        cur = con.cursor(dictionary=True)
        try:
            cur.execute("""
                SELECT id, user_id, user_name, date, shift, milk_type,
                       quantity, clr, fat, snf, per_litre, total_amount,
                       adulteration_urea, adulteration_starch, adulteration_detergent, adulteration_water,
                       payment_status, payment_utr
                FROM milk_records
                WHERE user_id=%s AND author_id=%s
                ORDER BY date DESC
            """, (target_uid, target_aid))
            return jsonify(success=True, data=cur.fetchall())
        finally:
            cur.close()
            con.close()
    else:
        target_aid = logged_aid
        con = get_db()
        cur = con.cursor(dictionary=True)
        try:
            if user_id:
                cur.execute("""
                    SELECT id, user_id, user_name, date, shift, milk_type,
                           quantity, clr, fat, snf, per_litre, total_amount,
                           adulteration_urea, adulteration_starch, adulteration_detergent, adulteration_water,
                           payment_status, payment_utr
                    FROM milk_records
                    WHERE user_id=%s AND author_id=%s
                    ORDER BY date DESC
                """, (clean_user_id(user_id), target_aid))
            else:
                cur.execute("""
                    SELECT id, user_id, user_name, date, shift, milk_type,
                           quantity, clr, fat, snf, per_litre, total_amount,
                           adulteration_urea, adulteration_starch, adulteration_detergent, adulteration_water,
                           payment_status, payment_utr
                    FROM milk_records
                    WHERE author_id=%s
                    ORDER BY date DESC LIMIT 500
                """, (target_aid,))
            return jsonify(success=True, data=cur.fetchall())
        finally:
            cur.close()
            con.close()



# ============================================================
# ✅ GET FEED DETAILS (FIXED)
#  - Added underscore route
#  - Kept your hyphen route also
# ============================================================

@app.route("/get_feed_details/<user_id>")
@login_required
def get_feed_details(user_id):
    user_id = clean_user_id(user_id)
    role = session.get("role")
    logged_uid = session.get("user_id")
    logged_aid = session.get("author_id")

    if role in ("farmer", "user"):
        if str(user_id) != str(logged_uid):
            return jsonify(success=False, error="Forbidden: You cannot access another farmer's records"), 403
        author_id = logged_aid
    else:
        author_id = logged_aid

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT
                f.user_id,
                u.user_name,
                f.date,
                f.feed_type,
                f.quantity,
                f.amount
            FROM feed_details f
            JOIN users u ON f.user_id = u.user_id AND f.author_id = u.author_id
            WHERE f.user_id = %s AND f.author_id = %s
            ORDER BY f.date DESC
        """, (user_id, author_id))
        return jsonify(success=True, data=cur.fetchall())
    finally:
        cur.close()
        con.close()



# ==============================
# UPLOAD FEED EXCEL (FIXED user_id cleaning)
# ==============================
@app.route("/upload_feed_excel", methods=["POST"])
@role_required("admin")
def upload_feed_excel():
    # 1️⃣ Check file
    if "file" not in request.files:
        return jsonify(success=False, message="No file uploaded"), 400

    # 2️⃣ Get logged-in author_id strictly from session
    logged_author_id = session.get("author_id")

    # 3️⃣ Validate & Read Excel
    valid, err_msg = validate_excel_upload(request.files["file"])
    if not valid:
        return jsonify(success=False, message=err_msg), 400

    try:
        df = pd.read_excel(request.files["file"])
    except Exception:
        return jsonify(success=False, message="Invalid Excel file"), 400

    # 4️⃣ CLEAN COLUMN NAMES (IMPORTANT)
    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
        .str.replace(" ", "_")
    )

    # 5️⃣ REQUIRED COLUMNS (NOW MATCHES MILK STYLE)
    required = {
        "author_id", "user_id", "user_name",
        "date", "feed_type", "quantity", "amount"
    }

    if not required.issubset(df.columns):
        return jsonify(
            success=False,
            message=f"Invalid Excel format. Found columns: {list(df.columns)}"
        ), 400

    con = get_db()
    cur = con.cursor()
    inserted = 0

    try:
        inserted_notifs = []
        for _, r in df.iterrows():
            # 6️⃣ Only logged-in author's rows
            if str(r["author_id"]).strip() != logged_author_id:
                continue

            row_uid = str(r["user_id"]).strip()
            row_date = pd.to_datetime(r["date"]).date()
            row_feed_type = str(r["feed_type"]).strip()
            row_qty = float(r["quantity"])
            row_amt = float(r["amount"])

            cur.execute("""
                INSERT INTO feed_details
                (author_id, user_id, date, feed_type, quantity, amount)
                VALUES (%s,%s,%s,%s,%s,%s)
            """, (
                logged_author_id,
                row_uid,
                row_date,
                row_feed_type,
                row_qty,
                row_amt
            ))
            inserted += 1
            inserted_notifs.append((row_uid, row_date, row_feed_type, row_qty, row_amt))

        con.commit()
        for row_uid, row_date, row_feed_type, row_qty, row_amt in inserted_notifs:
            notify(
                logged_author_id,
                row_uid,
                "feed",
                "Feed Entry Recorded",
                f"{row_feed_type} × {row_qty:g} on {_format_dmy_str(row_date)}. Amount: ₹{row_amt:,.2f}.",
                link="feedSection"
            )
        return jsonify(
            success=True,
            message=f"Feed uploaded successfully. Inserted {inserted} rows for {logged_author_id}"
        )

    except Exception as e:
        con.rollback()
        app.logger.error("Feed upload error: %s", str(e))
        return jsonify(success=False, message="Invalid or malformed Excel file. Please check columns and format."), 400

    finally:
        cur.close()
        con.close()

# ==============================
# FEED MANUAL UPLOAD
# ==============================
@app.route("/feed_manual_upload", methods=["POST"])
@role_required("admin")
def feed_manual_upload():
    data = request.json or {}

    aid, err = get_admin_tenant_id(data.get("author_id"))
    if err:
        return err
    author_id = aid
    user_id = clean_user_id(data.get("user_id"))
    feed_type = clean_str(data.get("feed_type"))
    input_date = data.get("date")
    quantity = clean_float(data.get("quantity"))
    amount = clean_float(data.get("amount"))

    if not all([author_id, user_id, quantity, input_date, amount, feed_type]):
        return jsonify(success=False, message="Missing required fields"), 400

    if quantity is None or quantity <= 0:
        return jsonify(success=False, message="Quantity must be greater than zero"), 400
    if amount is None or amount <= 0:
        return jsonify(success=False, message="Amount must be greater than zero"), 400

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        # Fetch user name to verify user exists and belongs to author
        cur.execute("SELECT user_name FROM users WHERE user_id=%s AND author_id=%s", (user_id, author_id))
        user = cur.fetchone()

        if not user:
            return jsonify(success=False, message=f"User {user_id} not found under your author account"), 404

        user_name = user["user_name"]
        
        from datetime import datetime, date
        # Parse the input date
        try:
            today = datetime.strptime(input_date, "%Y-%m-%d").date()
        except:
            today = date.today()

        cur.execute("""
            INSERT INTO feed_details
            (author_id, user_id, date, feed_type, quantity, amount)
            VALUES (%s,%s,%s,%s,%s,%s)
        """, (author_id, user_id, today, feed_type, quantity, amount))

        con.commit()

        notify(
            author_id,
            user_id,
            "feed",
            "Feed Entry Recorded",
            f"{feed_type} × {quantity:g} on {_format_dmy_str(today)}. Amount: ₹{amount:,.2f}.",
            link="feedSection"
        )

        now_time = datetime.now().strftime("%I:%M %p")
        
        return jsonify(
            success=True, 
            message=f"Feed record saved for {user_name}",
            data={
                "time": now_time,
                "user_id": user_id,
                "user_name": user_name,
                "feed_type": feed_type,
                "quantity": quantity,
                "amount": amount
            }
        )

    except Exception as e:
        con.rollback()
        app.logger.error("Database error: %s", str(e))
        return jsonify(success=False, message="Something went wrong"), 500

    finally:
        cur.close()
        con.close()


# ==============================
# SMS / WHATSAPP DISPATCH HELPER
# ==============================
def send_milk_sms(phone, msg_text):
    account_sid = os.environ.get("TWILIO_ACCOUNT_SID")
    auth_token = os.environ.get("TWILIO_AUTH_TOKEN")
    from_number = os.environ.get("TWILIO_PHONE_NUMBER")
    
    print(f"\n--- [SMS DISPATCH MOCK LOG] ---")
    print(f"To: {phone}")
    print(f"Message: {msg_text}")
    print(f"--------------------------------\n")
    
    if account_sid and auth_token and from_number:
        try:
            from twilio.rest import Client
            client = Client(account_sid, auth_token)
            message = client.messages.create(
                body=msg_text,
                from_=from_number,
                to=phone
            )
            print(f"[TWILIO SUCCESS] SID: {message.sid}")
            return True
        except Exception as e:
            print(f"[TWILIO ERROR] Dispatch failed: {e}")
            return False
    else:
        print("[SMS INFO] Twilio env vars (TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_PHONE_NUMBER) not fully set. Mock dispatch successful.")
        return True


# ==============================
# AMCU DIRECT UPLOAD
# ==============================
from datetime import date

@app.route("/amcu_upload", methods=["POST"])
@role_required("admin")
def amcu_upload():
    data = request.json or {}

    aid, err = get_admin_tenant_id(data.get("author_id"))
    if err:
        return err
    author_id = aid
    user_id = clean_user_id(data.get("user_id"))
    shift = clean_str(data.get("shift"))
    input_date = data.get("date")
    quantity = clean_float(data.get("quantity"))
    clr = clean_float(data.get("clr"), None) if data.get("clr") not in (None, "") else None
    fat = clean_float(data.get("fat"), None) if data.get("fat") not in (None, "") else None
    snf = clean_float(data.get("snf"), None) if data.get("snf") not in (None, "") else None
    per_litre = clean_float(data.get("per_litre"), None)
    total_amount = clean_float(data.get("total_amount"), None)
    milk_type = clean_str(data.get("milk_type") or "Cow")
    adulteration_urea = clean_str(data.get("adulteration_urea") or "Negative")
    adulteration_starch = clean_str(data.get("adulteration_starch") or "Negative")
    adulteration_detergent = clean_str(data.get("adulteration_detergent") or "Negative")
    adulteration_water = clean_float(data.get("adulteration_water") or 0.0)

    analyzer_reading_id = data.get("analyzer_reading_id")
    override = bool(data.get("override", False))
    override_reason = clean_str(data.get("override_reason"))

    if not all([author_id, user_id, quantity, input_date]):
        return jsonify(success=False, message="Missing required fields: author_id, user_id, quantity, or date"), 400

    if quantity is None or quantity <= 0:
        return jsonify(success=False, message="Quantity must be greater than zero"), 400
    if per_litre is not None and per_litre < 0:
        return jsonify(success=False, message="Rate per litre cannot be negative"), 400
    if fat is not None and (fat < 0 or fat > 100):
        return jsonify(success=False, message="Fat percentage must be between 0 and 100"), 400
    if snf is not None and (snf < 0 or snf > 100):
        return jsonify(success=False, message="SNF percentage must be between 0 and 100"), 400
    if per_litre is not None and quantity is not None:
        total_amount = round(per_litre * quantity, 2)

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        # Check author settings (SMS and analyzer_required)
        cur.execute("SELECT sms_enabled, analyzer_required FROM authors WHERE author_id=%s", (author_id,))
        author = cur.fetchone()
        sms_enabled = author["sms_enabled"] if author else 0
        analyzer_required = bool(author.get("analyzer_required")) if author else False

        source = "MANUAL"

        # Center setting: analyzer_required check
        if analyzer_required and not analyzer_reading_id:
            has_quality = (fat is not None) or (snf is not None) or (clr is not None)
            if has_quality:
                if not override_reason or len(override_reason) < 5:
                    return jsonify(success=False, message="Center policy requires an analyzer reading or an override reason (at least 5 characters) for manual quality entry"), 400
                source = "MANUAL_OVERRIDE"

        # Handle analyzer reading if provided
        if analyzer_reading_id:
            try:
                analyzer_reading_id = int(analyzer_reading_id)
            except (ValueError, TypeError):
                return jsonify(success=False, message="Invalid analyzer reading ID"), 400

            cur.execute("""
                SELECT * FROM analyzer_readings
                WHERE id = %s AND author_id = %s
                FOR UPDATE
            """, (analyzer_reading_id, author_id))
            reading = cur.fetchone()

            if not reading:
                return jsonify(success=False, message="Analyzer reading not found or unauthorized"), 404

            if reading["status"] != "PENDING":
                return jsonify(success=False, message=f"Analyzer reading is already {reading['status'].lower()}"), 400

            now = datetime.now()
            diff_sec = (now - reading["received_at"]).total_seconds()
            if diff_sec > ANALYZER_READING_TTL_SECONDS:
                cur.execute("UPDATE analyzer_readings SET status = 'EXPIRED' WHERE id = %s", (analyzer_reading_id,))
                con.commit()
                return jsonify(success=False, message="Analyzer reading has expired"), 400

            if override:
                if not override_reason or len(override_reason) < 5:
                    return jsonify(success=False, message="Override reason must be at least 5 characters"), 400
                source = "MANUAL_OVERRIDE"
                # Keep client-sent values for quality fields
            else:
                # OVERWRITE quality fields with the reading's parsed values and ignore client values
                import json
                parsed_vals = json.loads(reading["parsed"]) if isinstance(reading["parsed"], str) else (reading["parsed"] or {})
                fat = clean_float(parsed_vals.get("fat"), None)
                snf = clean_float(parsed_vals.get("snf"), None)
                if "clr" in parsed_vals and parsed_vals.get("clr") is not None:
                    clr = clean_float(parsed_vals.get("clr"), None)
                else:
                    clr = None
                source = "ANALYZER"
                override_reason = None

        # Fetch user name and phone to notify
        cur.execute("SELECT user_name, phone FROM users WHERE user_id=%s AND author_id=%s", (user_id, author_id))
        user = cur.fetchone()

        if not user:
            return jsonify(success=False, message=f"User {user_id} not found under your author account"), 404

        user_name = user["user_name"]
        user_phone = user["phone"]
        
        from datetime import datetime
        # Parse the input date, fallback to today if parsing fails somehow
        try:
            today = datetime.strptime(input_date, "%Y-%m-%d").date()
        except:
            today = date.today()

        # Calculate TS and lookup incentive
        ts_value = None
        incentive_applied = 0.0
        if fat is not None and snf is not None:
            ts_value = round(fat * 0.25 + snf, 3)
            cur.execute("""
                SELECT kgfat, rate_inc FROM rate_charts
                WHERE author_id=%s AND milk_type=%s AND ts1 <= %s AND ts2 >= %s
                ORDER BY ts1 DESC LIMIT 1
            """, (author_id, milk_type, ts_value, ts_value))
            slab = cur.fetchone()
            if not slab:
                cur.execute("""
                    SELECT kgfat, rate_inc FROM rate_charts
                    WHERE author_id=%s AND milk_type=%s
                    ORDER BY ABS(ts1 - %s) ASC LIMIT 1
                """, (author_id, milk_type, ts_value))
                slab = cur.fetchone()
            if slab:
                if slab["rate_inc"]:
                    incentive_applied = round(float(slab["rate_inc"]) * fat, 2)
                if analyzer_reading_id and not override and slab.get("kgfat"):
                    kgfat = float(slab["kgfat"] or 0)
                    r_inc = float(slab["rate_inc"] or 0)
                    base_r = round(kgfat * fat, 2)
                    inc_r = round(r_inc * fat, 2) if r_inc > 0 else 0.0
                    per_litre = round(base_r + inc_r, 2)
                    if quantity:
                        total_amount = round(per_litre * quantity, 2)

        cur.execute("""
            INSERT INTO milk_records
            (author_id, user_id, user_name, date, shift, milk_type, quantity, clr, fat, snf, per_litre, total_amount,
             adulteration_urea, adulteration_starch, adulteration_detergent, adulteration_water, ts_value, incentive_applied,
             source, analyzer_reading_id, override_reason)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (author_id, user_id, user_name, today, shift, milk_type, quantity, clr, fat, snf, per_litre, total_amount,
              adulteration_urea, adulteration_starch, adulteration_detergent, adulteration_water, ts_value, incentive_applied,
              source, analyzer_reading_id, override_reason))

        new_record_id = cur.lastrowid

        if analyzer_reading_id:
            cur.execute("""
                UPDATE analyzer_readings
                SET status = 'USED', used_record_id = %s
                WHERE id = %s
            """, (new_record_id, analyzer_reading_id))

        con.commit()

        notify(
            author_id,
            user_id,
            "milk",
            "Milk Entry Recorded",
            f"{quantity:.2f} L {milk_type} milk ({shift}, {_format_dmy_str(today)}) — FAT {fat:.2f}%, SNF {snf:.2f}%. Total: ₹{total_amount:,.2f}.",
            link="milkSection"
        )

        now_time = datetime.now().strftime("%I:%M %p")
        
        # Dispatch SMS if enabled
        if sms_enabled and user_phone:
            msg_body = f"Milk Hub: Hello {user_name}, received {quantity:.2f}L of {milk_type} milk (FAT: {fat}%, SNF: {snf}%) on {input_date} ({shift}). Rate: Rs.{per_litre:.2f}/L. Total: Rs.{total_amount:.2f}."
            send_milk_sms(user_phone, msg_body)
        
        return jsonify(
            success=True, 
            message=f"Milk record saved for {user_name}",
            record_id=new_record_id,
            id=new_record_id,
            source=source,
            data={
                "time": now_time,
                "record_id": new_record_id,
                "id": new_record_id,
                "source": source,
                "user_id": user_id,
                "user_name": user_name,
                "shift": shift,
                "milk_type": milk_type,
                "quantity": quantity,
                "clr": clr,
                "fat": fat,
                "snf": snf,
                "per_litre": per_litre,
                "total_amount": total_amount,
                "adulteration_urea": adulteration_urea,
                "adulteration_starch": adulteration_starch,
                "adulteration_detergent": adulteration_detergent,
                "adulteration_water": adulteration_water
            }
        )

    except Exception as e:
        con.rollback()
        app.logger.error("Database error: %s", str(e))
        return jsonify(success=False, message="Something went wrong"), 500

    finally:
        cur.close()
        con.close()

# ==============================
# FETCH TODAY'S AMCU ENTRIES
# ==============================
@app.route("/get_recent_amcu/<author_id>", methods=["GET"])
@role_required("admin")
def get_recent_amcu(author_id):
    aid, err = get_admin_tenant_id(author_id)
    if err:
        return err
    author_id = aid
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        from datetime import date
        today = date.today()
        # Fetch records for today for this author
        cur.execute("""
            SELECT id, user_id, user_name, shift, milk_type, quantity, clr, fat, snf, per_litre, total_amount, date,
                   adulteration_urea, adulteration_starch, adulteration_detergent, adulteration_water,
                   payment_status, payment_utr, source, override_reason, analyzer_reading_id
            FROM milk_records 
            WHERE author_id=%s AND date=%s
            ORDER BY id DESC
        """, (author_id, today))
        records = cur.fetchall()

        # Format time/date if needed, but returning as is for frontend
        return jsonify(success=True, data=records)
    except Exception as e:
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, message="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


@app.route("/get_recent_feed/<author_id>", methods=["GET"])
@role_required("admin")
def get_recent_feed(author_id):
    aid, err = get_admin_tenant_id(author_id)
    if err:
        return err
    author_id = aid
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT f.id, f.user_id, COALESCE(u.user_name, f.user_id) AS user_name,
                   f.date, f.feed_type, f.quantity, f.amount,
                   f.request_id,
                   COALESCE(DATE_FORMAT(f.created_at, '%I:%i %p'), DATE_FORMAT(f.date, '%d-%m-%Y')) AS time_str
            FROM feed_details f
            LEFT JOIN users u ON f.user_id = u.user_id AND (u.author_id = f.author_id OR u.author_id IS NULL)
            WHERE f.author_id = %s
            ORDER BY f.id DESC
            LIMIT 50
        """, (author_id,))
        records = cur.fetchall()
        for r in records:
            if r.get("quantity") is not None:
                r["quantity"] = float(Decimal(str(r["quantity"])))
            if r.get("amount") is not None:
                r["amount"] = float(Decimal(str(r["amount"])))
            if r.get("date"):
                r["date"] = str(r["date"])
            r["time"] = r.get("time_str") or str(r.get("date") or "")
            r["is_order"] = bool(r.get("request_id"))
        return jsonify(success=True, data=records)
    except Exception as e:
        app.logger.error("Internal error fetching recent feed: %s", str(e))
        return jsonify(success=False, message="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


# ==============================
# RATE CHART MANUAL SAVE
# ==============================
@app.route("/save_manual_rate_chart", methods=["POST"])
@role_required("admin")
def save_manual_rate_chart():
    data = request.json or {}
    aid, err = get_admin_tenant_id(data.get("author_id"))
    if err:
        return err
    author_id = aid
    milk_type = clean_str(data.get("milk_type") or "Cow")
    chart = data.get("chart", [])

    if not author_id:
        return jsonify(success=False, message="Missing author_id"), 400

    con = get_db()
    cur = con.cursor()
    inserted = 0

    try:
        # Clear existing rate chart for this author and milk type
        cur.execute("DELETE FROM rate_charts WHERE author_id=%s AND milk_type=%s", (author_id, milk_type))
        
        for r in chart:
            ts1 = clean_float(r.get("ts1"))
            ts2 = clean_float(r.get("ts2"))
            kgfat = clean_float(r.get("kgfat"))
            rate_inc = clean_float(r.get("rate_inc"))

            cur.execute("""
                INSERT INTO rate_charts (author_id, milk_type, ts1, ts2, kgfat, rate_inc)
                VALUES (%s,%s,%s,%s,%s,%s)
            """, (author_id, milk_type, ts1, ts2, kgfat, rate_inc))
            inserted += 1

        con.commit()
        return jsonify(success=True, message=f"Rate chart updated with {inserted} rows.")

    except Exception as e:
        con.rollback()
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, message="Something went wrong"), 500

    finally:
        cur.close()
        con.close()

# ==============================
# GET RATE CHART
# ==============================
@app.route("/get_rate_chart/<author_id>", methods=["GET"])
@role_required("admin")
def get_rate_chart(author_id):
    aid, err = get_admin_tenant_id(author_id)
    if err:
        return err
    author_id = aid
    milk_type = request.args.get("milk_type", "Cow").strip()
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT ts1, ts2, kgfat, rate_inc 
            FROM rate_charts 
            WHERE author_id=%s AND milk_type=%s
            ORDER BY ts1 ASC
        """, (author_id, milk_type))
        return jsonify(success=True, data=cur.fetchall())
    finally:
        cur.close()
        con.close()

# ==============================
# USER → REQUEST UPDATE
# ==============================
@app.route("/request_update", methods=["POST"])
@role_required("farmer")
def request_update():
    data = request.get_json(silent=True) or {}
    uid, aid, err = get_tenant_and_farmer(data.get("user_id"), data.get("author_id"))
    if err:
        return err
    user_id = uid
    author_id = aid
    field = data.get("field")
    value = clean_str(data.get("value"))

    allowed_fields = {"user_name", "phone", "bank_account_no", "ifsc_code", "aadhar_no", "bank_name", "card_reissue", "cash_advance", "feed_advance"}
    if field not in allowed_fields:
        return jsonify(success=False, message="Invalid field"), 400
    if is_masked(value):
        return jsonify(success=False, message="Masked values cannot be submitted for updates"), 400
    if field == "aadhar_no" and not validate_aadhaar(value):
        return jsonify(success=False, message="Aadhaar must be exactly 12 digits"), 400
    if field == "bank_account_no" and not validate_bank_account(value):
        return jsonify(success=False, message="Bank account must be 9 to 18 digits"), 400
    if field == "ifsc_code" and not validate_ifsc(value):
        return jsonify(success=False, message="Invalid IFSC format (e.g. SBIN0001234)"), 400

    con = get_db()
    cur = con.cursor()
    try:
        cur.execute("""
            INSERT INTO update_requests (author_id,user_id,field_name,new_value,status)
            VALUES (%s,%s,%s,%s,'pending')
        """, (author_id, user_id, field, value))
        con.commit()
        return jsonify(success=True, message="Request sent")
    finally:
        cur.close()
        con.close()


# ==============================
# AUTHOR → UPDATE REQUESTS
# ==============================
@app.route("/get_update_requests/<author_id>")
@role_required("admin")
def get_update_requests(author_id):
    aid, err = get_admin_tenant_id(author_id)
    if err:
        return err
    author_id = aid
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT
                r.id,
                r.user_id,
                u.user_name,
                r.field_name,
                r.new_value
            FROM update_requests r
            JOIN users u ON r.user_id = u.user_id AND r.author_id = u.author_id
            WHERE u.author_id = %s
              AND r.status = 'pending'
            ORDER BY r.id DESC
        """, (author_id,))
        return jsonify(success=True, data=cur.fetchall())
    finally:
        cur.close()
        con.close()



@app.route("/approve_request", methods=["POST"])
@role_required("admin")
def approve_request():
    aid, err = get_admin_tenant_id()
    if err:
        return err
    rid = (request.json or {}).get("request_id")

    con = get_db()
    cur = con.cursor(dictionary=True)
    cur2 = con.cursor()
    try:
        cur.execute("SELECT * FROM update_requests WHERE id=%s AND author_id=%s AND status='pending' FOR UPDATE", (rid, aid))
        r = cur.fetchone()
        if not r:
            return jsonify(success=False, message="Request not found"), 404

        if session.get("user_id") and str(r["user_id"]) == str(session.get("user_id")):
            return jsonify(success=False, message="Separation of duties violation: You cannot approve your own profile update request"), 403

        allowed_fields = {"user_name", "phone", "bank_account_no", "ifsc_code", "aadhar_no", "bank_name", "card_reissue", "cash_advance", "feed_advance"}
        if r["field_name"] not in allowed_fields:
            return jsonify(success=False, message="Invalid field"), 400

        # Only update user fields if it's a direct user table column (parameterized / whitelisted)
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
            cur2.execute("UPDATE users SET bank_name=%s WHERE user_id=%s AND author_id=%s", (nv, uid, aid))

        cur2.execute("UPDATE update_requests SET status='approved' WHERE id=%s AND author_id=%s AND status='pending'", (rid, aid))
        con.commit()
        return jsonify(success=True)
    finally:
        cur.close()
        cur2.close()
        con.close()


@app.route("/reject_request", methods=["POST"])
@role_required("admin")
def reject_request():
    aid, err = get_admin_tenant_id()
    if err:
        return err
    rid = (request.json or {}).get("request_id")
    if not rid:
        return jsonify(success=False, message="Missing request ID"), 400
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("SELECT * FROM update_requests WHERE id=%s AND author_id=%s AND status='pending' FOR UPDATE", (rid, aid))
        r = cur.fetchone()
        if not r:
            return jsonify(success=False, message="Request not found or not in pending state"), 404

        cur.execute("UPDATE update_requests SET status='rejected' WHERE id=%s AND author_id=%s AND status='pending'", (rid, aid))
        con.commit()
        return jsonify(success=True)
    finally:
        cur.close()
        con.close()


@app.route("/get_center_averages/<author_id>", methods=["GET"])
@role_required("admin")
def get_center_averages(author_id):
    aid, err = get_admin_tenant_id(author_id)
    if err:
        return err
    author_id = aid
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        from datetime import date
        today = date.today()
        first_of_month = date(today.year, today.month, 1)
        cur.execute("""
            SELECT milk_type, AVG(fat) as avg_fat, AVG(snf) as avg_snf
            FROM milk_records
            WHERE author_id=%s AND date >= %s
            GROUP BY milk_type
        """, (author_id, first_of_month))
        rows = cur.fetchall()
        
        averages = {
            "Cow": {"fat": 0.0, "snf": 0.0},
            "Buffalo": {"fat": 0.0, "snf": 0.0}
        }
        for row in rows:
            mtype = row["milk_type"] or "Cow"
            if mtype in averages:
                averages[mtype]["fat"] = round(float(row["avg_fat"] or 0.0), 2)
                averages[mtype]["snf"] = round(float(row["avg_snf"] or 0.0), 2)
                
        return jsonify(success=True, averages=averages)
    except Exception as e:
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, message="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


# ==============================
# AUTHOR DETAILS FOR USER
# ==============================
@app.route("/get_author_for_user/<user_id>")
@login_required
def get_author_for_user(user_id):
    uid, aid, err = get_tenant_and_farmer(user_id, request.args.get("author_id"))
    if err:
        return err
    user_id = uid
    author_id = aid

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        if author_id:
            cur.execute("""
                SELECT a.author_name, a.milk_center_name, a.email, a.phone, a.profile_photo
                FROM authors a
                JOIN users u ON a.author_id=u.author_id
                WHERE u.user_id=%s AND u.author_id=%s
            """, (user_id, author_id))
        else:
            cur.execute("""
                SELECT a.author_name, a.milk_center_name, a.email, a.phone, a.profile_photo
                FROM authors a
                JOIN users u ON a.author_id=u.author_id
                WHERE u.user_id=%s
                LIMIT 1
            """, (user_id,))
        a = cur.fetchone()
        if not a:
            return jsonify(success=False, message="Author not found"), 404
        return jsonify(success=True, data=a)
    finally:
        cur.close()
        con.close()


@app.route("/download_milk_template")
@login_required
def download_milk_template():
    file_path = os.path.join(app.root_path, "static", "templates", "milk_template.xlsx")
    if not os.path.exists(file_path):
        return jsonify(success=False, message="Template file not found"), 404
    return send_file(file_path, as_attachment=True, download_name="milk_template.xlsx")

@app.route("/download_feed_template")
@login_required
def download_feed_template():
    file_path = os.path.join(app.root_path, "static", "templates", "feed_template.xlsx")
    if not os.path.exists(file_path):
        return jsonify(success=False, message="Template file not found"), 404
    return send_file(file_path, as_attachment=True, download_name="feed_template.xlsx")


@app.route("/milk_report", methods=["GET"])
@role_required("admin")
def milk_report():
    aid, err = get_admin_tenant_id(request.args.get("author_id"))
    if err:
        return err
    author_id = aid

    from_date = request.args.get("from_date")
    to_date = request.args.get("to_date")
    user_id = request.args.get("user_id")
    group = request.args.get("group")

    con = get_db()
    cur = con.cursor(dictionary=True)

    try:
        # If caller requested weekly aggregation use YEARWEEK grouping
        if group == "weekly":
            query = """
                SELECT user_id, user_name,
                       MIN(date) AS week_start,
                       SUM(quantity) AS total_quantity,
                       SUM(total_amount) AS total_amount
                FROM milk_records
                WHERE author_id = %s AND date BETWEEN %s AND %s
            """

            params = [author_id, from_date, to_date]

            if user_id:
                query += " AND user_id = %s"
                params.append(user_id)

            query += """
                GROUP BY user_id, user_name, YEARWEEK(date,1)
                ORDER BY week_start DESC
            """

            cur.execute(query, tuple(params))
            rows = cur.fetchall()

            grand_quantity = sum(r.get("total_quantity") or 0 for r in rows)
            grand_amount = sum(r.get("total_amount") or 0 for r in rows)

            return jsonify(
                success=True,
                data=rows,
                grand_total_quantity=grand_quantity,
                grand_total_amount=grand_amount
            )

        # Default: daily aggregation (backwards compatible)
        query = """
            SELECT user_id, user_name, date,
                   SUM(quantity) AS total_quantity,
                   SUM(total_amount) AS total_amount
            FROM milk_records
            WHERE author_id = %s AND date BETWEEN %s AND %s
        """

        params = [author_id, from_date, to_date]

        if user_id:
            query += " AND user_id = %s"
            params.append(user_id)

        query += """
            GROUP BY user_id, user_name, date
            ORDER BY date DESC
        """

        cur.execute(query, tuple(params))
        rows = cur.fetchall()

        # Calculate grand totals
        grand_quantity = sum(r.get("total_quantity") or 0 for r in rows)
        grand_amount = sum(r.get("total_amount") or 0 for r in rows)

        return jsonify(
            success=True,
            data=rows,
            grand_total_quantity=grand_quantity,
            grand_total_amount=grand_amount
        )

    finally:
        cur.close()
        con.close()

@app.route("/feed_report")
@role_required("admin")
def feed_report():
    aid, err = get_admin_tenant_id(request.args.get("author_id"))
    if err:
        return err
    author_id = aid

    from_date = request.args.get("from_date")
    to_date = request.args.get("to_date")
    user_id = request.args.get("user_id")

    con = get_db()
    cur = con.cursor(dictionary=True)

    try:
        query = """
            SELECT f.user_id,
                   u.user_name,
                   f.date,
                   SUM(f.quantity) AS total_quantity,
                   SUM(f.amount) AS total_amount
            FROM feed_details f
            JOIN users u ON f.user_id = u.user_id AND f.author_id = u.author_id
            WHERE f.author_id = %s AND f.date BETWEEN %s AND %s
        """

        params = [author_id, from_date, to_date]

        if user_id:
            query += " AND f.user_id = %s"
            params.append(user_id)

        query += """
            GROUP BY f.user_id, u.user_name, f.date
            ORDER BY f.date DESC
        """

        cur.execute(query, tuple(params))
        rows = cur.fetchall()

        grand_qty = sum(r["total_quantity"] or 0 for r in rows)
        grand_amt = sum(r["total_amount"] or 0 for r in rows)

        return jsonify(
            success=True,
            data=rows,
            grand_total_quantity=grand_qty,
            grand_total_amount=grand_amt
        )
    finally:
        cur.close()
        con.close()


@app.route("/payment_report")
@role_required("admin")
def payment_report():
    aid, err = get_admin_tenant_id(request.args.get("author_id"))
    if err:
        return err
    author_id = aid

    from_date = request.args.get("from_date")
    to_date = request.args.get("to_date")
    user_id = request.args.get("user_id")

    if not user_id:
        return jsonify(success=False, message="User ID required"), 400

    con = get_db()
    cur = con.cursor(dictionary=True)

    try:
        cur.execute("SELECT 1 FROM users WHERE user_id=%s AND author_id=%s", (user_id, author_id))
        if not cur.fetchone():
            return jsonify(success=False, message="User not found under your center"), 404

        # Total Milk Amount
        cur.execute("""
            SELECT IFNULL(SUM(total_amount),0) AS milk_total
            FROM milk_records
            WHERE user_id=%s AND author_id=%s
              AND date BETWEEN %s AND %s
        """, (user_id, author_id, from_date, to_date))

        milk_total = cur.fetchone()["milk_total"]

        # Total Feed Amount
        cur.execute("""
            SELECT IFNULL(SUM(amount),0) AS feed_total
            FROM feed_details
            WHERE user_id=%s AND author_id=%s
              AND date BETWEEN %s AND %s
        """, (user_id, author_id, from_date, to_date))

        feed_total = cur.fetchone()["feed_total"]

        # Total Open Advance for user
        cur.execute("""
            SELECT IFNULL(SUM(amount - recovered), 0) AS advance_due
            FROM advances
            WHERE user_id=%s AND author_id=%s AND status='OPEN'
        """, (user_id, author_id))
        advance_due = cur.fetchone()["advance_due"]

        # Total Payouts in period
        cur.execute("""
            SELECT IFNULL(SUM(amount), 0) AS payout_total
            FROM payouts
            WHERE user_id=%s AND author_id=%s AND date BETWEEN %s AND %s
        """, (user_id, author_id, from_date, to_date))
        payout_total = cur.fetchone()["payout_total"]

        # Net payment after deducting feed dues, open advances, and period payouts
        feed_amt = Decimal(str(feed_total or "0.00"))
        adv_amt = Decimal(str(advance_due or "0.00"))
        pay_amt = Decimal(str(payout_total or "0.00"))
        total_deductions = feed_amt + adv_amt + pay_amt
        milk_amt = Decimal(str(milk_total or "0.00"))
        payment = milk_amt - total_deductions

        return jsonify(
            success=True,
            milk_total=float(milk_amt),
            feed_total=float(feed_amt),
            final_amount=float(milk_amt - feed_amt),
            advance_due=float(adv_amt),
            payout_total=float(pay_amt),
            total_deductions=float(total_deductions),
            payment_amount=float(payment)
        )

    finally:
        cur.close()
        con.close()

# ==============================
# AUTHOR PROFILE API
# ==============================
@app.route("/get_author_profile/<author_id>")
@role_required("admin")
def get_author_profile(author_id):
    aid, err = get_admin_tenant_id(author_id)
    if err:
        return err
    author_id = aid
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT author_id, author_name, milk_center_name, email, phone, profile_photo, sms_enabled,
                   advance_cap_percent, latitude, longitude
            FROM authors
            WHERE author_id=%s
        """, (author_id,))
        a = cur.fetchone()
        if not a:
            return jsonify(success=False, message="Author not found"), 404
        if a.get("latitude") is not None:
            a["latitude"] = float(a["latitude"])
        if a.get("longitude") is not None:
            a["longitude"] = float(a["longitude"])
        return jsonify(success=True, data=a)
    finally:
        cur.close()
        con.close()

# ==============================
# PROFILE PHOTO UPLOADS
# ==============================
UPLOAD_FOLDER = os.path.join(app.root_path, "static", "uploads", "profiles")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route("/upload_user_photo", methods=["POST"])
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

    con = get_db()
    cur = con.cursor()
    try:
        target_uid = user_id if role in ("admin", "author") else logged_uid
        cur.execute("SELECT user_id FROM users WHERE user_id=%s AND author_id=%s", (target_uid, logged_aid))
        if not cur.fetchone():
            return jsonify(success=False, message="Farmer not found"), 404

        filepath = os.path.join(app.config['UPLOAD_FOLDER'], random_filename)
        file.save(filepath)

        cur.execute("UPDATE users SET profile_photo=%s WHERE user_id=%s AND author_id=%s", (random_filename, target_uid, logged_aid))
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

# USER WEEKLY MILK REPORT
# ==============================
@app.route("/weekly_report", methods=["POST"])
@login_required
def weekly_report():
    data = request.json or {}
    uid, aid, err = get_tenant_and_farmer(
        user_id=data.get("user_id"),
        author_id=data.get("author_id")
    )
    if err:
        return err
    from_date = data.get("from_date")
    to_date = data.get("to_date")

    if not uid or not from_date or not to_date:
        return jsonify([])

    con = get_db()
    cur = con.cursor(dictionary=True, buffered=True)
    try:
        cur.execute("SELECT user_id, author_id FROM users WHERE user_id=%s AND author_id=%s", (uid, aid))
        u = cur.fetchone()
        if not u:
            return jsonify([])

        cur.execute("""
            SELECT 
                DATE(date) AS date,
                SUM(quantity) AS quantity,
                SUM(total_amount) AS total_amount
            FROM milk_records
            WHERE user_id = %s AND author_id = %s
              AND DATE(date) BETWEEN %s AND %s
            GROUP BY DATE(date)
            ORDER BY DATE(date)
        """, (uid, aid, from_date, to_date))

        records = cur.fetchall()
        for r in records:
            if r.get("date"):
                r["date"] = str(r["date"])
            if r.get("quantity") is not None:
                r["quantity"] = float(r["quantity"])
            if r.get("total_amount") is not None:
                r["total_amount"] = float(r["total_amount"])
        return jsonify(records)
    finally:
        cur.close()
        con.close()

# ==============================
# USER WEEKLY FEED REPORT
# ==============================
@app.route("/weekly_feed_report", methods=["POST"])
@login_required
def weekly_feed_report():
    data = request.json or {}
    uid, aid, err = get_tenant_and_farmer(
        user_id=data.get("user_id"),
        author_id=data.get("author_id")
    )
    if err:
        return err
    from_date = data.get("from_date")
    to_date = data.get("to_date")

    if not uid or not from_date or not to_date:
        return jsonify([])

    con = get_db()
    cur = con.cursor(dictionary=True, buffered=True)
    try:
        cur.execute("SELECT user_id, author_id FROM users WHERE user_id=%s AND author_id=%s", (uid, aid))
        u = cur.fetchone()
        if not u:
            return jsonify([])

        cur.execute("""
            SELECT 
                DATE(date) AS date,
                feed_type,
                SUM(quantity) AS quantity,
                SUM(amount) AS amount
            FROM feed_details
            WHERE user_id = %s AND author_id = %s
              AND DATE(date) BETWEEN %s AND %s
            GROUP BY DATE(date), feed_type
            ORDER BY DATE(date)
        """, (uid, aid, from_date, to_date))

        records = cur.fetchall()
        for r in records:
            if r.get("date"):
                r["date"] = str(r["date"])
            if r.get("quantity") is not None:
                r["quantity"] = float(r["quantity"])
            if r.get("amount") is not None:
                r["amount"] = float(r["amount"])
        return jsonify(records)
    finally:
        cur.close()
        con.close()

# ============================================================
# ✅ EDIT MILK RECORD & AUDIT TRAILS
# ============================================================
@app.route("/edit_milk_record", methods=["POST"])
@role_required("admin")
def edit_milk_record():
    aid, err = get_admin_tenant_id()
    if err:
        return err
    author_id = aid
    data = request.json or {}
    record_id = data.get("record_id")
    changed_by = clean_str(data.get("changed_by") or "Admin")
    
    quantity = clean_float(data.get("quantity"))
    clr = clean_float(data.get("clr"), None) if data.get("clr") not in (None, "") else None
    fat = clean_float(data.get("fat"), 0.0)
    snf = clean_float(data.get("snf"), 0.0)
    per_litre = clean_float(data.get("per_litre"))
    milk_type = clean_str(data.get("milk_type") or "Cow")
    adulteration_urea = clean_str(data.get("adulteration_urea") or "Negative")
    adulteration_starch = clean_str(data.get("adulteration_starch") or "Negative")
    adulteration_detergent = clean_str(data.get("adulteration_detergent") or "Negative")
    adulteration_water = clean_float(data.get("adulteration_water") or 0.0)
    payment_status = clean_str(data.get("payment_status") or "Pending")
    payment_utr = clean_str(data.get("payment_utr"))
    override_reason = clean_str(data.get("override_reason"))

    if not record_id:
        return jsonify(success=False, message="Missing record ID"), 400

    if quantity is None or quantity <= 0:
        return jsonify(success=False, message="Quantity must be greater than zero"), 400
    if per_litre is not None and per_litre < 0:
        return jsonify(success=False, message="Rate per litre cannot be negative"), 400
    if fat is not None and (fat < 0 or fat > 100):
        return jsonify(success=False, message="Fat percentage must be between 0 and 100"), 400
    if snf is not None and (snf < 0 or snf > 100):
        return jsonify(success=False, message="SNF percentage must be between 0 and 100"), 400

    # Authoritative server-side recalculation of total_amount
    if per_litre is not None and quantity is not None:
        total_amount = round(per_litre * quantity, 2)
    else:
        total_amount = clean_float(data.get("total_amount"), 0.0)

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("SELECT * FROM milk_records WHERE id=%s AND author_id=%s", (record_id, author_id))
        old = cur.fetchone()
        if not old:
            return jsonify(success=False, message="Milk record not found"), 404

        changes = []
        fields_to_check = {
            "quantity": quantity,
            "clr": clr,
            "fat": fat,
            "snf": snf,
            "per_litre": per_litre,
            "total_amount": total_amount,
            "milk_type": milk_type,
            "adulteration_urea": adulteration_urea,
            "adulteration_starch": adulteration_starch,
            "adulteration_detergent": adulteration_detergent,
            "adulteration_water": adulteration_water,
            "payment_status": payment_status,
            "payment_utr": payment_utr
        }

        quality_fields_changed = False
        for field, new_val in fields_to_check.items():
            old_val = old.get(field)
            if old_val is None and new_val is None:
                continue

            if isinstance(old_val, (float, Decimal)) or hasattr(old_val, "real"):
                old_val_str = f"{float(old_val):.2f}"
            elif old_val is None:
                old_val_str = ""
            else:
                old_val_str = str(old_val or "")

            if isinstance(new_val, (float, Decimal)) or hasattr(new_val, "real"):
                new_val_str = f"{float(new_val):.2f}"
            elif new_val is None:
                new_val_str = ""
            else:
                new_val_str = str(new_val or "")

            if old_val_str != new_val_str:
                changes.append((field, old_val_str, new_val_str))
                if field in ("fat", "snf", "clr"):
                    quality_fields_changed = True

        new_source = old.get("source") or "MANUAL"
        new_override_reason = old.get("override_reason")

        if old.get("source") == "ANALYZER" and quality_fields_changed:
            if not override_reason or len(override_reason) < 5:
                return jsonify(success=False, message="Override reason (at least 5 characters) is required when modifying quality fields of an analyzer record"), 400
            new_source = "MANUAL_OVERRIDE"
            new_override_reason = override_reason
            changes.append(("source", "ANALYZER", "MANUAL_OVERRIDE"))
            changes.append(("override_reason", old.get("override_reason") or "", override_reason))

        if not changes:
            return jsonify(success=True, message="No changes detected")

        # Save to milk_records_audit
        for field, old_val, new_val in changes:
            cur.execute("""
                INSERT INTO milk_records_audit (record_id, changed_by, field_name, old_value, new_value)
                VALUES (%s, %s, %s, %s, %s)
            """, (record_id, changed_by, field, old_val, new_val))

        # Update milk_records
        cur.execute("""
            UPDATE milk_records 
            SET quantity=%s, clr=%s, fat=%s, snf=%s, per_litre=%s, total_amount=%s, milk_type=%s,
                adulteration_urea=%s, adulteration_starch=%s, adulteration_detergent=%s, adulteration_water=%s,
                payment_status=%s, payment_utr=%s, source=%s, override_reason=%s
            WHERE id=%s AND author_id=%s
        """, (quantity, clr, fat, snf, per_litre, total_amount, milk_type,
              adulteration_urea, adulteration_starch, adulteration_detergent, adulteration_water,
              payment_status, payment_utr, new_source, new_override_reason, record_id, author_id))

        con.commit()
        return jsonify(success=True, message="Milk record updated successfully and audit trail logged.")
    except Exception as e:
        con.rollback()
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, message="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


@app.route("/get_milk_record_audit/<record_id>", methods=["GET"])
@login_required
def get_milk_record_audit(record_id):
    role = str(session.get("role") or "").lower()
    sess_aid = session.get("author_id")
    sess_uid = session.get("user_id")

    con = get_db()
    cur = con.cursor(dictionary=True, buffered=True)
    try:
        cur.execute("SELECT id, user_id, author_id, source, override_reason FROM milk_records WHERE id=%s", (record_id,))
        rec = cur.fetchone()
        if not rec:
            return jsonify(success=False, message="Milk record not found"), 404

        is_authorized = False
        if role in ("admin", "author") and sess_aid:
            if str(rec.get("author_id")) == str(sess_aid):
                is_authorized = True
        elif role in ("farmer", "user") and sess_uid and sess_aid:
            if str(rec.get("user_id")) == str(sess_uid) and str(rec.get("author_id")) == str(sess_aid):
                is_authorized = True

        if not is_authorized:
            return jsonify(success=False, message="Forbidden"), 403

        cur.execute("""
            SELECT changed_by, changed_at, field_name, old_value, new_value 
            FROM milk_records_audit 
            WHERE record_id=%s 
            ORDER BY changed_at DESC
        """, (record_id,))
        audit_rows = cur.fetchall()

        return jsonify(
            success=True,
            audit=audit_rows,
            source=rec.get("source") if rec else "MANUAL",
            override_reason=rec.get("override_reason") if rec else ""
        )
    except Exception as e:
        app.logger.error("Internal error in get_milk_record_audit: %s", str(e))
        return jsonify(success=False, message="Something went wrong"), 500
    finally:
        cur.close()
        con.close()
# ✅ MILK BULK IMPORT & VALIDATION REPORT
# ============================================================
@app.route("/upload_excel", methods=["POST"])
@role_required("admin")
def upload_excel():
    if "file" not in request.files:
        return jsonify(success=False, message="No file uploaded"), 400

    logged_author_id = session.get("author_id")
    commit_db = request.form.get("commit") == "true"

    valid, err_msg = validate_excel_upload(request.files["file"])
    if not valid:
        return jsonify(success=False, message=err_msg), 400

    try:
        df = pd.read_excel(request.files["file"])
    except Exception:
        return jsonify(success=False, message="Invalid Excel file format"), 400

    df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")

    required = {"user_id", "date", "shift", "quantity"}
    if not required.issubset(df.columns):
        return jsonify(success=False, message=f"Excel missing required columns: {required - set(df.columns)}"), 400

    con = get_db()
    cur = con.cursor(dictionary=True)
    errors = []
    success_rows = []
    
    try:
        # Pre-cache all valid users for this author
        cur.execute("SELECT user_id, user_name FROM users WHERE author_id=%s", (logged_author_id,))
        valid_users = {str(u["user_id"]): u["user_name"] for u in cur.fetchall()}

        for idx, r in df.iterrows():
            row_num = idx + 2
            uid = clean_user_id(r.get("user_id"))
            
            if not uid:
                errors.append({"row": row_num, "column": "user_id", "value": "", "reason": "User ID is empty"})
                continue
            if uid not in valid_users:
                errors.append({"row": row_num, "column": "user_id", "value": uid, "reason": f"Supplier ID '{uid}' is not registered under your center"})
                continue
                
            # Date validation
            raw_date = r.get("date")
            val_date = None
            try:
                val_date = pd.to_datetime(raw_date).date()
            except Exception:
                errors.append({"row": row_num, "column": "date", "value": str(raw_date), "reason": "Invalid date format"})
                
            # Shift validation
            shift = str(r.get("shift") or "").strip().upper()
            if shift not in {"AM", "PM"}:
                errors.append({"row": row_num, "column": "shift", "value": shift, "reason": "Shift must be AM or PM"})

            # Quantity validation
            qty = clean_float(r.get("quantity"))
            if qty <= 0:
                errors.append({"row": row_num, "column": "quantity", "value": qty, "reason": "Quantity must be greater than 0"})

            clr = clean_float(r.get("clr"), 0.0)
            fat = clean_float(r.get("fat"), 0.0)
            snf = clean_float(r.get("snf"), 0.0)
            per_litre = clean_float(r.get("per_litre"), 0.0)
            total_amount = clean_float(r.get("total_amount"), 0.0)
            milk_type = str(r.get("milk_type") or "Cow").strip()
            adulteration_urea = clean_str(r.get("adulteration_urea") or "Negative")
            adulteration_starch = clean_str(r.get("adulteration_starch") or "Negative")
            adulteration_detergent = clean_str(r.get("adulteration_detergent") or "Negative")
            adulteration_water = clean_float(r.get("adulteration_water") or 0.0)

            if milk_type not in {"Cow", "Buffalo", "Buff"}:
                milk_type = "Cow"
            if milk_type == "Buff":
                milk_type = "Buffalo"

            if val_date and uid in valid_users and qty > 0:
                success_rows.append({
                    "author_id": logged_author_id,
                    "user_id": uid,
                    "user_name": valid_users[uid],
                    "date": val_date,
                    "shift": shift,
                    "milk_type": milk_type,
                    "quantity": qty,
                    "clr": clr,
                    "fat": fat,
                    "snf": snf,
                    "per_litre": per_litre,
                    "total_amount": total_amount,
                    "adulteration_urea": adulteration_urea,
                    "adulteration_starch": adulteration_starch,
                    "adulteration_detergent": adulteration_detergent,
                    "adulteration_water": adulteration_water
                })

        if commit_db and len(errors) == 0:
            for row in success_rows:
                cur.execute("""
                    INSERT INTO milk_records
                    (author_id, user_id, user_name, date, shift, milk_type, quantity, clr, fat, snf, per_litre, total_amount,
                     adulteration_urea, adulteration_starch, adulteration_detergent, adulteration_water)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """, (
                    row["author_id"], row["user_id"], row["user_name"], row["date"], row["shift"], row["milk_type"],
                    row["quantity"], row["clr"], row["fat"], row["snf"], row["per_litre"], row["total_amount"],
                    row["adulteration_urea"], row["adulteration_starch"], row["adulteration_detergent"], row["adulteration_water"]
                ))
            con.commit()
            return jsonify(success=True, message=f"Successfully imported {len(success_rows)} records", errors=[])
        else:
            return jsonify(
                success=len(errors) == 0,
                message="Dry-run validation complete" if not commit_db else "Validation failed, import cancelled",
                total_processed=len(df),
                success_count=len(success_rows),
                error_count=len(errors),
                errors=errors
            )
    except Exception as e:
        con.rollback()
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, message="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


# ============================================================
# ✅ DISPUTES / QUERY SYSTEM
# ============================================================
@app.route("/create_dispute", methods=["POST"])
@role_required("admin")
def create_dispute():
    data = request.json or {}
    aid, err = get_admin_tenant_id(data.get("author_id"))
    if err:
        return err
    author_id = aid
    record_id = data.get("record_id")
    user_id = clean_user_id(data.get("user_id"))
    query_text = clean_str(data.get("query_text"))

    if not all([record_id, user_id, author_id, query_text]):
        return jsonify(success=False, message="Missing required dispute fields"), 400

    con = get_db()
    cur = con.cursor()
    try:
        # Validate that the record belongs to this author
        cur.execute("SELECT 1 FROM milk_records WHERE id=%s AND author_id=%s", (record_id, author_id))
        if not cur.fetchone():
            return jsonify(success=False, message="Milk record not found under your center"), 404

        cur.execute("""
            INSERT INTO disputes (record_id, user_id, author_id, query_text, status)
            VALUES (%s,%s,%s,%s,'open')
        """, (record_id, user_id, author_id, query_text))
        con.commit()
        return jsonify(success=True, message="Dispute submitted successfully")
    except Exception as e:
        con.rollback()
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, message="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


@app.route("/get_disputes", methods=["GET"])
@role_required("admin")
def get_disputes():
    aid, err = get_admin_tenant_id(request.args.get("author_id"))
    if err:
        return err
    author_id = aid
    user_id = request.args.get("user_id")

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        if user_id:
            cur.execute("""
                SELECT d.id, d.record_id, d.user_id, u.user_name, d.query_text, d.status, 
                       d.resolution_note, d.created_at, d.resolved_at,
                       m.date AS record_date, m.shift AS record_shift, m.quantity AS record_qty, m.total_amount AS record_amt
                FROM disputes d
                JOIN users u ON d.user_id = u.user_id AND d.author_id = u.author_id
                JOIN milk_records m ON d.record_id = m.id AND d.author_id = m.author_id
                WHERE d.author_id=%s AND d.user_id=%s
                ORDER BY d.created_at DESC
            """, (author_id, user_id))
        else:
            cur.execute("""
                SELECT d.id, d.record_id, d.user_id, u.user_name, d.query_text, d.status, 
                       d.resolution_note, d.created_at, d.resolved_at,
                       m.date AS record_date, m.shift AS record_shift, m.quantity AS record_qty, m.total_amount AS record_amt
                FROM disputes d
                JOIN users u ON d.user_id = u.user_id AND d.author_id = u.author_id
                JOIN milk_records m ON d.record_id = m.id AND d.author_id = m.author_id
                WHERE d.author_id=%s
                ORDER BY d.created_at DESC
            """, (author_id,))

        return jsonify(success=True, data=cur.fetchall())
    except Exception as e:
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, message="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


@app.route("/resolve_dispute", methods=["POST"])
@role_required("admin")
def resolve_dispute():
    aid, err = get_admin_tenant_id()
    if err:
        return err
    data = request.json or {}
    dispute_id = data.get("dispute_id")
    resolution_note = clean_str(data.get("resolution_note"))

    if not all([dispute_id, resolution_note]):
        return jsonify(success=False, message="Missing dispute_id or resolution_note"), 400

    con = get_db()
    cur = con.cursor()
    try:
        from datetime import datetime
        now = datetime.now()
        cur.execute("""
            UPDATE disputes 
            SET status='resolved', resolution_note=%s, resolved_at=%s
            WHERE id=%s AND author_id=%s
        """, (resolution_note, now, dispute_id, aid))
        if cur.rowcount == 0:
            return jsonify(success=False, message="Dispute not found"), 404
        con.commit()
        return jsonify(success=True, message="Dispute marked as resolved")
    except Exception as e:
        con.rollback()
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, message="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


# ============================================================
# ✅ SMS SETTINGS UPDATE
# ============================================================
@app.route("/update_sms_settings", methods=["POST"])
@role_required("admin")
def update_sms_settings():
    data = request.json or {}
    aid, err = get_admin_tenant_id(data.get("author_id"))
    if err:
        return err
    author_id = aid
    enabled = 1 if data.get("sms_enabled") else 0

    if not author_id:
        return jsonify(success=False, message="Missing author_id"), 400

    con = get_db()
    cur = con.cursor()
    try:
        cur.execute("UPDATE authors SET sms_enabled=%s WHERE author_id=%s", (enabled, author_id))
        con.commit()
        return jsonify(success=True, message=f"SMS settings updated to {'enabled' if enabled else 'disabled'}")
    except Exception as e:
        con.rollback()
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, message="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


# ============================================================
# ✅ CENTER SETTINGS (ADVANCE CAP & CONFIGURATION)
# ============================================================
@app.route("/get_center_settings/<author_id>", methods=["GET"])
@role_required("admin")
def get_center_settings(author_id):
    aid, err = get_admin_tenant_id(author_id)
    if err:
        return err
    author_id = aid
    author_id = clean_str(author_id)
    if not author_id:
        return jsonify(success=False, message="Missing author_id"), 400

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT author_id, author_name, milk_center_name, advance_cap_percent, sms_enabled,
                   latitude, longitude
            FROM authors WHERE author_id=%s
        """, (author_id,))
        row = cur.fetchone()
        if not row:
            return jsonify(success=False, message="Center not found"), 404
        cap = float(row.get("advance_cap_percent") if row.get("advance_cap_percent") is not None else 50.0)
        lat = float(row["latitude"]) if row.get("latitude") is not None else None
        lng = float(row["longitude"]) if row.get("longitude") is not None else None
        return jsonify(success=True, data={
            "author_id": row["author_id"],
            "author_name": row["author_name"],
            "milk_center_name": row["milk_center_name"],
            "advance_cap_percent": cap,
            "sms_enabled": row.get("sms_enabled", 0),
            "latitude": lat,
            "longitude": lng
        })
    finally:
        cur.close()
        con.close()


@app.route("/update_center_settings", methods=["POST"])
@role_required("admin")
def update_center_settings():
    data = request.json or {}
    aid, err = get_admin_tenant_id(data.get("author_id"))
    if err:
        return err
    author_id = aid
    if not author_id:
        return jsonify(success=False, message="Missing author_id"), 400

    cap_val = data.get("advance_cap_percent")
    if cap_val is not None and str(cap_val).strip() != "":
        try:
            cap_val = float(cap_val)
            if cap_val < 0 or cap_val > 100:
                return jsonify(success=False, message="Advance cap must be between 0% and 100%"), 400
        except (ValueError, TypeError):
            return jsonify(success=False, message="Invalid advance cap value"), 400
    else:
        cap_val = None

    lat_val = data.get("latitude")
    lng_val = data.get("longitude")

    if lat_val is not None and str(lat_val).strip() != "":
        try:
            lat_val = float(lat_val)
            if lat_val < -90 or lat_val > 90:
                return jsonify(success=False, message="Latitude must be between -90 and 90"), 400
        except (ValueError, TypeError):
            return jsonify(success=False, message="Invalid latitude value"), 400
    else:
        lat_val = None

    if lng_val is not None and str(lng_val).strip() != "":
        try:
            lng_val = float(lng_val)
            if lng_val < -180 or lng_val > 180:
                return jsonify(success=False, message="Longitude must be between -180 and 180"), 400
        except (ValueError, TypeError):
            return jsonify(success=False, message="Invalid longitude value"), 400
    else:
        lng_val = None

    con = get_db()
    cur = con.cursor()
    try:
        updates = []
        params = []
        if cap_val is not None:
            updates.append("advance_cap_percent=%s")
            params.append(cap_val)
        if "latitude" in data:
            updates.append("latitude=%s")
            params.append(lat_val)
        if "longitude" in data:
            updates.append("longitude=%s")
            params.append(lng_val)

        if not updates:
            return jsonify(success=True, message="No changes provided")

        # Whitelist dynamic updates for SQL injection prevention
        ALLOWED_SETTINGS = {"advance_cap_percent=%s", "latitude=%s", "longitude=%s"}
        safe_updates = [u for u in updates if u in ALLOWED_SETTINGS]
        if not safe_updates:
            return jsonify(success=True, message="No changes provided")
        params.append(author_id)
        query_sql = "UPDATE authors SET " + ", ".join(safe_updates) + " WHERE author_id=%s"
        cur.execute(query_sql, tuple(params))
        con.commit()
        return jsonify(success=True, message="Center settings updated successfully")
    except Exception as e:
        con.rollback()
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, message="Something went wrong"), 500
    finally:
        cur.close()
        con.close()



# ============================================================
# ✅ PDF RECEIPT GENERATOR (REPORTLAB)
# ============================================================
from io import BytesIO
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

@app.route("/download_receipt/<record_id>")
@app.route("/download_receipt/<user_id>/<record_id>")
@login_required
def download_receipt(record_id, user_id=None):
    role = session.get("role")
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        if str(record_id).lower() in ("test", "test_receipt", "sample"):
            aid = session.get("author_id")
            cur.execute("SELECT author_name, milk_center_name, phone FROM authors WHERE author_id=%s", (aid,))
            author = cur.fetchone()
            center_name = author["milk_center_name"] if (author and author.get("milk_center_name")) else "Milk Collection Centre"
            center_phone = author["phone"] if (author and author.get("phone")) else ""
            record = {
                "id": "CALIBRATION-01",
                "author_id": aid,
                "date": datetime.now(),
                "shift": "Morning",
                "user_id": "M-101",
                "user_name": "Test Farmer (Printer Calibration)",
                "milk_type": "Cow",
                "quantity": 10.0,
                "fat": 4.20,
                "snf": 8.50,
                "clr": 28.0,
                "per_litre": 38.50,
                "total_amount": 385.00,
                "source": "PRINTER TEST",
                "created_at": datetime.now()
            }
        elif role in ("farmer", "user"):
            uid, aid, err = get_tenant_and_farmer()
            if err:
                return err
            cur.execute("SELECT * FROM milk_records WHERE id=%s AND author_id=%s AND user_id=%s", (record_id, aid, uid))
            record = cur.fetchone()
            if not record:
                return jsonify(success=False, message="Milk record not found"), 404
        else:
            aid, err = get_admin_tenant_id()
            if err:
                return err
            cur.execute("SELECT * FROM milk_records WHERE id=%s AND author_id=%s", (record_id, aid))
            record = cur.fetchone()
            if not record:
                return jsonify(success=False, message="Milk record not found"), 404
                
            # Fetch author details to print center name
            cur.execute("SELECT author_name, milk_center_name, phone FROM authors WHERE author_id=%s", (record["author_id"],))
            author = cur.fetchone()
            center_name = author["milk_center_name"] if (author and author["milk_center_name"]) else "Milk Collection Centre"
            center_phone = author["phone"] if author else ""
        
        # Build PDF using ReportLab
        buffer = BytesIO()
        # Create doc template with small thermal receipt size (3 inches x 5 inches)
        # 3 inches = 216 points, 5.5 inches = 396 points
        doc = SimpleDocTemplate(
            buffer,
            pagesize=(216, 396),
            rightMargin=10,
            leftMargin=10,
            topMargin=10,
            bottomMargin=10
        )
        
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'ReceiptTitle',
            parent=styles['Heading3'],
            alignment=1, # Center
            fontSize=11,
            leading=13,
            textColor=colors.HexColor('#1f4eaa')
        )
        sub_style = ParagraphStyle(
            'ReceiptSub',
            parent=styles['Normal'],
            alignment=1, # Center
            fontSize=7,
            leading=9,
            textColor=colors.HexColor('#64748b')
        )
        body_style = ParagraphStyle(
            'ReceiptBody',
            parent=styles['Normal'],
            fontSize=7.5,
            leading=10,
            textColor=colors.HexColor('#1e293b')
        )
        bold_body_style = ParagraphStyle(
            'ReceiptBoldBody',
            parent=body_style,
            fontName='Helvetica-Bold'
        )

        story = []
        
        # Header
        story.append(Paragraph(f"<b>{center_name}</b>", title_style))
        if center_phone:
            story.append(Paragraph(f"Phone: {center_phone}", sub_style))
        story.append(Paragraph("MILK COLLECTION RECEIPT", ParagraphStyle('ReceiptHeader', parent=sub_style, fontName='Helvetica-Bold', fontSize=8, spaceBefore=4, spaceAfter=8)))
        
        story.append(Spacer(1, 4))
        
        # Details grid
        rec_date = record["date"].strftime("%d-%b-%Y") if record["date"] else ""
        details_data = [
            [Paragraph("<b>Receipt No:</b>", body_style), Paragraph(str(record["id"]), body_style)],
            [Paragraph("<b>Date:</b>", body_style), Paragraph(f"{rec_date} ({record['shift']})", body_style)],
            [Paragraph("<b>Supplier:</b>", body_style), Paragraph(f"{record['user_id']} - {record['user_name']}", body_style)],
            [Paragraph("<b>Milk Type:</b>", body_style), Paragraph(record["milk_type"] or "Cow", body_style)],
        ]
        
        details_table = Table(details_data, colWidths=[65, 131])
        details_table.setStyle(TableStyle([
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('BOTTOMPADDING', (0,0), (-1,-1), 1),
            ('TOPPADDING', (0,0), (-1,-1), 1),
        ]))
        story.append(details_table)
        story.append(Spacer(1, 8))
        
        # Grid parameters table
        param_data = [
            [Paragraph("<b>Parameter</b>", bold_body_style), Paragraph("<b>Value</b>", bold_body_style)],
            [Paragraph("Quantity", body_style), Paragraph(f"{float(record['quantity'] or 0.0):.2f} Ltr", body_style)],
            [Paragraph("Fat %", body_style), Paragraph(f"{float(record['fat'] or 0.0):.1f}%", body_style)],
            [Paragraph("CLR", body_style), Paragraph(f"{float(record['clr'] or 0.0):.1f}", body_style)],
            [Paragraph("SNF %", body_style), Paragraph(f"{float(record['snf'] or 0.0):.2f}%", body_style)],
            [Paragraph("Rate / Ltr", body_style), Paragraph(f"Rs. {float(record['per_litre'] or 0.0):.2f}", body_style)],
            [Paragraph("<b>Total Payout</b>", bold_body_style), Paragraph(f"<b>Rs. {float(record['total_amount'] or 0.0):.2f}</b>", bold_body_style)]
        ]
        
        param_table = Table(param_data, colWidths=[100, 96])
        param_table.setStyle(TableStyle([
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('BOTTOMPADDING', (0,0), (-1,-1), 3),
            ('TOPPADDING', (0,0), (-1,-1), 3),
            ('LINEBELOW', (0,0), (-1,0), 0.75, colors.HexColor('#cbd5e1')),
            ('LINEABOVE', (0,-1), (-1,-1), 0.75, colors.HexColor('#94a3b8')),
            ('BACKGROUND', (0,-1), (-1,-1), colors.HexColor('#f8fafc')),
        ]))
        story.append(param_table)
        
        story.append(Spacer(1, 12))
        story.append(Paragraph("Thank you for your supply!", ParagraphStyle('ReceiptFooter', parent=sub_style, fontSize=7, alignment=1)))
        
        doc.build(story)
        buffer.seek(0)
        
        return send_file(
            buffer,
            as_attachment=True,
            download_name=f"milk_receipt_{record_id}.pdf",
            mimetype="application/pdf"
        )
        
    except Exception as e:
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, message="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


# ============================================================
# SMART ID & ACCOUNTING EXPORT ENDPOINTS
# ============================================================

@app.route("/get_user_by_rfid")
@role_required("admin")
def get_user_by_rfid():
    rfid_tag = request.args.get("rfid_tag", "").strip()
    author_id = session.get("author_id") # Strictly scoped
    if not rfid_tag:
        return jsonify(success=False, message="rfid_tag is required"), 400

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT user_id, user_name, phone, aadhar_no, aadhar_enc, aadhar_last4,
                   bank_account_no, ifsc_code, bank_name, rfid_tag
            FROM users
            WHERE rfid_tag=%s AND author_id=%s
            LIMIT 1
        """, (rfid_tag, author_id))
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
        cur.execute("""
            SELECT id, aadhar_no, aadhar_enc, aadhar_last4, bank_account_no, ifsc_code, bank_name
            FROM users
            WHERE user_id=%s AND author_id=%s
        """, (user_id, author_id))
        existing = cur.fetchone()
        if not existing:
            return jsonify(success=False, message="User not found"), 404

        updates = ["user_name=%s", "phone=%s", "rfid_tag=%s"]
        params = [name, phone, rfid_tag]

        # Password handling: only update if explicitly provided
        if raw_password and raw_password.strip():
            is_valid, msg = validate_password_security(raw_password)
            if not is_valid:
                return jsonify(success=False, message=msg), 400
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



def sanitize_csv_cell(val):
    if val is None:
        return ""
    s = str(val)
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{s}"
    return s

def escape_xml_val(val):
    if val is None:
        return ""
    return xml_sax.escape(str(val), {'"': "&quot;", "'": "&apos;"})

def compute_member_financial_balance(cur, author_id, user_id, from_date=None, to_date=None):
    """
    Authoritative shared financial balance calculation across passbook, ledger, and payouts.
    """
    params = [author_id, user_id]
    date_filter = ""
    if from_date:
        date_filter += " AND date >= %s"
        params.append(from_date)
    if to_date:
        date_filter += " AND date <= %s"
        params.append(to_date)

    # 1. Milk earnings (Credits)
    cur.execute(f"""
        SELECT
            COALESCE(SUM(total_amount), 0) AS total_milk,
            COALESCE(SUM(CASE WHEN payment_status != 'Paid' THEN total_amount ELSE 0 END), 0) AS pending_payout,
            COALESCE(SUM(CASE WHEN payment_status = 'Paid' THEN total_amount ELSE 0 END), 0) AS settled_payout
        FROM milk_records
        WHERE author_id = %s AND user_id = %s {date_filter}
    """, params)
    m_row = cur.fetchone() or {}
    total_milk = Decimal(str(m_row.get("total_milk") or "0.00"))
    pending_payout = Decimal(str(m_row.get("pending_payout") or "0.00"))
    settled_payout = Decimal(str(m_row.get("settled_payout") or "0.00"))

    # 2. Feed purchases (Debits)
    cur.execute(f"""
        SELECT COALESCE(SUM(amount), 0) AS total_feed
        FROM feed_details
        WHERE author_id = %s AND user_id = %s {date_filter}
    """, params)
    total_feed = Decimal(str((cur.fetchone() or {}).get("total_feed") or "0.00"))

    # 3. Payouts (Direct disbursements)
    cur.execute(f"""
        SELECT COALESCE(SUM(amount), 0) AS total_payouts
        FROM payouts
        WHERE author_id = %s AND user_id = %s {date_filter}
    """, params)
    total_payouts = Decimal(str((cur.fetchone() or {}).get("total_payouts") or "0.00"))

    net_balance = total_milk - total_feed - total_payouts

    return {
        "milk_credits": total_milk,
        "feed_debits": total_feed,
        "payouts_settled": total_payouts,
        "pending_payout": pending_payout,
        "settled_payout": settled_payout + total_payouts,
        "net_balance": net_balance
    }

@app.route("/export_accounting")
@role_required("admin")
def export_accounting():
    author_id = session.get("author_id")
    format_type = request.args.get("format", "zoho").lower()
    from_date = request.args.get("from_date", "").strip()
    to_date = request.args.get("to_date", "").strip()

    if not author_id or not from_date or not to_date:
        return jsonify(success=False, message="Missing required parameters"), 400

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT user_id, user_name, date, shift, milk_type, quantity, per_litre, total_amount
            FROM milk_records
            WHERE author_id=%s AND date BETWEEN %s AND %s
            ORDER BY date, shift
        """, (author_id, from_date, to_date))
        milk_records = cur.fetchall()

        cur.execute("""
            SELECT user_id, date, feed_type, quantity, amount
            FROM feed_details
            WHERE author_id=%s AND date BETWEEN %s AND %s
            ORDER BY date
        """, (author_id, from_date, to_date))
        feed_records = cur.fetchall()

        def format_date_tally(d):
            from datetime import date, datetime
            if isinstance(d, (date, datetime)):
                return d.strftime("%Y%m%d")
            return str(d).replace("-", "").replace("/", "")

        def format_date_ref(d):
            from datetime import date, datetime
            if isinstance(d, (date, datetime)):
                return d.strftime("%d%m%y")
            return str(d).replace("-", "")[-6:]

        def format_date_iso(d):
            from datetime import date, datetime
            if isinstance(d, (date, datetime)):
                return d.strftime("%Y-%m-%d")
            return str(d)

        if format_type == "tally":
            xml_lines = [
                '<?xml version="1.0" encoding="UTF-8"?>',
                '<ENVELOPE>',
                '  <HEADER>',
                '    <TALLYREQUEST>Import Data</TALLYREQUEST>',
                '  </HEADER>',
                '  <BODY>',
                '    <IMPORTDATA>',
                '      <REQUESTDESC>',
                '        <REPORTNAME>Vouchers</REPORTNAME>',
                '      </REQUESTDESC>',
                '      <REQUESTDATA>'
            ]
            
            import html
            def xml_esc(val):
                return html.escape(str(val or ""), quote=True)

            for r in milk_records:
                xml_lines.extend([
                    '        <TALLYMESSAGE xmlns:UDF="TallyUDF">',
                    '          <VOUCHER VCHTYPE="Payment" ACTION="Create" OBJVIEW="Accounting Voucher View">',
                    f'            <DATE>{format_date_tally(r["date"])}</DATE>',
                    f'            <VOUCHERNUMBER>MILK-{xml_esc(r["user_id"])}-{format_date_ref(r["date"])}-{xml_esc(r["shift"])}</VOUCHERNUMBER>',
                    '            <PARTYLEDGERNAME>Milk Purchase</PARTYLEDGERNAME>',
                    '            <ALLLEDGERENTRIES.LIST>',
                    '              <LEDGERNAME>Milk Purchase</LEDGERNAME>',
                    '              <ISDEEMEDPOSITIVE>Yes</ISDEEMEDPOSITIVE>',
                    f'              <AMOUNT>-{r["total_amount"]}</AMOUNT>',
                    '            </ALLLEDGERENTRIES.LIST>',
                    '            <ALLLEDGERENTRIES.LIST>',
                    f'              <LEDGERNAME>Farmer - {xml_esc(r["user_name"])} ({xml_esc(r["user_id"])})</LEDGERNAME>',
                    '              <ISDEEMEDPOSITIVE>No</ISDEEMEDPOSITIVE>',
                    f'              <AMOUNT>{r["total_amount"]}</AMOUNT>',
                    '            </ALLLEDGERENTRIES.LIST>',
                    '          </VOUCHER>',
                    '        </TALLYMESSAGE>'
                ])

            for r in feed_records:
                xml_lines.extend([
                    '        <TALLYMESSAGE xmlns:UDF="TallyUDF">',
                    '          <VOUCHER VCHTYPE="Sales" ACTION="Create" OBJVIEW="Accounting Voucher View">',
                    f'            <DATE>{format_date_tally(r["date"])}</DATE>',
                    f'            <VOUCHERNUMBER>FEED-{r["user_id"]}-{format_date_ref(r["date"])}</VOUCHERNUMBER>',
                    '            <PARTYLEDGERNAME>Feed Sales</PARTYLEDGERNAME>',
                    '            <ALLLEDGERENTRIES.LIST>',
                    f'              <LEDGERNAME>Farmer ({r["user_id"]})</LEDGERNAME>',
                    '              <ISDEEMEDPOSITIVE>Yes</ISDEEMEDPOSITIVE>',
                    f'              <AMOUNT>-{r["amount"]}</AMOUNT>',
                    '            </ALLLEDGERENTRIES.LIST>',
                    '            <ALLLEDGERENTRIES.LIST>',
                    '              <LEDGERNAME>Feed Sales</LEDGERNAME>',
                    '              <ISDEEMEDPOSITIVE>No</ISDEEMEDPOSITIVE>',
                    f'              <AMOUNT>{r["amount"]}</AMOUNT>',
                    '            </ALLLEDGERENTRIES.LIST>',
                    '          </VOUCHER>',
                    '        </TALLYMESSAGE>'
                ])
                
            xml_lines.extend([
                '      </REQUESTDATA>',
                '    </IMPORTDATA>',
                '  </BODY>',
                '</ENVELOPE>'
            ])
            
            xml_data = "\n".join(xml_lines).encode("utf-8")
            return send_file(io.BytesIO(xml_data), mimetype="text/xml", as_attachment=True, download_name="tally_export.xml")
            
        else:
            def sanitize_csv_cell(val):
                s = str(val or "")
                if s.startswith(("=", "+", "-", "@")):
                    return "'" + s
                return s

            rows = []
            for r in milk_records:
                rows.append({
                    "Date": format_date_iso(r["date"]),
                    "Type": "Milk Purchase",
                    "Reference Number": sanitize_csv_cell(f'MILK-{r["user_id"]}-{format_date_ref(r["date"])}-{r["shift"]}'),
                    "Contact Name": sanitize_csv_cell(f'{r["user_name"]} ({r["user_id"]})'),
                    "Quantity": r["quantity"],
                    "Rate": r["per_litre"],
                    "Amount": r["total_amount"],
                    "Account": "Milk Purchase Account",
                    "Description": f'Milk Collection {r["milk_type"]} - {r["shift"]}'
                })
            for r in feed_records:
                qty = float(r["quantity"]) if r["quantity"] else 0.0
                amt = float(r["amount"]) if r["amount"] else 0.0
                rows.append({
                    "Date": format_date_iso(r["date"]),
                    "Type": "Feed Sale",
                    "Reference Number": f'FEED-{r["user_id"]}-{format_date_ref(r["date"])}',
                    "Contact Name": f'Farmer ({r["user_id"]})',
                    "Quantity": qty,
                    "Rate": amt/qty if qty else 0.0,
                    "Amount": amt,
                    "Account": "Feed Sales Account",
                    "Description": f'Feed Sale - {r["feed_type"]}'
                })
            
            df = pd.DataFrame(rows)
            csv_data = df.to_csv(index=False).encode("utf-8")
            return send_file(io.BytesIO(csv_data), mimetype="text/csv", as_attachment=True, download_name="zoho_export.csv")
    finally:
        cur.close()
        con.close()


@app.route("/generate_gst_invoice/<int:record_id>")
@role_required("admin")
def generate_gst_invoice(record_id):
    aid, err = get_admin_tenant_id()
    if err:
        return err
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT fd.id, fd.date, fd.feed_type, fd.quantity, fd.amount, fd.user_id,
                   u.user_name, u.phone,
                   a.milk_center_name, a.author_name
            FROM feed_details fd
            JOIN users u ON fd.user_id = u.user_id AND fd.author_id = u.author_id
            JOIN authors a ON fd.author_id = a.author_id
            WHERE fd.id = %s AND fd.author_id = %s
        """, (record_id, aid))
        record = cur.fetchone()
        if not record:
            return jsonify(success=False, message="Record not found"), 404

        from reportlab.lib.pagesizes import letter
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors

        pdf_buffer = io.BytesIO()
        doc = SimpleDocTemplate(pdf_buffer, pagesize=letter,
                                rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
        story = []
        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            'InvoiceTitle',
            parent=styles['Heading1'],
            fontSize=24,
            leading=28,
            textColor=colors.HexColor("#1e3a8a"),
            alignment=0,
            spaceAfter=12
        )

        # Header Info Table
        total_amount = float(record["amount"])
        base_value = total_amount / 1.05
        gst_amount = total_amount - base_value
        cgst = gst_amount / 2
        sgst = gst_amount / 2

        header_data = [
            [Paragraph(f"<b>TAX INVOICE</b>", title_style), Paragraph(f"Invoice No: GST-{record['id']}<br/>Date: {record['date']}", styles['Normal'])],
            [Paragraph(f"<b>Seller:</b><br/>{record['milk_center_name']}<br/>GSTIN: 37AAAAA0000A1Z5<br/>Operator: {record['author_name']}", styles['Normal']),
             Paragraph(f"<b>Customer:</b><br/>{record['user_name']}<br/>ID: {record['user_id']}<br/>Phone: {record['phone']}", styles['Normal'])]
        ]

        t_header = Table(header_data, colWidths=[270, 270])
        t_header.setStyle(TableStyle([
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('BOTTOMPADDING', (0,0), (-1,-1), 10),
        ]))
        story.append(t_header)
        story.append(Spacer(1, 15))

        # Items Table
        qty_val = float(record['quantity']) if record['quantity'] else 0.0
        items_data = [
            ["Description", "HSN/SAC", "Qty", "Unit Price", "CGST (2.5%)", "SGST (2.5%)", "Total (INR)"],
            [
                record['feed_type'],
                "2309",
                f"{qty_val:.2f} kg",
                f"{base_value/qty_val:.2f}" if qty_val else "0.00",
                f"{cgst:.2f}",
                f"{sgst:.2f}",
                f"{total_amount:.2f}"
            ],
            ["Total", "", "", "", f"{cgst:.2f}", f"{sgst:.2f}", f"{total_amount:.2f}"]
        ]

        t_items = Table(items_data, colWidths=[140, 60, 60, 70, 70, 70, 70])
        t_items.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#1e3a8a")),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0,0), (-1,-1), 8),
            ('TOPPADDING', (0,0), (-1,-1), 8),
            ('GRID', (0,0), (-1,-1), 0.5, colors.grey),
            ('FONTNAME', (0,-1), (-1,-1), 'Helvetica-Bold'),
            ('BACKGROUND', (0,-1), (-1,-1), colors.HexColor("#f1f5f9")),
        ]))
        story.append(t_items)
        story.append(Spacer(1, 30))

        story.append(Paragraph("<b>Declaration:</b> We declare that this invoice shows the actual price of the goods described and that all particulars are true and correct.", styles['Normal']))
        story.append(Spacer(1, 15))
        story.append(Paragraph("This is a computer-generated document and requires no physical signature.", styles['Normal']))

        doc.build(story)
        pdf_buffer.seek(0)
        return send_file(pdf_buffer, mimetype="application/pdf", as_attachment=True, download_name=f"invoice_{record_id}.pdf")
    except Exception as e:
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, message="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


# ============================================================
# FEED TYPE & AUTO-USER ID ENDPOINTS
# ============================================================

@app.route("/get_next_user_id/<author_id>")
@role_required("admin")
def get_next_user_id(author_id):
    aid, err = get_admin_tenant_id(author_id)
    if err:
        return err
    author_id = aid
    con = get_db()
    cur = con.cursor()
    try:
        cur.execute("SELECT COUNT(*) FROM users WHERE author_id=%s", (author_id,))
        count = cur.fetchone()[0]
        next_id = f"MH-{(1001 + count)}"
        exists = True
        while exists:
            cur.execute("SELECT user_id FROM users WHERE user_id=%s AND author_id=%s", (next_id, author_id))
            if cur.fetchone():
                count += 1
                next_id = f"MH-{(1001 + count)}"
            else:
                exists = False
        return jsonify(success=True, next_user_id=next_id)
    finally:
        cur.close()
        con.close()


@app.route("/get_feed_types/<author_id>")
@role_required("farmer")
def get_feed_types(author_id):
    if session.get("author_id") and str(author_id).strip() != str(session.get("author_id")).strip():
        return jsonify(success=False, error="Forbidden: Cross-tenant access denied"), 403
    author_id = session.get("author_id") or author_id
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT id, feed_name, feed_type,
                   COALESCE(stock_quantity, 0) AS stock_quantity,
                   COALESCE(unit_price, 0.0) AS unit_price
            FROM feed_types
            WHERE author_id=%s
            ORDER BY feed_name
        """, (author_id,))
        rows = cur.fetchall()
        for r in rows:
            if r.get("stock_quantity") is not None:
                r["stock_quantity"] = float(Decimal(str(r["stock_quantity"])))
            if r.get("unit_price") is not None:
                r["unit_price"] = float(Decimal(str(r["unit_price"])))
        return jsonify(success=True, feed_types=rows)
    finally:
        cur.close()
        con.close()


@app.route("/add_feed_type", methods=["POST"])
@role_required("admin")
def add_feed_type():
    data = request.json or {}
    aid, err = get_admin_tenant_id(data.get("author_id"))
    if err:
        return err
    author_id = aid
    feed_name = clean_str(data.get("feed_name"))
    feed_type = clean_str(data.get("feed_type"))
    stock_qty = clean_float(data.get("stock_quantity"), default=100.0)
    unit_price = clean_float(data.get("unit_price"), default=0.0)

    if not all([author_id, feed_name, feed_type]):
        return jsonify(success=False, message="Author ID, Feed Name, and Feed Type are required"), 400

    con = get_db()
    cur = con.cursor()
    try:
        cur.execute("""
            INSERT INTO feed_types (author_id, feed_name, feed_type, stock_quantity, unit_price)
            VALUES (%s, %s, %s, %s, %s)
        """, (author_id, feed_name, feed_type, stock_qty, unit_price))
        con.commit()
        return jsonify(success=True, message="Feed type added successfully")
    finally:
        cur.close()
        con.close()


@app.route("/update_feed_stock", methods=["POST"])
@role_required("admin")
def update_feed_stock():
    data = request.json or {}
    aid, err = get_admin_tenant_id(data.get("author_id"))
    if err:
        return err
    author_id = aid
    feed_id = data.get("feed_id")
    stock_qty = clean_float(data.get("stock_quantity"), default=0.0)
    unit_price = data.get("unit_price")

    if not author_id or not feed_id:
        return jsonify(success=False, message="author_id and feed_id required"), 400

    con = get_db()
    cur = con.cursor()
    try:
        if unit_price is not None:
            price_val = clean_float(unit_price, default=0.0)
            cur.execute("""
                UPDATE feed_types SET stock_quantity=%s, unit_price=%s WHERE id=%s AND author_id=%s
            """, (stock_qty, price_val, feed_id, author_id))
        else:
            cur.execute("""
                UPDATE feed_types SET stock_quantity=%s WHERE id=%s AND author_id=%s
            """, (stock_qty, feed_id, author_id))
        con.commit()
        return jsonify(success=True, message="Feed stock updated successfully")
    finally:
        cur.close()
        con.close()


@app.route("/delete_feed_type/<int:id>", methods=["POST", "DELETE"])
@role_required("admin")
def delete_feed_type(id):
    req_aid = (request.json or {}).get("author_id") if request.is_json else request.args.get("author_id")
    aid, err = get_admin_tenant_id(req_aid)
    if err:
        return err
    author_id = aid

    con = get_db()
    cur = con.cursor()
    try:
        cur.execute("DELETE FROM feed_types WHERE id=%s AND author_id=%s", (id, author_id))
        if cur.rowcount == 0:
            return jsonify(success=False, message="Feed type not found"), 404
        con.commit()
        return jsonify(success=True, message="Feed type deleted successfully")
    finally:
        cur.close()
        con.close()

@app.route("/delete_feed_record/<int:record_id>", methods=["POST", "DELETE"])
@role_required("admin")
def delete_feed_record(record_id):
    aid, err = get_admin_tenant_id()
    if err:
        return err
    con = get_db()
    cur = con.cursor()
    try:
        cur.execute("DELETE FROM feed_details WHERE id=%s AND author_id=%s", (record_id, aid))
        con.commit()
        if cur.rowcount == 0:
            return jsonify(success=False, message="Feed record not found"), 404
        return jsonify(success=True, message="Feed record deleted successfully")
    except Exception as e:
        con.rollback()
        return jsonify(success=False, message=str(e)), 500
    finally:
        cur.close()
        con.close()



# ============================================================
# SERVER-SIDE RATE CALCULATION (with INC incentive support)
# ============================================================
def calc_rate(milk_type, fat, snf, author_id=None, con=None):
    """
    Pure rate calculation helper:
    Given milk_type, fat, and snf (and author_id/connection),
    look up rate_charts and return per_litre price (float).
    TS = round(fat * 0.25 + snf, 3)
    """
    fat = clean_float(fat, 0.0)
    snf = clean_float(snf, 0.0)
    milk_type = clean_str(milk_type) or "Cow"
    ts = round(fat * 0.25 + snf, 3)

    close_con = False
    if con is None:
        con = get_db()
        close_con = True

    cur = con.cursor(dictionary=True)
    try:
        # Find slab where ts1 <= ts <= ts2
        cur.execute("""
            SELECT kgfat, rate_inc
            FROM rate_charts
            WHERE author_id=%s AND milk_type=%s AND ts1 <= %s AND ts2 >= %s
            ORDER BY ts1 DESC
            LIMIT 1
        """, (author_id, milk_type, ts, ts))
        slab = cur.fetchone()

        if not slab:
            # Fallback to nearest slab
            cur.execute("""
                SELECT kgfat, rate_inc
                FROM rate_charts
                WHERE author_id=%s AND milk_type=%s
                ORDER BY ABS(ts1 - %s) ASC
                LIMIT 1
            """, (author_id, milk_type, ts))
            slab = cur.fetchone()

        if not slab:
            return 0.0

        kgfat = float(slab["kgfat"] or 0)
        rate_inc = float(slab["rate_inc"] or 0)

        base_rate = round(kgfat * fat, 2)
        incentive = round(rate_inc * fat, 2) if rate_inc > 0 else 0.0
        return round(base_rate + incentive, 2)
    finally:
        cur.close()
        if close_con:
            con.close()


def first_gain(calc_rate_fn, milk_type, fat, snf, dim, step=0.1, max_steps=10):
    base = calc_rate_fn(milk_type, fat, snf)
    for i in range(1, max_steps + 1):
        d = round(i * step, 2)
        r = calc_rate_fn(milk_type,
                         fat + (d if dim == "fat" else 0),
                         snf + (d if dim == "snf" else 0))
        if r > base:
            return {"dim": dim, "need": d, "gain_per_litre": round(r - base, 2)}
    return None


@app.route("/calculate_rate", methods=["POST"])
@role_required("admin")
def calculate_rate():
    """
    Given fat, snf, milk_type and author_id, look up the rate chart and
    return per_litre rate (including INC incentive if rate_inc > 0).
    TS = fat * 0.25 + snf (standard formula used by most dairies)
    """
    data = request.json or {}
    aid, err = get_admin_tenant_id(data.get("author_id"))
    if err:
        return err
    author_id = aid
    milk_type = clean_str(data.get("milk_type") or "Cow")
    fat = clean_float(data.get("fat"), 0.0)
    snf = clean_float(data.get("snf"), 0.0)
    quantity = clean_float(data.get("quantity"), 1.0)

    if not author_id:
        return jsonify(success=False, message="Missing author_id"), 400

    ts = round(fat * 0.25 + snf, 3)

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT kgfat, rate_inc
            FROM rate_charts
            WHERE author_id=%s AND milk_type=%s AND ts1 <= %s AND ts2 >= %s
            ORDER BY ts1 DESC
            LIMIT 1
        """, (author_id, milk_type, ts, ts))
        slab = cur.fetchone()

        if not slab:
            cur.execute("""
                SELECT kgfat, rate_inc
                FROM rate_charts
                WHERE author_id=%s AND milk_type=%s
                ORDER BY ABS(ts1 - %s) ASC
                LIMIT 1
            """, (author_id, milk_type, ts))
            slab = cur.fetchone()

        if not slab:
            return jsonify(success=False, message="No rate chart configured for this milk type"), 404

        kgfat = float(slab["kgfat"] or 0)
        rate_inc = float(slab["rate_inc"] or 0)

        base_rate = round(kgfat * fat, 2)
        incentive = round(rate_inc * fat, 2) if rate_inc > 0 else 0.0
        per_litre = round(base_rate + incentive, 2)
        total_amount = round(per_litre * quantity, 2)

        return jsonify(
            success=True,
            ts=ts,
            kgfat=kgfat,
            rate_inc=rate_inc,
            base_rate=base_rate,
            incentive_applied=incentive,
            per_litre=per_litre,
            total_amount=total_amount
        )
    finally:
        cur.close()
        con.close()


# ============================================================
# VALIDATE MILK ENTRY (soft validation for FAT/CLR/SNF)
# ============================================================
@app.route("/validate_milk_entry", methods=["POST"])
@role_required("admin")
def validate_milk_entry():
    """
    Validates milk reading values and returns warning flags.
    These are soft warnings — the caller decides whether to block or allow.
    """
    data = request.json or {}
    aid, err = get_admin_tenant_id(data.get("author_id"))
    if err:
        return err
    author_id = aid
    user_id = clean_str(data.get("user_id"))
    input_date = clean_str(data.get("date"))
    shift = clean_str(data.get("shift"))
    
    fat = clean_float(data.get("fat"), None)
    clr = clean_float(data.get("clr"), None)
    snf = clean_float(data.get("snf"), None)
    quantity = clean_float(data.get("quantity"), None)
    milk_type = clean_str(data.get("milk_type") or "Cow")

    warnings = []

    # FAT range checks (Absolute limits)
    if fat is not None:
        if milk_type == "Cow":
            if fat < 3.0:
                warnings.append({"field": "fat", "severity": "error", "message": f"Cow FAT {fat}% is very low (expected >= 3.0%). Possible adulteration."})
            elif fat > 6.5:
                warnings.append({"field": "fat", "severity": "warning", "message": f"Cow FAT {fat}% is unusually high."})
        else:  # Buffalo
            if fat < 5.0:
                warnings.append({"field": "fat", "severity": "error", "message": f"Buffalo FAT {fat}% is very low (expected >= 5.0%)."})
            elif fat > 9.5:
                warnings.append({"field": "fat", "severity": "warning", "message": f"Buffalo FAT {fat}% is unusually high."})

    # CLR range checks
    if clr is not None:
        if clr < 0:
            warnings.append({"field": "clr", "severity": "error", "message": f"Negative CLR ({clr}) detected. Indicates serious adulteration or meter fault."})
        elif clr < 24:
            warnings.append({"field": "clr", "severity": "error", "message": f"CLR {clr} is below minimum (24). Likely water adulteration."})
        elif clr > 40:
            warnings.append({"field": "clr", "severity": "warning", "message": f"CLR {clr} is unusually high (>40)."})

    # SNF range checks
    if snf is not None:
        if snf < 7.0:
            warnings.append({"field": "snf", "severity": "warning", "message": f"SNF {snf}% is below minimum acceptable (7.0%)."})
        elif snf > 10.5:
            warnings.append({"field": "snf", "severity": "warning", "message": f"SNF {snf}% is unusually high."})

    # Quantity checks
    if quantity is not None:
        if quantity <= 0:
            warnings.append({"field": "quantity", "severity": "error", "message": "Quantity must be greater than 0."})
        elif quantity > 200:
            warnings.append({"field": "quantity", "severity": "warning", "message": f"Quantity {quantity}L seems very high for a single entry."})

    # ML & Database Checks (Duplicates and Historical Baseline)
    if author_id and user_id and input_date and shift:
        from datetime import datetime
        import math
        try:
            today = datetime.strptime(input_date, "%Y-%m-%d").date()
        except:
            from datetime import date
            today = date.today()
            
        con = get_db()
        try:
            with con.cursor(dictionary=True) as cur:
                # 1. Duplicate Check Removed per user request

                # 2. Historical Baseline Check
                cur.execute("""
                    SELECT fat, clr, snf, quantity FROM milk_records
                    WHERE author_id=%s AND user_id=%s AND milk_type=%s
                    ORDER BY date DESC, shift DESC LIMIT 15
                """, (author_id, user_id, milk_type))
                history = cur.fetchall()
                
                if len(history) >= 3:
                    # Calculate Means (cast to float to avoid decimal/float type errors)
                    h_fat = [float(r["fat"]) for r in history if r["fat"] is not None]
                    h_clr = [float(r["clr"]) for r in history if r["clr"] is not None]
                    h_snf = [float(r["snf"]) for r in history if r["snf"] is not None]
                    h_qty = [float(r["quantity"]) for r in history if r["quantity"] is not None]
                    
                    def calc_stats(vals):
                        if not vals: return 0, 0
                        mean = sum(vals) / len(vals)
                        variance = sum((x - mean) ** 2 for x in vals) / len(vals)
                        return mean, math.sqrt(variance)
                        
                    m_fat, std_fat = calc_stats(h_fat)
                    m_clr, std_clr = calc_stats(h_clr)
                    m_qty, std_qty = calc_stats(h_qty)
                    
                    # Prevent zero standard deviation logic issues
                    std_fat = max(std_fat, 0.2)
                    std_clr = max(std_clr, 0.5)
                    std_qty = max(std_qty, 1.0)
                    
                    if quantity is not None and m_qty > 0:
                        if abs(quantity - m_qty) > (3 * std_qty):
                            warnings.append({"field": "quantity", "severity": "warning", "message": f"Anomalous Qty: {quantity}L is far from farmer's normal average ({m_qty:.1f}L)."})

                    if fat is not None and clr is not None and m_fat > 0 and m_clr > 0:
                        fat_drop = m_fat - fat
                        clr_drop = m_clr - clr
                        
                        # AI Fraud Signatures
                        if fat_drop > (1.5 * std_fat) and clr_drop > (1.5 * std_clr):
                            warnings.append({"field": "general", "severity": "error", "message": f"FRAUD ALERT: Water Dilution Signature detected! (FAT and CLR dropped significantly below normal baseline)."})
                        elif fat_drop > (1.5 * std_fat) and clr_drop <= (0.5 * std_clr):
                            warnings.append({"field": "general", "severity": "error", "message": f"FRAUD ALERT: Skimming Signature detected! (FAT dropped significantly while CLR remains normal)."})
                        elif fat_drop > (2.5 * std_fat):
                            warnings.append({"field": "fat", "severity": "warning", "message": f"Anomaly: FAT {fat}% is much lower than historical average ({m_fat:.2f}%)."})

        finally:
            con.close()

    has_errors = any(w["severity"] == "error" for w in warnings)
    return jsonify(success=True, warnings=warnings, has_errors=has_errors)


# ============================================================
# DAILY REGISTER — shift/date-wise summary
# ============================================================
@app.route("/daily_register", methods=["GET"])
@role_required("admin")
def daily_register():
    """
    Returns all milk records for a given date (and optional shift/milk_type),
    grouped with per-member totals and shift-wise summary rows.
    """
    aid, err = get_admin_tenant_id(request.args.get("author_id"))
    if err:
        return err
    author_id = aid
    reg_date = request.args.get("date", "").strip()
    shift = request.args.get("shift", "").strip().upper()
    milk_type = request.args.get("milk_type", "").strip()

    if not author_id or not reg_date:
        return jsonify(success=False, message="author_id and date are required"), 400

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        query = """
            SELECT
                mr.id,
                mr.user_id,
                mr.user_name,
                u.collection_agent,
                mr.shift,
                mr.milk_type,
                mr.quantity,
                mr.fat,
                mr.snf,
                mr.clr,
                mr.ts_value,
                mr.per_litre,
                mr.incentive_applied,
                mr.total_amount,
                mr.payment_status,
                mr.payment_utr,
                mr.source,
                mr.override_reason
            FROM milk_records mr
            LEFT JOIN users u ON mr.user_id = u.user_id AND mr.author_id = u.author_id
            WHERE mr.author_id = %s AND mr.date = %s
        """
        params = [author_id, reg_date]

        if shift:
            query += " AND mr.shift = %s"
            params.append(shift)
        if milk_type:
            query += " AND mr.milk_type = %s"
            params.append(milk_type)

        query += " ORDER BY mr.shift ASC, mr.user_id ASC"
        cur.execute(query, params)
        records = cur.fetchall()

        # ── Build shift-wise summary ─────────────────────────────────────────
        from collections import defaultdict
        shift_groups = defaultdict(list)
        for r in records:
            shift_groups[r["shift"]].append(r)

        shift_summaries = []
        for sh, rows in shift_groups.items():
            total_qty = sum(float(r["quantity"] or 0) for r in rows)
            total_amt = sum(float(r["total_amount"] or 0) for r in rows)
            fats = [float(r["fat"]) for r in rows if r["fat"]]
            snfs = [float(r["snf"]) for r in rows if r["snf"]]
            avg_fat = round(sum(fats) / len(fats), 2) if fats else 0.0
            avg_snf = round(sum(snfs) / len(snfs), 2) if snfs else 0.0
            shift_summaries.append({
                "shift": sh,
                "member_count": len(rows),
                "total_qty": round(total_qty, 2),
                "avg_fat": avg_fat,
                "avg_snf": avg_snf,
                "total_amount": round(total_amt, 2)
            })

        # ── Grand total ──────────────────────────────────────────────────────
        grand_qty = sum(float(r["quantity"] or 0) for r in records)
        grand_amt = sum(float(r["total_amount"] or 0) for r in records)
        all_fats = [float(r["fat"]) for r in records if r["fat"]]
        all_snfs = [float(r["snf"]) for r in records if r["snf"]]

        return jsonify(
            success=True,
            date=reg_date,
            records=records,
            shift_summaries=shift_summaries,
            grand_total={
                "member_count": len(records),
                "total_qty": round(grand_qty, 2),
                "avg_fat": round(sum(all_fats) / len(all_fats), 2) if all_fats else 0.0,
                "avg_snf": round(sum(all_snfs) / len(all_snfs), 2) if all_snfs else 0.0,
                "total_amount": round(grand_amt, 2)
            }
        )
    except Exception as e:
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, message="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


# ============================================================
# MEMBER LEDGER — running history per member across dates
# ============================================================
@app.route("/member_ledger/<user_id>", methods=["GET"])
@role_required("admin")
def member_ledger(user_id):
    """
    Full running ledger for a member: all milk records + feed deductions
    across dates, with a running balance column.
    """
    aid, err = get_admin_tenant_id(request.args.get("author_id"))
    if err:
        return err
    author_id = aid
    from_date = request.args.get("from_date", "").strip()
    to_date = request.args.get("to_date", "").strip()
    user_id = clean_user_id(user_id)

    if not author_id:
        return jsonify(success=False, message="author_id required"), 400

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        # User details
        cur.execute("""
            SELECT user_id, user_name, phone, bank_account_no, ifsc_code, bank_name, collection_agent
            FROM users WHERE user_id=%s AND author_id=%s
        """, (user_id, author_id))
        member = cur.fetchone()
        if not member:
            return jsonify(success=False, message="Member not found"), 404

        # Build milk records query
        milk_q = """
            SELECT date, shift, milk_type, quantity, fat, snf, clr, per_litre,
                   incentive_applied, total_amount, payment_status, payment_utr, id AS record_id
            FROM milk_records
            WHERE user_id=%s AND author_id=%s
        """
        params = [user_id, author_id]
        if from_date:
            milk_q += " AND date >= %s"
            params.append(from_date)
        if to_date:
            milk_q += " AND date <= %s"
            params.append(to_date)
        milk_q += " ORDER BY date ASC, shift ASC"
        cur.execute(milk_q, params)
        milk_rows = cur.fetchall()

        # Feed records
        feed_q = """
            SELECT date, feed_type, quantity, amount
            FROM feed_details
            WHERE user_id=%s AND author_id=%s
        """
        feed_params = [user_id, author_id]
        if from_date:
            feed_q += " AND date >= %s"
            feed_params.append(from_date)
        if to_date:
            feed_q += " AND date <= %s"
            feed_params.append(to_date)
        feed_q += " ORDER BY date ASC"
        cur.execute(feed_q, feed_params)
        feed_rows = cur.fetchall()

        # Cash Advance records
        adv_q = """
            SELECT date, amount, recovered, status
            FROM advances
            WHERE user_id=%s AND author_id=%s
        """
        adv_params = [user_id, author_id]
        if from_date:
            adv_q += " AND date >= %s"
            adv_params.append(from_date)
        if to_date:
            adv_q += " AND date <= %s"
            adv_params.append(to_date)
        adv_q += " ORDER BY date ASC"
        cur.execute(adv_q, adv_params)
        adv_rows = cur.fetchall()

        # Build combined ledger with running balance
        from datetime import date as date_type
        ledger = []
        running_balance = 0.0

        # Merge by date
        milk_by_date = {}
        for r in milk_rows:
            d = str(r["date"])
            milk_by_date.setdefault(d, []).append(r)

        feed_by_date = {}
        for r in feed_rows:
            d = str(r["date"])
            feed_by_date.setdefault(d, []).append(r)

        adv_by_date = {}
        for r in adv_rows:
            d = str(r["date"])
            adv_by_date.setdefault(d, []).append(r)

        all_dates = sorted(set(list(milk_by_date.keys()) + list(feed_by_date.keys()) + list(adv_by_date.keys())))

        for d in all_dates:
            # Milk credit entries
            for r in milk_by_date.get(d, []):
                amt = float(r["total_amount"] or 0)
                running_balance += amt
                ledger.append({
                    "date": d,
                    "shift": r["shift"],
                    "type": "Milk",
                    "milk_type": r["milk_type"],
                    "qty": float(r["quantity"] or 0),
                    "fat": float(r["fat"] or 0) if r["fat"] else None,
                    "snf": float(r["snf"] or 0) if r["snf"] else None,
                    "per_litre": float(r["per_litre"] or 0),
                    "credit": amt,
                    "debit": 0.0,
                    "running_balance": round(running_balance, 2),
                    "payment_status": r["payment_status"],
                    "payment_utr": r["payment_utr"],
                    "record_id": r["record_id"]
                })
            # Feed debit entries
            for r in feed_by_date.get(d, []):
                amt = float(r["amount"] or 0)
                running_balance -= amt
                ledger.append({
                    "date": d,
                    "shift": "-",
                    "type": "Feed",
                    "milk_type": "-",
                    "qty": float(r["quantity"] or 0),
                    "fat": None,
                    "snf": None,
                    "per_litre": 0,
                    "credit": 0.0,
                    "debit": amt,
                    "running_balance": round(running_balance, 2),
                    "payment_status": "-",
                    "payment_utr": "-",
                    "record_id": None
                })
            # Cash Advance debit entries
            for r in adv_by_date.get(d, []):
                amt = float(r["amount"] or 0)
                running_balance -= amt
                adv_status_label = f"Advance ({r['status']})"
                ledger.append({
                    "date": d,
                    "shift": "-",
                    "type": "Advance",
                    "milk_type": "-",
                    "qty": 0,
                    "fat": None,
                    "snf": None,
                    "per_litre": 0,
                    "credit": 0.0,
                    "debit": amt,
                    "running_balance": round(running_balance, 2),
                    "payment_status": adv_status_label,
                    "payment_utr": "-",
                    "record_id": None
                })

        total_credit = sum(e["credit"] for e in ledger)
        total_debit = sum(e["debit"] for e in ledger)

        return jsonify(
            success=True,
            member=member,
            ledger=ledger,
            summary={
                "total_credit": round(total_credit, 2),
                "total_debit": round(total_debit, 2),
                "net_payable": round(total_credit - total_debit, 2)
            }
        )
    except Exception as e:
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, message="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


# ============================================================
# SEARCH MEMBERS
# ============================================================
@app.route("/search_members/<author_id>", methods=["GET"])
@role_required("admin")
def search_members(author_id):
    aid, err = get_admin_tenant_id(author_id)
    if err:
        return err
    author_id = aid
    """
    Search for members by name or user_id. Returns lightweight list for autocomplete.
    """
    q = request.args.get("q", "").strip()
    limit = int(request.args.get("limit", 20))

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        if q:
            cur.execute("""
                SELECT user_id, user_name, phone, collection_agent
                FROM users
                WHERE author_id=%s AND (
                    user_name LIKE %s OR
                    user_id LIKE %s OR
                    phone LIKE %s
                )
                ORDER BY user_name ASC
                LIMIT %s
            """, (author_id, f"%{q}%", f"%{q}%", f"%{q}%", limit))
        else:
            cur.execute("""
                SELECT user_id, user_name, phone, collection_agent
                FROM users
                WHERE author_id=%s
                ORDER BY user_name ASC
                LIMIT %s
            """, (author_id, limit))

        return jsonify(success=True, members=cur.fetchall())
    finally:
        cur.close()
        con.close()


# ============================================================
# AGENT ROLLUP — society/agent grouped totals
# ============================================================
@app.route("/agent_rollup", methods=["GET"])
@role_required("admin")
def agent_rollup():
    """
    Groups milk collection by collection_agent for a date range.
    Useful for societies where milk arrives through an agent.
    """
    aid, err = get_admin_tenant_id(request.args.get("author_id"))
    if err:
        return err
    author_id = aid
    from_date = request.args.get("from_date", "").strip()
    to_date = request.args.get("to_date", "").strip()
    shift = request.args.get("shift", "").strip().upper()

    if not author_id or not from_date or not to_date:
        return jsonify(success=False, message="author_id, from_date, to_date required"), 400

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        query = """
            SELECT
                COALESCE(u.collection_agent, 'Direct') AS agent_name,
                COUNT(DISTINCT mr.user_id) AS member_count,
                COUNT(mr.id) AS entry_count,
                mr.milk_type,
                SUM(mr.quantity) AS total_qty,
                AVG(mr.fat) AS avg_fat,
                AVG(mr.snf) AS avg_snf,
                SUM(mr.total_amount) AS total_amount
            FROM milk_records mr
            LEFT JOIN users u ON mr.user_id = u.user_id AND mr.author_id = u.author_id
            WHERE mr.author_id=%s AND mr.date BETWEEN %s AND %s
        """
        params = [author_id, from_date, to_date]

        if shift:
            query += " AND mr.shift = %s"
            params.append(shift)

        query += " GROUP BY agent_name, mr.milk_type ORDER BY agent_name, mr.milk_type"
        cur.execute(query, params)
        rows = cur.fetchall()

        # Format decimals
        for r in rows:
            r["total_qty"] = round(float(r["total_qty"] or 0), 2)
            r["avg_fat"] = round(float(r["avg_fat"] or 0), 2)
            r["avg_snf"] = round(float(r["avg_snf"] or 0), 2)
            r["total_amount"] = round(float(r["total_amount"] or 0), 2)

        return jsonify(success=True, data=rows)
    except Exception as e:
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, message="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


# ============================================================
# UPDATE USER AGENT (assign/change collection agent)
# ============================================================
@app.route("/update_user_agent", methods=["POST"])
@role_required("admin")
def update_user_agent():
    data = request.json or {}
    aid, err = get_admin_tenant_id(data.get("author_id"))
    if err:
        return err
    author_id = aid
    user_id = clean_user_id(data.get("user_id"))
    agent = clean_str(data.get("collection_agent") or "")

    if not author_id or not user_id:
        return jsonify(success=False, message="author_id and user_id required"), 400

    con = get_db()
    cur = con.cursor()
    try:
        cur.execute("""
            UPDATE users SET collection_agent=%s
            WHERE user_id=%s AND author_id=%s
        """, (agent or None, user_id, author_id))
        con.commit()
        return jsonify(success=True, message="Agent updated successfully")
    except Exception as e:
        con.rollback()
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, message="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


# ============================================================
# EXPORT DAILY REGISTER (Excel + PDF)
# ============================================================
@app.route("/export_register", methods=["GET"])
@role_required("admin")
def export_register():
    """
    Exports the daily register for a given date as Excel (.xlsx) or PDF.
    format=excel (default) | format=pdf
    """
    aid, err = get_admin_tenant_id(request.args.get("author_id"))
    if err:
        return err
    author_id = aid
    reg_date = request.args.get("date", "").strip()
    fmt = request.args.get("format", "excel").lower()
    shift_filter = request.args.get("shift", "").strip().upper()

    if not author_id or not reg_date:
        return jsonify(success=False, message="author_id and date are required"), 400

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        # Fetch author info for header
        cur.execute("SELECT author_name, milk_center_name, phone FROM authors WHERE author_id=%s", (author_id,))
        author = cur.fetchone() or {}

        # Fetch records
        query = """
            SELECT
                mr.user_id AS "Mem.No",
                mr.user_name AS "Member Name",
                COALESCE(u.collection_agent, 'Direct') AS "Agent",
                mr.shift AS "Shift",
                mr.milk_type AS "Type",
                mr.quantity AS "Qty (L)",
                mr.fat AS "FAT%",
                mr.snf AS "SNF%",
                mr.clr AS "CLR",
                mr.per_litre AS "Rate",
                mr.incentive_applied AS "INC",
                mr.total_amount AS "Amount",
                mr.payment_status AS "Pay Status",
                mr.payment_utr AS "UTR"
            FROM milk_records mr
            LEFT JOIN users u ON mr.user_id = u.user_id AND mr.author_id = u.author_id
            WHERE mr.author_id=%s AND mr.date=%s
        """
        params = [author_id, reg_date]
        if shift_filter:
            query += " AND mr.shift=%s"
            params.append(shift_filter)
        query += " ORDER BY mr.shift ASC, mr.user_id ASC"
        cur.execute(query, params)
        records = cur.fetchall()

        if not records:
            return jsonify(success=False, message="No records found for this date"), 404

        df = pd.DataFrame(records)

        # Add totals row
        numeric_cols = ["Qty (L)", "FAT%", "SNF%", "Rate", "INC", "Amount"]
        totals_row = {col: "" for col in df.columns}
        totals_row["Member Name"] = "TOTAL / AVERAGE"
        for col in ["Qty (L)", "Amount", "INC"]:
            if col in df.columns:
                totals_row[col] = round(pd.to_numeric(df[col], errors="coerce").sum(), 2)
        for col in ["FAT%", "SNF%", "Rate"]:
            if col in df.columns:
                totals_row[col] = round(pd.to_numeric(df[col], errors="coerce").mean(), 2)

        df = pd.concat([df, pd.DataFrame([totals_row])], ignore_index=True)

        if fmt == "excel":
            buffer = __import__("io").BytesIO()
            with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
                # Write a header row above data
                df.to_excel(writer, index=False, sheet_name="Daily Register", startrow=3)
                ws = writer.sheets["Daily Register"]
                center_name = author.get("milk_center_name") or "Milk Collection Centre"
                ws.cell(row=1, column=1, value=center_name)
                ws.cell(row=2, column=1, value=f"Daily Register — {reg_date}")

                # Basic bold for header
                from openpyxl.styles import Font, PatternFill, Alignment
                ws["A1"].font = Font(bold=True, size=13)
                ws["A2"].font = Font(size=10)
                for cell in ws[4]:  # header row
                    cell.font = Font(bold=True)
                    cell.fill = PatternFill("solid", fgColor="1E3A8A")
                    cell.font = Font(bold=True, color="FFFFFF")
                    cell.alignment = Alignment(horizontal="center")
                # Bold totals row
                last_row = ws.max_row
                for cell in ws[last_row]:
                    cell.font = Font(bold=True)
                    cell.fill = PatternFill("solid", fgColor="F1F5F9")

                # Auto-width columns
                for col in ws.columns:
                    max_len = max((len(str(cell.value or "")) for cell in col), default=10)
                    ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 30)

            buffer.seek(0)
            filename = f"register_{reg_date.replace('-','')}.xlsx"
            return send_file(buffer, as_attachment=True,
                             download_name=filename,
                             mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

        else:  # PDF
            from io import BytesIO as _BytesIO
            from reportlab.lib.pagesizes import A4, landscape
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib import colors

            buf = _BytesIO()
            doc = SimpleDocTemplate(buf, pagesize=landscape(A4),
                                    rightMargin=20, leftMargin=20,
                                    topMargin=20, bottomMargin=20)
            styles = getSampleStyleSheet()
            story = []
            center_name = author.get("milk_center_name") or "Milk Collection Centre"
            story.append(Paragraph(f"<b>{center_name}</b>", styles["Heading2"]))
            story.append(Paragraph(f"Daily Register — {reg_date}", styles["Normal"]))
            story.append(Spacer(1, 10))

            # Table data
            cols = ["Mem.No", "Member Name", "Agent", "Shift", "Type",
                    "Qty(L)", "FAT%", "SNF%", "CLR", "Rate", "INC", "Amount", "Status"]
            tbl_data = [cols]
            for r in records:
                tbl_data.append([
                    str(r.get("Mem.No") or ""),
                    str(r.get("Member Name") or ""),
                    str(r.get("Agent") or "Direct"),
                    str(r.get("Shift") or ""),
                    str(r.get("Type") or ""),
                    f"{float(r.get('Qty (L)') or 0):.2f}",
                    f"{float(r.get('FAT%') or 0):.1f}",
                    f"{float(r.get('SNF%') or 0):.2f}",
                    f"{float(r.get('CLR') or 0):.1f}",
                    f"{float(r.get('Rate') or 0):.2f}",
                    f"{float(r.get('INC') or 0):.2f}",
                    f"Rs.{float(r.get('Amount') or 0):.2f}",
                    str(r.get("Pay Status") or "Pending")
                ])

            t = Table(tbl_data, repeatRows=1)
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (5, 1), (-1, -1), "RIGHT"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
            ]))
            story.append(t)
            doc.build(story)
            buf.seek(0)
            return send_file(buf, as_attachment=True,
                             download_name=f"register_{reg_date.replace('-','')}.pdf",
                             mimetype="application/pdf")

    except Exception as e:
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, message="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


# ============================================================
# DELETE MILK RECORD (with audit)
# ============================================================
@app.route("/delete_milk_record", methods=["POST"])
@role_required("admin")
def delete_milk_record():
    data = request.json or {}
    aid, err = get_admin_tenant_id(data.get("author_id"))
    if err:
        return err
    author_id = aid
    record_id = data.get("record_id")
    deleted_by = clean_str(data.get("deleted_by") or "Admin")

    if not record_id or not author_id:
        return jsonify(success=False, message="record_id and author_id required"), 400

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("SELECT * FROM milk_records WHERE id=%s AND author_id=%s", (record_id, author_id))
        rec = cur.fetchone()
        if not rec:
            return jsonify(success=False, message="Record not found or not owned by this author"), 404

        # Audit the deletion
        cur.execute("""
            INSERT INTO milk_records_audit (record_id, changed_by, field_name, old_value, new_value)
            VALUES (%s, %s, 'DELETED', %s, 'DELETED')
        """, (record_id, deleted_by, f"qty={rec['quantity']},amt={rec['total_amount']}"))

        cur.execute("DELETE FROM milk_records WHERE id=%s AND author_id=%s", (record_id, author_id))
        con.commit()
        return jsonify(success=True, message="Record deleted and audit logged.")
    except Exception as e:
        con.rollback()
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, message="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


# ============================================================
# GET AGENTS LIST for an author
# ============================================================
@app.route("/get_agents/<author_id>", methods=["GET"])
@role_required("admin")
def get_agents(author_id):
    aid, err = get_admin_tenant_id(author_id)
    if err:
        return err
    author_id = aid
    """Returns distinct collection agents registered under this author."""
    con = get_db()
    cur = con.cursor()
    try:
        cur.execute("""
            SELECT DISTINCT collection_agent
            FROM users
            WHERE author_id=%s AND collection_agent IS NOT NULL AND collection_agent != ''
            ORDER BY collection_agent ASC
        """, (author_id,))
        agents = [row[0] for row in cur.fetchall()]
        return jsonify(success=True, agents=agents)
    finally:
        cur.close()
        con.close()


# ============================================================
# SECURE FARMER PORTAL APIS (/api/farmer/...)
# ============================================================
def get_logged_in_farmer():
    """
    Extracts authenticated user identity strictly from the server session.
    Never reads user_id or author_id from request query params or JSON body.
    """
    user_id = session.get("user_id")
    author_id = session.get("author_id")
    role = session.get("role")
    
    if not user_id or not author_id or role not in ("user", "farmer"):
        return None, None
    return str(user_id).strip(), str(author_id).strip()


@app.route("/api/farmer/profile", methods=["GET"])
@role_required("farmer")
def api_farmer_profile():
    user_id, author_id = get_logged_in_farmer()
    if not user_id or not author_id:
        return jsonify(success=False, error="Unauthorized: Active farmer session required"), 401

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT u.user_id, u.user_name, u.phone, u.profile_photo,
                   u.aadhar_no, u.aadhar_enc, u.aadhar_last4, u.bank_account_no, u.ifsc_code, u.bank_name,
                   u.rfid_tag, u.user_name_local, u.collection_agent,
                   a.author_name, a.milk_center_name, a.phone AS center_phone
            FROM users u
            LEFT JOIN authors a ON u.author_id = a.author_id
            WHERE u.user_id = %s AND u.author_id = %s
        """, (user_id, author_id))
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
        return jsonify(success=True, data=row)
    finally:
        cur.close()
        con.close()


@app.route("/api/farmer/milk_records", methods=["GET"])
@role_required("farmer")
def api_farmer_milk_records():
    user_id, author_id = get_logged_in_farmer()
    if not user_id or not author_id:
        return jsonify(success=False, error="Unauthorized: Active farmer session required"), 401

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT id, user_id, user_name, date, shift, milk_type,
                   quantity, clr, fat, snf, per_litre, total_amount,
                   adulteration_urea, adulteration_starch, adulteration_detergent, adulteration_water,
                   payment_status, payment_utr, payment_date, incentive_applied, ts_value
            FROM milk_records
            WHERE user_id = %s AND author_id = %s
            ORDER BY date DESC, id DESC
        """, (user_id, author_id))
        records = cur.fetchall()

        # Format Decimals cleanly
        for r in records:
            if r.get("date"):
                r["date"] = str(r["date"])
            if r.get("payment_date"):
                r["payment_date"] = str(r["payment_date"])
            for dec_col in ["quantity", "fat", "snf", "per_litre", "total_amount", "adulteration_water", "incentive_applied", "ts_value"]:
                if r.get(dec_col) is not None:
                    r[dec_col] = float(Decimal(str(r[dec_col])))

        return jsonify(success=True, data=records)
    finally:
        cur.close()
        con.close()


@app.route("/api/farmer/feed_details", methods=["GET"])
@role_required("farmer")
def api_farmer_feed_details():
    user_id, author_id = get_logged_in_farmer()
    if not user_id or not author_id:
        return jsonify(success=False, error="Unauthorized: Active farmer session required"), 401

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        _ensure_financial_columns(cur)
        # Check if feed_details has author_id column dynamically in information_schema
        cur.execute("""
            SELECT COUNT(*) AS cnt FROM information_schema.columns
            WHERE table_schema = DATABASE() AND table_name = 'feed_details' AND column_name = 'author_id'
        """)
        row_cnt = cur.fetchone() or {}
        has_author_id_col = int(row_cnt.get("cnt") or 0) > 0

        if has_author_id_col:
            # Safely verify author_id matches and join users for verification
            cur.execute("""
                SELECT f.id, f.user_id, u.user_name, f.date, f.feed_type, f.quantity, f.amount
                FROM feed_details f
                JOIN users u ON f.user_id = u.user_id AND f.author_id = u.author_id
                WHERE f.user_id = %s AND f.author_id = %s
                ORDER BY f.date DESC, f.id DESC
            """, (user_id, author_id))
        else:
            # Join through users when feed_details lacks author_id
            cur.execute("""
                SELECT f.id, f.user_id, u.user_name, f.date, f.feed_type, f.quantity, f.amount
                FROM feed_details f
                JOIN users u ON f.user_id = u.user_id
                WHERE u.author_id = %s AND u.user_id = %s
                ORDER BY f.date DESC, f.id DESC
            """, (author_id, user_id))

        feeds = cur.fetchall()
        for f in feeds:
            if f.get("date"):
                f["date"] = str(f["date"])
            for dec_col in ["quantity", "amount"]:
                if f.get(dec_col) is not None:
                    f[dec_col] = float(Decimal(str(f[dec_col])))

        return jsonify(success=True, data=feeds)
    finally:
        cur.close()
        con.close()


@app.route("/api/farmer/summary", methods=["GET"])
@role_required("farmer")
def api_farmer_summary():
    user_id, author_id = get_logged_in_farmer()
    if not user_id or not author_id:
        return jsonify(success=False, error="Unauthorized: Active farmer session required"), 401

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        # 30-day milk aggregation using DECIMAL precision
        cur.execute("""
            SELECT 
                COUNT(*) AS total_entries,
                COALESCE(SUM(quantity), 0) AS total_litres,
                COALESCE(AVG(fat), 0) AS avg_fat,
                COALESCE(AVG(snf), 0) AS avg_snf,
                COALESCE(SUM(total_amount), 0) AS gross_earnings
            FROM milk_records
            WHERE user_id = %s AND author_id = %s AND date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
        """, (user_id, author_id))
        milk_stats = cur.fetchone() or {}

        # Feed deduction sum
        cur.execute("""
            SELECT COUNT(*) AS cnt FROM information_schema.columns
            WHERE table_schema = DATABASE() AND table_name = 'feed_details' AND column_name = 'author_id'
        """)
        row_cnt = cur.fetchone() or {}
        has_author_id_col = int(row_cnt.get("cnt") or 0) > 0

        if has_author_id_col:
            cur.execute("""
                SELECT COALESCE(SUM(amount), 0) AS total_feed_cost
                FROM feed_details
                WHERE user_id = %s AND author_id = %s AND date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
            """, (user_id, author_id))
        else:
            cur.execute("""
                SELECT COALESCE(SUM(f.amount), 0) AS total_feed_cost
                FROM feed_details f
                JOIN users u ON f.user_id = u.user_id
                WHERE u.author_id = %s AND u.user_id = %s AND f.date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
            """, (author_id, user_id))
        feed_stats = cur.fetchone() or {}

        gross = Decimal(str(milk_stats.get("gross_earnings") or "0.00"))
        feed = Decimal(str(feed_stats.get("total_feed_cost") or "0.00"))
        net = gross - feed

        # Pending payouts
        cur.execute("""
            SELECT COALESCE(SUM(total_amount), 0) AS pending_amount
            FROM milk_records
            WHERE user_id = %s AND author_id = %s AND payment_status != 'Paid'
        """, (user_id, author_id))
        pending_stats = cur.fetchone() or {}
        pending_amt = Decimal(str(pending_stats.get("pending_amount") or "0.00"))

        return jsonify(
            success=True,
            data={
                "total_entries": milk_stats.get("total_entries", 0),
                "total_litres": float(Decimal(str(milk_stats.get("total_litres", "0.00")))),
                "avg_fat": round(float(milk_stats.get("avg_fat", 0)), 2),
                "avg_snf": round(float(milk_stats.get("avg_snf", 0)), 2),
                "gross_earnings": float(gross),
                "total_feed_deductions": float(feed),
                "net_payable": float(net),
                "pending_payout": float(pending_amt)
            }
        )
    finally:
        cur.close()
        con.close()


@app.route("/api/farmer/rate_chart", methods=["GET"])
@role_required("farmer")
def api_farmer_rate_chart():
    user_id, author_id = get_logged_in_farmer()
    if not user_id or not author_id:
        return jsonify(success=False, error="Unauthorized: Active farmer session required"), 401

    milk_type = request.args.get("milk_type", "Cow").strip()
    if milk_type not in ["Cow", "Buffalo"]:
        milk_type = "Cow"

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT ts1, ts2, kgfat, rate_inc, milk_type
            FROM rate_charts
            WHERE author_id = %s AND milk_type = %s AND deleted_at IS NULL
            ORDER BY ts1 ASC
        """, (author_id, milk_type))
        rows = cur.fetchall()
        for r in rows:
            for c in ["ts1", "ts2", "kgfat", "rate_inc"]:
                if r.get(c) is not None:
                    r[c] = float(Decimal(str(r[c])))
        return jsonify(success=True, milk_type=milk_type, data=rows)
    finally:
        cur.close()
        con.close()


@app.route("/api/farmer/peer_averages", methods=["GET"])
@role_required("farmer")
def api_farmer_peer_averages():
    user_id, author_id = get_logged_in_farmer()
    if not user_id or not author_id:
        return jsonify(success=False, error="Unauthorized: Active farmer session required"), 401

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        # Center average this month
        cur.execute("""
            SELECT milk_type, AVG(fat) as center_fat, AVG(snf) as center_snf
            FROM milk_records
            WHERE author_id = %s AND date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
            GROUP BY milk_type
        """, (author_id,))
        center_rows = cur.fetchall()

        # Farmer personal average this month
        cur.execute("""
            SELECT milk_type, AVG(fat) as my_fat, AVG(snf) as my_snf
            FROM milk_records
            WHERE author_id = %s AND user_id = %s AND date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
            GROUP BY milk_type
        """, (author_id, user_id))
        farmer_rows = cur.fetchall()

        benchmark = {
            "Cow": {"center_fat": 0.0, "center_snf": 0.0, "my_fat": 0.0, "my_snf": 0.0},
            "Buffalo": {"center_fat": 0.0, "center_snf": 0.0, "my_fat": 0.0, "my_snf": 0.0}
        }

        for r in center_rows:
            mt = r["milk_type"] or "Cow"
            if mt in benchmark:
                benchmark[mt]["center_fat"] = round(float(r["center_fat"] or 0), 2)
                benchmark[mt]["center_snf"] = round(float(r["center_snf"] or 0), 2)

        for r in farmer_rows:
            mt = r["milk_type"] or "Cow"
            if mt in benchmark:
                benchmark[mt]["my_fat"] = round(float(r["my_fat"] or 0), 2)
                benchmark[mt]["my_snf"] = round(float(r["my_snf"] or 0), 2)

        return jsonify(success=True, benchmark=benchmark)
    finally:
        cur.close()
        con.close()


@app.route("/api/farmer/center_settings", methods=["GET"])
@role_required("farmer")
def api_farmer_center_settings():
    uid, aid, err = get_tenant_and_farmer()
    if err:
        return err
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT author_id, author_name, milk_center_name, phone, address, sms_enabled, analyzer_required,
                   COALESCE(advance_cap_percent, 50.0) AS advance_cap_percent
            FROM authors
            WHERE author_id = %s
        """, (aid,))
        row = cur.fetchone()
        if not row:
            return jsonify(success=False, error="Center not found"), 404
        return jsonify(success=True, data=row)
    finally:
        cur.close()
        con.close()


@app.route("/api/farmer/weekly_report", methods=["POST", "GET"])
@role_required("farmer")
def api_farmer_weekly_report():
    uid, aid, err = get_tenant_and_farmer()
    if err:
        return err
    data = request.get_json(silent=True) or request.args
    from_date = data.get("from_date")
    to_date = data.get("to_date")

    if not from_date or not to_date:
        today = date.today()
        from_date = str(today - timedelta(days=7))
        to_date = str(today)

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT 
                DATE(date) AS date,
                SUM(quantity) AS quantity,
                SUM(total_amount) AS total_amount
            FROM milk_records
            WHERE user_id = %s AND author_id = %s AND date BETWEEN %s AND %s
            GROUP BY DATE(date)
            ORDER BY DATE(date) ASC
        """, (uid, aid, from_date, to_date))
        rows = cur.fetchall()
        return jsonify(rows)
    finally:
        cur.close()
        con.close()


def invalidate_insight_cache(author_id, user_id):
    """Invalidates the daily insight cache for a specific farmer when animal/event records change."""
    if not author_id or not user_id:
        return
    con = get_db()
    cur = con.cursor()
    try:
        cur.execute("""
            DELETE FROM insight_cache
            WHERE author_id = %s AND user_id = %s AND cache_date = CURDATE()
        """, (author_id, user_id))
        con.commit()
    except Exception as e:
        con.rollback()
        print(f"[CACHE INVALIDATE ERROR] {e}")
    finally:
        cur.close()
        con.close()


def get_cached_insights(author_id, user_id):
    """Retrieves cached insight payload for today if present."""
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT payload
            FROM insight_cache
            WHERE author_id = %s AND user_id = %s AND cache_date = CURDATE()
            LIMIT 1
        """, (author_id, user_id))
        row = cur.fetchone()
        if row and row.get("payload"):
            payload = row["payload"]
            if isinstance(payload, str):
                import json
                return json.loads(payload)
            return payload
        return None
    finally:
        cur.close()
        con.close()


def save_cached_insights(author_id, user_id, payload):
    """Caches the insight payload for today per farmer."""
    con = get_db()
    cur = con.cursor()
    try:
        import json
        payload_json = json.dumps(payload)
        cur.execute("""
            INSERT INTO insight_cache (author_id, user_id, cache_date, payload)
            VALUES (%s, %s, CURDATE(), %s)
            ON DUPLICATE KEY UPDATE payload = VALUES(payload)
        """, (author_id, user_id, payload_json))
        con.commit()
    except Exception as e:
        con.rollback()
        print(f"[CACHE SAVE ERROR] {e}")
    finally:
        cur.close()
        con.close()


def build_herd_context(author_id, user_id):
    """
    Computes a plain dictionary containing:
    - litres over last 30 days and % change vs previous 30 days
    - litres over last 14 days vs prior 14 days
    - average fat and SNF over 30 days
    - herd counts by status
    - average days in milk of MILKING animals
    - number of animals past 200 days in milk
    - calvings expected in next 30 days
    - recent feed purchases (count and total amount over 30 days)
    """
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        # 1. Total milk records count
        cur.execute("""
            SELECT COUNT(*) AS total_records
            FROM milk_records
            WHERE author_id = %s AND user_id = %s
        """, (author_id, user_id))
        total_records = (cur.fetchone() or {}).get("total_records") or 0

        # 2. Litres over last 30 days & prior 30 days
        cur.execute("""
            SELECT COALESCE(SUM(quantity), 0) AS litres_30,
                   COALESCE(AVG(fat), 0) AS avg_fat_30,
                   COALESCE(AVG(snf), 0) AS avg_snf_30
            FROM milk_records
            WHERE author_id = %s AND user_id = %s
              AND date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
        """, (author_id, user_id))
        row_30 = cur.fetchone() or {}
        litres_30 = float(Decimal(str(row_30.get("litres_30") or "0.00")))
        avg_fat_30 = round(float(row_30.get("avg_fat_30") or 0), 2)
        avg_snf_30 = round(float(row_30.get("avg_snf_30") or 0), 2)

        cur.execute("""
            SELECT COALESCE(SUM(quantity), 0) AS litres_prev_30,
                   COALESCE(AVG(fat), 0) AS avg_fat_prev_30,
                   COALESCE(AVG(snf), 0) AS avg_snf_prev_30
            FROM milk_records
            WHERE author_id = %s AND user_id = %s
              AND date >= DATE_SUB(CURDATE(), INTERVAL 60 DAY)
              AND date < DATE_SUB(CURDATE(), INTERVAL 30 DAY)
        """, (author_id, user_id))
        row_prev_30 = cur.fetchone() or {}
        litres_prev_30 = float(Decimal(str(row_prev_30.get("litres_prev_30") or "0.00")))
        avg_fat_prev_30 = round(float(row_prev_30.get("avg_fat_prev_30") or 0), 2)
        avg_snf_prev_30 = round(float(row_prev_30.get("avg_snf_prev_30") or 0), 2)

        litres_30_change_pct = 0.0
        if litres_prev_30 > 0:
            litres_30_change_pct = round(((litres_30 - litres_prev_30) / litres_prev_30) * 100.0, 1)

        # 3. Litres over last 14 days vs prior 14 days
        cur.execute("""
            SELECT COALESCE(SUM(quantity), 0) AS litres_14,
                   COALESCE(AVG(fat), 0) AS avg_fat_14,
                   COALESCE(AVG(snf), 0) AS avg_snf_14
            FROM milk_records
            WHERE author_id = %s AND user_id = %s
              AND date >= DATE_SUB(CURDATE(), INTERVAL 14 DAY)
        """, (author_id, user_id))
        row_14 = cur.fetchone() or {}
        litres_14 = float(Decimal(str(row_14.get("litres_14") or "0.00")))
        avg_fat_14 = round(float(row_14.get("avg_fat_14") or 0), 2)
        avg_snf_14 = round(float(row_14.get("avg_snf_14") or 0), 2)

        cur.execute("""
            SELECT COALESCE(SUM(quantity), 0) AS litres_prior_14
            FROM milk_records
            WHERE author_id = %s AND user_id = %s
              AND date >= DATE_SUB(CURDATE(), INTERVAL 28 DAY)
              AND date < DATE_SUB(CURDATE(), INTERVAL 14 DAY)
        """, (author_id, user_id))
        row_prior_14 = cur.fetchone() or {}
        litres_prior_14 = float(Decimal(str(row_prior_14.get("litres_prior_14") or "0.00")))

        litres_14_change_pct = 0.0
        if litres_prior_14 > 0:
            litres_14_change_pct = round(((litres_14 - litres_prior_14) / litres_prior_14) * 100.0, 1)

        # 4. Herd counts by status
        cur.execute("""
            SELECT status, COUNT(*) AS cnt
            FROM animals
            WHERE author_id = %s AND user_id = %s
            GROUP BY status
        """, (author_id, user_id))
        status_rows = cur.fetchall()
        herd_counts = {"MILKING": 0, "DRY": 0, "PREGNANT": 0, "SOLD": 0, "DEAD": 0}
        total_animals = 0
        for sr in status_rows:
            st = sr.get("status") or "MILKING"
            cnt = int(sr.get("cnt") or 0)
            herd_counts[st] = cnt
            total_animals += cnt

        # Species counts
        cur.execute("""
            SELECT species, COUNT(*) as cnt
            FROM animals
            WHERE author_id = %s AND user_id = %s AND status IN ('MILKING', 'DRY', 'PREGNANT')
            GROUP BY species
        """, (author_id, user_id))
        species_counts = {"COW": 0, "BUFFALO": 0}
        for sp in cur.fetchall():
            s_name = (sp.get("species") or "COW").upper()
            species_counts[s_name] = int(sp.get("cnt") or 0)

        # 5. Average days in milk & animals past 200 days in milk
        cur.execute("""
            SELECT id, last_calving_date, DATEDIFF(CURDATE(), last_calving_date) AS dim
            FROM animals
            WHERE author_id = %s AND user_id = %s AND status = 'MILKING'
              AND last_calving_date IS NOT NULL
        """, (author_id, user_id))
        dim_rows = cur.fetchall()

        milking_with_calving_count = len(dim_rows)
        milking_total_count = herd_counts.get("MILKING", 0)
        total_dim = 0
        animals_past_200_dim = 0
        for dr in dim_rows:
            dim_val = dr.get("dim")
            if dim_val is not None and dim_val >= 0:
                total_dim += dim_val
                if dim_val > 200:
                    animals_past_200_dim += 1

        avg_dim = round(total_dim / milking_with_calving_count, 1) if milking_with_calving_count > 0 else 0.0

        # 6. Calvings expected in next 30 days
        cur.execute("""
            SELECT COUNT(*) AS upcoming_calvings
            FROM animal_events
            WHERE author_id = %s AND user_id = %s AND status = 'PLANNED'
              AND event_type = 'EXPECTED_CALVING'
              AND due_date BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 30 DAY)
        """, (author_id, user_id))
        upcoming_calvings = (cur.fetchone() or {}).get("upcoming_calvings") or 0

        # 7. Dry-offs expected in next 30 days
        cur.execute("""
            SELECT COUNT(*) AS upcoming_dry_offs
            FROM animal_events
            WHERE author_id = %s AND user_id = %s AND status = 'PLANNED'
              AND event_type = 'DRY_OFF'
              AND due_date BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 30 DAY)
        """, (author_id, user_id))
        upcoming_dry_offs = (cur.fetchone() or {}).get("upcoming_dry_offs") or 0

        # 8. Recent feed purchases over 30 days
        cur.execute("""
            SELECT COUNT(*) AS feed_count, COALESCE(SUM(amount), 0) AS feed_amount
            FROM feed_details
            WHERE author_id = %s AND user_id = %s AND date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
        """, (author_id, user_id))
        feed_row = cur.fetchone() or {}
        feed_count = int(feed_row.get("feed_count") or 0)
        feed_total_amount = float(Decimal(str(feed_row.get("feed_amount") or "0.00")))

        return {
            "total_records": total_records,
            "litres_30": litres_30,
            "litres_prev_30": litres_prev_30,
            "litres_30_change_pct": litres_30_change_pct,
            "litres_14": litres_14,
            "litres_prior_14": litres_prior_14,
            "litres_14_change_pct": litres_14_change_pct,
            "avg_fat_30": avg_fat_30,
            "avg_snf_30": avg_snf_30,
            "avg_fat_14": avg_fat_14,
            "avg_snf_14": avg_snf_14,
            "avg_fat_prev_30": avg_fat_prev_30,
            "avg_snf_prev_30": avg_snf_prev_30,
            "total_animals": total_animals,
            "herd_counts": herd_counts,
            "species_counts": species_counts,
            "milking_count": milking_total_count,
            "avg_days_in_milk": avg_dim,
            "animals_past_200_dim": animals_past_200_dim,
            "upcoming_calvings_30d": upcoming_calvings,
            "upcoming_dry_offs_30d": upcoming_dry_offs,
            "feed_purchases_30d_count": feed_count,
            "feed_purchases_30d_amount": feed_total_amount
        }
    finally:
        cur.close()
        con.close()


def generate_herd_insights(context):
    """
    Rule-based generator producing a list of {title, message, severity, reasons[]}.
    """
    insights = []
    total_records = context.get("total_records", 0)
    total_animals = context.get("total_animals", 0)
    milking_count = context.get("milking_count", 0)
    animals_past_200 = context.get("animals_past_200_dim", 0)
    litres_14_change = context.get("litres_14_change_pct", 0.0)
    litres_14 = context.get("litres_14", 0.0)
    litres_prior_14 = context.get("litres_prior_14", 0.0)
    avg_dim = context.get("avg_days_in_milk", 0.0)
    upcoming_calvings = context.get("upcoming_calvings_30d", 0)
    upcoming_dry_offs = context.get("upcoming_dry_offs_30d", 0)
    avg_fat_30 = context.get("avg_fat_30", 0.0)
    avg_fat_14 = context.get("avg_fat_14", 0.0)
    avg_fat_prev_30 = context.get("avg_fat_prev_30", 0.0)
    avg_snf_30 = context.get("avg_snf_30", 0.0)
    avg_snf_14 = context.get("avg_snf_14", 0.0)
    avg_snf_prev_30 = context.get("avg_snf_prev_30", 0.0)

    # 1. Fallback when fewer than 7 records or no animals
    if total_records < 7 or total_animals == 0:
        reasons = []
        if total_records < 7:
            reasons.append(f"Currently logged {total_records} milk delivery records (minimum 7 required for full herd curve analysis).")
        if total_animals == 0:
            reasons.append("No cattle profiles registered yet in your animal inventory.")
        else:
            reasons.append(f"Registered cattle: {total_animals} animal(s).")

        insights.append({
            "title": "Building Baseline Herd Data",
            "message": "Milk Hub is compiling your daily collection data to generate lactation cycle models.",
            "severity": "info",
            "reasons": reasons
        })
        return insights

    # 2. Lactation decline:
    # Volume down more than 10% vs prior 14 days AND > 40% of MILKING animals past 200 days in milk
    if milking_count > 0:
        pct_past_200 = (animals_past_200 / milking_count) * 100.0
        if litres_14_change < -10.0 and pct_past_200 > 40.0:
            insights.append({
                "title": "Natural Lactation Decline Observed",
                "message": "Recent milk production drop is consistent with likely natural lactation decline across your herd.",
                "severity": "warning",
                "reasons": [
                    f"14-day milk volume is down {abs(litres_14_change):.1f}% compared to prior 14-day window ({litres_14:.1f} L vs {litres_prior_14:.1f} L).",
                    f"{animals_past_200} of {milking_count} milking animals are past 200 days in milk.",
                    f"Average days in milk across your milking herd is {avg_dim:.0f} days."
                ]
            })

    # 3. Upcoming calving / dry-off preparation
    if upcoming_calvings > 0 or upcoming_dry_offs > 0:
        reasons = []
        if upcoming_calvings > 0:
            reasons.append(f"{upcoming_calvings} calving(s) expected in the next 30 days based on insemination and gestation timelines.")
        if upcoming_dry_offs > 0:
            reasons.append(f"{upcoming_dry_offs} animal(s) scheduled for dry-off within the next 30 days (60 days pre-calving).")
        reasons.append("Start transition feeding (steaming up) 2-3 weeks before expected calving to support maternal health and colostrum yield.")

        insights.append({
            "title": "Upcoming Calving & Dry-Off Preparation",
            "message": "Key maternal transitions approaching in your herd. Prepare clean calving pens and plan dry-cow therapy.",
            "severity": "info",
            "reasons": reasons
        })

    # 4. Fat or SNF noticeably below farmer's own benchmark
    fat_baseline = avg_fat_prev_30 if avg_fat_prev_30 > 0 else avg_fat_30
    if fat_baseline > 0 and avg_fat_14 > 0 and avg_fat_14 < (fat_baseline - 0.25):
        insights.append({
            "title": "Fat Content Dip Detected",
            "message": "Recent 14-day milk fat is trending below your historical baseline. Review fiber ratio in cattle rations.",
            "severity": "warning",
            "reasons": [
                f"14-day average FAT is {avg_fat_14:.2f}%, down by {round(fat_baseline - avg_fat_14, 2):.2f}% from baseline ({fat_baseline:.2f}%).",
                "A shortage of effective dietary roughage or sudden green fodder change can depress rumen acetate production."
            ]
        })

    snf_baseline = avg_snf_prev_30 if avg_snf_prev_30 > 0 else avg_snf_30
    if snf_baseline > 0 and avg_snf_14 > 0 and avg_snf_14 < (snf_baseline - 0.20):
        insights.append({
            "title": "SNF Percentage Dip Detected",
            "message": "Recent solids-not-fat levels are lower than your usual average. Review energy and protein adequacy.",
            "severity": "warning",
            "reasons": [
                f"14-day average SNF is {avg_snf_14:.2f}%, lower than baseline of {snf_baseline:.2f}%.",
                "Ensure clean drinking water is freely accessible and balance energy intake with quality oil cakes or pulses."
            ]
        })

    # 5. General positive insight if no warnings triggered
    if not insights:
        insights.append({
            "title": "Stable Herd Performance",
            "message": "Your herd milk yield and component averages are holding steady within expected parameters.",
            "severity": "info",
            "reasons": [
                f"30-day total production: {context.get('litres_30', 0):.1f} L across {milking_count} milking cattle.",
                f"30-day average FAT is {avg_fat_30:.2f}% and SNF is {avg_snf_30:.2f}%."
            ]
        })

    return insights


def rephrase_with_llm(rule_insights, context):
    """
    Optionally rephrases rule insights using Anthropic Claude if enabled.
    Sends ONLY non-PII numerical context.
    Falls back to rule outputs on any failure.
    """
    use_llm = os.getenv("USE_LLM_INSIGHTS", "false").lower() in ["true", "1", "yes"]
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not use_llm or not api_key:
        return rule_insights

    try:
        import requests
        prompt_text = (
            "You are an agricultural livestock assistant. You are given rule-based insights and herd context metrics for a dairy farmer.\n"
            "Rephrase each insight title and message to be clear, natural, and helpful for a farmer. Keep the exact same reasons, numbers, and severity.\n"
            "Do NOT introduce any new numbers, facts, or assumptions.\n"
            "Return valid JSON as an array of objects: [{\"title\": \"...\", \"message\": \"...\", \"severity\": \"...\", \"reasons\": [...]}]\n\n"
            f"Context: {context}\n"
            f"Rule Insights: {rule_insights}\n"
        )
        headers = {
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json"
        }
        res = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers=headers,
            json={
                "model": "claude-3-haiku-20240307",
                "max_tokens": 1000,
                "messages": [{"role": "user", "content": prompt_text}]
            },
            timeout=5
        )
        if res.status_code == 200:
            import json
            data = res.json()
            text = data["content"][0]["text"]
            start = text.find("[")
            end = text.rfind("]")
            if start != -1 and end != -1:
                parsed = json.loads(text[start:end+1])
                if isinstance(parsed, list) and len(parsed) > 0:
                    return parsed
    except Exception as e:
        print(f"[LLM INSIGHTS ERROR] Falling back to rule-based: {e}")

    return rule_insights


@app.route("/api/farmer/insights", methods=["GET"])
@role_required("farmer")
def api_farmer_insights():
    uid, aid, err = get_tenant_and_farmer(request.args.get("user_id"), request.args.get("author_id"))
    if err:
        return err
    user_id = uid
    author_id = aid

    # Check daily cache for farmer
    if user_id:
        cached_payload = get_cached_insights(author_id, user_id)
        if cached_payload:
            return jsonify(cached_payload)

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        if user_id:
            cur.execute("""
                SELECT 
                    COALESCE(AVG(fat), 0) AS avg_fat, 
                    COALESCE(AVG(quantity), 0) AS avg_qty,
                    COALESCE(SUM(total_amount), 0) AS total_earnings
                FROM milk_records 
                WHERE user_id = %s AND author_id = %s AND date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
            """, (user_id, author_id))
        else:
            cur.execute("""
                SELECT 
                    COALESCE(AVG(fat), 0) AS avg_fat, 
                    COALESCE(AVG(quantity), 0) AS avg_qty,
                    COALESCE(SUM(total_amount), 0) AS total_earnings
                FROM milk_records 
                WHERE author_id = %s AND date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
            """, (author_id,))
        stats = cur.fetchone() or {}

        avg_fat = round(float(stats.get("avg_fat", 0)), 2)
        avg_qty = round(float(stats.get("avg_qty", 0)), 2)
        earnings = Decimal(str(stats.get("total_earnings", "0.00")))

        # Check water dilution or adulteration incidence
        if user_id:
            cur.execute("""
                SELECT COUNT(*) AS adulteration_alerts
                FROM milk_records
                WHERE user_id = %s AND author_id = %s 
                  AND (adulteration_urea != 'Negative' 
                    OR adulteration_starch != 'Negative' 
                    OR adulteration_detergent != 'Negative' 
                    OR adulteration_water > 0)
                  AND date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
            """, (user_id, author_id))
        else:
            cur.execute("""
                SELECT COUNT(*) AS adulteration_alerts
                FROM milk_records
                WHERE author_id = %s 
                  AND (adulteration_urea != 'Negative' 
                    OR adulteration_starch != 'Negative' 
                    OR adulteration_detergent != 'Negative' 
                    OR adulteration_water > 0)
                  AND date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
            """, (author_id,))
        adulteration_count = (cur.fetchone() or {}).get("adulteration_alerts", 0)

        # Advisory logic
        if user_id:
            advisory = "Your FAT and SNF parameters are within the recommended benchmark. Maintain steady clean water and balanced green fodder intake."
            if avg_fat > 0 and avg_fat < 3.8:
                advisory = "Your average FAT is below 3.8%. Consider adding bypass fat (100g/day) and supplementing with mineral mixtures to lift solids."
            if adulteration_count > 0:
                advisory += f" Note: {adulteration_count} collection records had water dilution or adulteration flags recorded by the center."
            potential_increase = Decimal(str(round(avg_qty * 30 * 1.5, 2)))
            insight = f"You could earn approximately ₹{potential_increase} more per month if you increase your average FAT by just 0.2%!"
        else:
            advisory = f"Center Quality Benchmark: 30-Day center average FAT stands at {avg_fat}%. Overall milk intake quality is solid across registered members."
            if avg_fat > 0 and avg_fat < 3.8:
                advisory = f"Center alert: Average center FAT is {avg_fat}%, below optimum 4.0%. Advise cattle-feed mineral enhancement to members."
            if adulteration_count > 0:
                advisory += f" Attention: {adulteration_count} deliveries had adulteration or water dilution flags in the last 30 days."
            insight = f"Center collected {avg_qty:.1f} L totaling ₹{float(earnings):,.2f} over the last 30 days. Increasing member average fat by 0.2% boosts overall payout yield by ~₹{float(avg_qty * 1.2):,.2f}!"

        # Feature B: Herd context & insights
        herd_context = {}
        herd_insights = []
        if user_id:
            herd_context = build_herd_context(author_id, user_id)
            rule_insights = generate_herd_insights(herd_context)
            herd_insights = rephrase_with_llm(rule_insights, herd_context)

        response_payload = {
            "success": True,
            "stats": {
                "avg_fat": avg_fat,
                "avg_qty": avg_qty,
                "total_earnings_30d": float(earnings),
                "adulteration_flags_30d": adulteration_count
            },
            "ai_advisory": advisory,
            "ai_insight": insight,
            "herd_insights": herd_insights,
            "herd_context": herd_context
        }

        # Cache per farmer per day
        if user_id:
            save_cached_insights(author_id, user_id, response_payload)

        return jsonify(response_payload)
    finally:
        cur.close()
        con.close()


@app.route("/api/farmer/request_update", methods=["POST"])
@role_required("farmer")
def api_farmer_request_update():
    user_id, author_id = get_logged_in_farmer()
    if not user_id or not author_id:
        return jsonify(success=False, error="Unauthorized: Active farmer session required"), 401

    data = request.json or {}
    field = clean_str(data.get("field"))
    value = clean_str(data.get("value"))

    allowed_fields = {
        "user_name", "phone", "bank_account_no", "ifsc_code",
        "aadhar_no", "bank_name", "card_reissue", "cash_advance", "feed_advance"
    }
    if not field or field not in allowed_fields:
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
        return jsonify(success=False, error="Invalid IFSC format (e.g. SBIN0001234)"), 400

    con = get_db()
    cur = con.cursor()
    try:
        cur.execute("""
            INSERT INTO update_requests (author_id, user_id, field_name, new_value, status)
            VALUES (%s, %s, %s, %s, 'pending')
        """, (author_id, user_id, field, value))
        con.commit()
        return jsonify(success=True, message=f"Request to update {field} submitted for admin review")
    finally:
        cur.close()
        con.close()


# ============================================================
# ✅ CASH ADVANCE & FEED ORDER REQUESTS (FARMER & ADMIN)
# ============================================================
@app.route("/api/farmer/requests", methods=["GET", "POST"])
@role_required("farmer")
def api_farmer_requests():
    body_data = request.get_json(silent=True) or {}
    req_uid = request.args.get("user_id") or body_data.get("user_id")
    req_aid = request.args.get("author_id") or body_data.get("author_id")
    uid, aid, err = get_tenant_and_farmer(req_uid, req_aid)
    if err:
        return err
    user_id = uid
    author_id = aid

    con = get_db()
    cur = con.cursor(dictionary=True)

    if request.method == "GET":
        try:
            cur.execute("""
                SELECT id, author_id, user_id, request_type, feed_type, quantity, amount,
                       note, status, admin_note, decided_at, created_at
                FROM farmer_requests
                WHERE user_id = %s AND author_id = %s
                ORDER BY created_at DESC, id DESC
            """, (user_id, author_id))
            rows = cur.fetchall()
            for r in rows:
                if r.get("created_at"):
                    r["created_at"] = str(r["created_at"])
                if r.get("decided_at"):
                    r["decided_at"] = str(r["decided_at"])
                for col in ["quantity", "amount"]:
                    if r.get(col) is not None:
                        try:
                            r[col] = float(Decimal(str(r[col])))
                        except Exception:
                            r[col] = 0.0
            return jsonify(success=True, data=rows)
        except Exception as e:
            app.logger.error("Error in api_farmer_requests GET: %s", str(e))
            return jsonify(success=False, error="Failed to fetch farmer requests"), 500
        finally:
            cur.close()
            con.close()

    # POST - Create Request
    data = body_data
    req_type = clean_str(data.get("request_type")).upper()
    if req_type not in ["CASH_ADVANCE", "FEED_ORDER"]:
        return jsonify(success=False, error="Invalid request_type. Must be CASH_ADVANCE or FEED_ORDER"), 400

    note = clean_str(data.get("note") or "")[:255]

    try:
        # Validation 1: One pending request per type
        cur.execute("""
            SELECT id FROM farmer_requests
            WHERE user_id = %s AND author_id = %s AND request_type = %s AND status = 'PENDING'
            LIMIT 1
        """, (user_id, author_id, req_type))
        if cur.fetchone():
            return jsonify(
                success=False,
                error=f"You already have a PENDING {req_type.replace('_', ' ').title()} request. Please wait for center review or cancel it before requesting again."
            ), 400

        if req_type == "CASH_ADVANCE":
            amt_val = clean_float(data.get("amount"), default=0.0)
            if amt_val <= 0:
                return jsonify(success=False, error="Please enter a valid cash advance amount greater than ₹0"), 400

            # Validation 2: Remaining eligible cap check (subtracts open advances)
            elig = _get_farmer_advance_eligibility(cur, author_id, user_id)
            earnings_15d = elig["earnings_15d"]
            cap_pct = elig["cap_percent"]
            max_allowed = elig["eligible_limit"]
            open_advance = elig["open_advance"]

            if amt_val > max_allowed:
                return jsonify(
                    success=False,
                    error=f"Requested amount ₹{amt_val:,.2f} exceeds your eligible limit of ₹{max_allowed:,.2f} ({cap_pct:.0f}% of 15-day earnings ₹{earnings_15d:,.2f} minus open advances ₹{open_advance:,.2f}).",
                    eligible_cap=max_allowed,
                    eligible_limit=max_allowed,
                    earnings_15d=earnings_15d,
                    open_advance=open_advance,
                    cap_percent=cap_pct
                ), 400

            cur.execute("""
                INSERT INTO farmer_requests (author_id, user_id, request_type, amount, note, status)
                VALUES (%s, %s, %s, %s, %s, 'PENDING')
            """, (author_id, user_id, req_type, amt_val, note))
            con.commit()
            return jsonify(
                success=True,
                message=f"Cash advance request for ₹{amt_val:.2f} submitted successfully for review.",
                request_id=cur.lastrowid
            )

        elif req_type == "FEED_ORDER":
            feed_type = clean_str(data.get("feed_type"))
            qty_val = clean_float(data.get("quantity"), default=0.0)
            if not feed_type:
                return jsonify(success=False, error="Feed type is required"), 400
            if qty_val <= 0:
                return jsonify(success=False, error="Please enter a valid quantity of bags (greater than 0)"), 400

            # Validation 3: Stock check if tracked in feed_types
            cur.execute("""
                SELECT id, stock_quantity, COALESCE(unit_price, 0.0) AS unit_price FROM feed_types
                WHERE author_id = %s AND (feed_name = %s OR feed_type = %s OR CONCAT(feed_name, ' (', feed_type, ')') = %s)
                LIMIT 1
            """, (author_id, feed_type, feed_type, feed_type))
            stock_row = cur.fetchone()
            unit_price_val = 0.0
            if stock_row:
                if stock_row.get("stock_quantity") is not None:
                    avail_stock = float(Decimal(str(stock_row.get("stock_quantity") or 0)))
                    if qty_val > avail_stock:
                        return jsonify(
                            success=False,
                            error=f"Insufficient inventory stock for {feed_type}. Requested: {qty_val} bags, Available in center stock: {avail_stock} bags."
                        ), 400
                if stock_row.get("unit_price") is not None:
                    unit_price_val = float(Decimal(str(stock_row.get("unit_price") or 0)))

            amt_val = clean_float(data.get("amount"), default=0.0)
            if amt_val <= 0 and unit_price_val > 0:
                amt_val = round(qty_val * unit_price_val, 2)

            cur.execute("""
                INSERT INTO farmer_requests (author_id, user_id, request_type, feed_type, quantity, amount, note, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, 'PENDING')
            """, (author_id, user_id, req_type, feed_type, qty_val, amt_val if amt_val > 0 else None, note))
            con.commit()
            return jsonify(
                success=True,
                message=f"Feed order for {qty_val} bag(s) of {feed_type} submitted successfully.",
                request_id=cur.lastrowid
            )

    except Exception as e:
        con.rollback()
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, error="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


@app.route("/api/farmer/requests/<int:id>/cancel", methods=["POST"])
@role_required("farmer")
def api_farmer_cancel_request(id):
    data = request.get_json(silent=True) or {}
    req_uid = data.get("user_id") or request.args.get("user_id")
    req_aid = data.get("author_id") or request.args.get("author_id")
    uid, aid, err = get_tenant_and_farmer(req_uid, req_aid)
    if err:
        return err
    user_id = uid
    author_id = aid

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT id, status, request_type FROM farmer_requests
            WHERE id = %s AND user_id = %s AND author_id = %s
        """, (id, user_id, author_id))
        r = cur.fetchone()
        if not r:
            return jsonify(success=False, error="Request not found"), 404
        if r["status"] != "PENDING":
            return jsonify(success=False, error=f"Cannot cancel a request that is already {r['status']}"), 400

        cur.execute("""
            UPDATE farmer_requests
            SET status = 'CANCELLED', decided_at = NOW()
            WHERE id = %s
        """, (id,))
        con.commit()
        return jsonify(success=True, message=f"{r['request_type'].replace('_', ' ').title()} request was cancelled.")
    except Exception as e:
        con.rollback()
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, error="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


# ============================================================
# ✅ ADMIN ENDPOINTS (LIST, APPROVE, REJECT REQUESTS)
# ============================================================
@app.route("/api/admin/requests", methods=["GET"])
@role_required("admin")
def api_admin_requests():
    aid, err = get_admin_tenant_id(request.args.get("author_id"))
    if err:
        return err
    author_id = aid

    status_filter = clean_str(request.args.get("status", "")).upper()
    req_type = clean_str(request.args.get("request_type", "")).upper()
    user_id_filter = clean_str(request.args.get("user_id", ""))

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        sql = """
            SELECT r.id, r.author_id, r.user_id, u.user_name, u.phone AS user_phone,
                   r.request_type, r.feed_type, r.quantity, r.amount,
                   r.note, r.status, r.admin_note, r.decided_at, r.created_at
            FROM farmer_requests r
            LEFT JOIN users u ON r.user_id = u.user_id AND r.author_id = u.author_id
            WHERE r.author_id = %s
        """
        params = [author_id]

        if user_id_filter:
            sql += " AND r.user_id = %s"
            params.append(user_id_filter)

        if status_filter:
            sql += " AND r.status = %s"
            params.append(status_filter)

        if req_type:
            sql += " AND r.request_type = %s"
            params.append(req_type)

        sql += " ORDER BY r.created_at DESC, r.id DESC"
        cur.execute(sql, params)
        rows = cur.fetchall()

        for row in rows:
            if row.get("created_at"):
                row["created_at"] = str(row["created_at"])
            if row.get("decided_at"):
                row["decided_at"] = str(row["decided_at"])
            for dec in ["quantity", "amount"]:
                if row.get(dec) is not None:
                    try:
                        row[dec] = float(Decimal(str(row[dec])))
                    except Exception:
                        row[dec] = 0.0

        return jsonify(success=True, data=rows)
    except Exception as e:
        app.logger.error("api_admin_requests error: %s", str(e))
        return jsonify(success=False, error="Failed to fetch requests"), 500
    finally:
        cur.close()
        con.close()


@app.route("/api/admin/requests/<int:id>/approve", methods=["POST"])
@role_required("admin")
def api_admin_approve_request(id):
    data = request.get_json(silent=True) or {}
    aid, err = get_admin_tenant_id(data.get("author_id"))
    if err:
        return err
    author_id = aid

    admin_note = clean_str((request.json or {}).get("admin_note") or "")[:255]

    con = get_db()
    # Explicit transaction management
    con.autocommit = False
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT * FROM farmer_requests
            WHERE id = %s AND author_id = %s FOR UPDATE
        """, (id, author_id))
        r = cur.fetchone()
        if not r:
            con.rollback()
            return jsonify(success=False, error="Request not found or not in your center"), 404

        if r["status"] != "PENDING":
            con.rollback()
            return jsonify(success=False, error=f"Request is already {r['status']}"), 400

        if session.get("user_id") and str(r["user_id"]) == str(session.get("user_id")):
            con.rollback()
            return jsonify(success=False, error="Separation of duties violation: You cannot approve your own request"), 403

        from datetime import date as dt_date, datetime as dt_datetime
        today = dt_date.today()

        if r["request_type"] == "CASH_ADVANCE":
            # Insert into advances table
            adv_amt = Decimal(str(r["amount"] or "0.00"))
            cur.execute("""
                INSERT INTO advances (author_id, user_id, date, amount, recovered, status, request_id)
                VALUES (%s, %s, %s, %s, 0.00, 'OPEN', %s)
            """, (author_id, r["user_id"], today, adv_amt, id))

        elif r["request_type"] == "FEED_ORDER":
            # Check feed stock and insert row into feed_details
            qty = Decimal(str(r["quantity"] or "1.00"))
            feed_type = r["feed_type"]
            amount = Decimal(str(r["amount"] or "0.00"))

            # Decrement stock if item tracked in feed_types
            cur.execute("""
                SELECT id, stock_quantity FROM feed_types
                WHERE author_id = %s AND (feed_name = %s OR feed_type = %s OR CONCAT(feed_name, ' (', feed_type, ')') = %s)
                FOR UPDATE
            """, (author_id, feed_type, feed_type, feed_type))
            stock_item = cur.fetchone()
            if stock_item and stock_item.get("stock_quantity") is not None:
                cur_stock = Decimal(str(stock_item["stock_quantity"] or "0.00"))
                if cur_stock < qty:
                    con.rollback()
                    return jsonify(
                        success=False,
                        error=f"Cannot approve: insufficient center stock for {feed_type}. Required: {qty}, Available: {cur_stock}"
                    ), 400
                new_stock = max(Decimal("0.00"), cur_stock - qty)
                cur.execute("""
                    UPDATE feed_types SET stock_quantity = %s WHERE id = %s
                """, (new_stock, stock_item["id"]))

            # Insert into feed_details linking request_id
            cur.execute("""
                INSERT INTO feed_details (author_id, user_id, date, feed_type, quantity, amount, request_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (author_id, r["user_id"], today, feed_type, qty, amount, id))

        # Mark farmer request as APPROVED
        cur.execute("""
            UPDATE farmer_requests
            SET status = 'APPROVED', admin_note = %s, decided_at = NOW()
            WHERE id = %s
        """, (admin_note, id))

        # Commit entire atomic transaction
        con.commit()

        req_label = "Cash Advance" if r["request_type"] == "CASH_ADVANCE" else "Feed Order"
        req_link = "passbookSection" if r["request_type"] == "CASH_ADVANCE" else "feedSection"
        note_suffix = f" Note: {admin_note}" if admin_note else ""
        notify(
            author_id,
            r["user_id"],
            "advance" if r["request_type"] == "CASH_ADVANCE" else "feed",
            f"{req_label} Approved",
            f"Your {req_label.lower()} request was approved by the collection center.{note_suffix}",
            link=req_link
        )
        return jsonify(
            success=True,
            message=f"{r['request_type'].replace('_', ' ').title()} approved and recorded successfully."
        )

    except Exception as e:
        con.rollback()
        app.logger.error("Approval error: %s", str(e))
        return jsonify(success=False, error="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


@app.route("/api/admin/requests/<int:id>/reject", methods=["POST"])
@role_required("admin")
def api_admin_reject_request(id):
    data = request.get_json(silent=True) or {}
    aid, err = get_admin_tenant_id(data.get("author_id"))
    if err:
        return err
    author_id = aid

    admin_note = clean_str((request.json or {}).get("admin_note") or "")[:255]

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT id, user_id, status, request_type FROM farmer_requests
            WHERE id = %s AND author_id = %s
        """, (id, author_id))
        r = cur.fetchone()
        if not r:
            return jsonify(success=False, error="Request not found"), 404
        if r["status"] != "PENDING":
            return jsonify(success=False, error=f"Request is already {r['status']}"), 400

        cur.execute("""
            UPDATE farmer_requests
            SET status = 'REJECTED', admin_note = %s, decided_at = NOW()
            WHERE id = %s
        """, (admin_note, id))
        con.commit()

        req_label = "Cash Advance" if r["request_type"] == "CASH_ADVANCE" else "Feed Order"
        req_link = "passbookSection" if r["request_type"] == "CASH_ADVANCE" else "feedSection"
        note_suffix = f" Reason: {admin_note}" if admin_note else ""
        notify(
            author_id,
            r["user_id"],
            "advance" if r["request_type"] == "CASH_ADVANCE" else "feed",
            f"{req_label} Rejected",
            f"Your {req_label.lower()} request was rejected by the collection center.{note_suffix}",
            link=req_link
        )
        return jsonify(success=True, message=f"{r['request_type'].replace('_', ' ').title()} request was rejected.")
    except Exception as e:
        con.rollback()
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, error="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


def _ensure_financial_columns(cur):
    """
    Ensures evolutionary columns for payout execution and advance tracking exist in MySQL.
    """
    try:
        cur.execute("""
            SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'payouts'
        """)
        p_cols = {r["COLUMN_NAME"].lower() if isinstance(r, dict) else r[0].lower() for r in cur.fetchall()}
        payout_col_defs = {
            "bank_name": "VARCHAR(100) DEFAULT NULL",
            "cycle_start": "DATE DEFAULT NULL",
            "cycle_end": "DATE DEFAULT NULL",
            "milk_litres": "DECIMAL(10,2) DEFAULT NULL",
            "milk_amount": "DECIMAL(10,2) DEFAULT NULL",
            "deductions": "DECIMAL(10,2) DEFAULT NULL",
            "status": "VARCHAR(20) DEFAULT 'Paid'",
        }
        for col_name, col_def in payout_col_defs.items():
            if col_name not in p_cols:
                cur.execute(f"ALTER TABLE payouts ADD COLUMN {col_name} {col_def}")
    except Exception as e:
        app.logger.warning("Could not verify/add columns on payouts: %s", str(e))

    try:
        cur.execute("""
            SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'advances'
        """)
        a_cols = {r["COLUMN_NAME"].lower() if isinstance(r, dict) else r[0].lower() for r in cur.fetchall()}
        if "cleared_date" not in a_cols:
            cur.execute("ALTER TABLE advances ADD COLUMN cleared_date DATE DEFAULT NULL")
        if "funding_bank" not in a_cols:
            cur.execute("ALTER TABLE advances ADD COLUMN funding_bank VARCHAR(100) DEFAULT NULL")
    except Exception as e:
        app.logger.warning("Could not verify/add columns on advances: %s", str(e))


def _mask_bank_last4(acct):
    s = str(acct or "").strip()
    if not s:
        return "Not Provided"
    digits = "".join(ch for ch in s if ch.isalnum())
    if len(digits) <= 4:
        return f"••••{digits}"
    return f"••••{digits[-4:]}"


def _format_dmy_str(val):
    if not val:
        return ""
    s = str(val)[:10]
    parts = s.split("-")
    if len(parts) == 3 and len(parts[0]) == 4:
        return f"{parts[2]}-{parts[1]}-{parts[0]}"
    return s


def _get_farmer_advance_eligibility(cur, author_id, user_id):
    from datetime import date as dt_date, timedelta
    cur.execute("SELECT advance_cap_percent FROM authors WHERE author_id=%s", (author_id,))
    a_row = cur.fetchone() or {}
    cap_pct = float(a_row.get("advance_cap_percent") if a_row.get("advance_cap_percent") is not None else 50.0)

    today = dt_date.today()
    date_15_days_ago = today - timedelta(days=15)

    cur.execute("""
        SELECT COALESCE(SUM(total_amount), 0) AS earnings_15d
        FROM milk_records
        WHERE user_id = %s AND author_id = %s AND date >= %s AND date <= %s
    """, (user_id, author_id, date_15_days_ago, today))
    earnings_15d = float(Decimal(str((cur.fetchone() or {}).get("earnings_15d") or "0.00")))

    cur.execute("""
        SELECT COALESCE(SUM(GREATEST(0, amount - recovered)), 0) AS open_advance
        FROM advances
        WHERE user_id = %s AND author_id = %s AND status = 'OPEN'
    """, (user_id, author_id))
    open_advance = float(Decimal(str((cur.fetchone() or {}).get("open_advance") or "0.00")))

    gross_cap = round((earnings_15d * cap_pct) / 100.0, 2)
    eligible_limit = max(0.0, round(gross_cap - open_advance, 2))
    return {
        "earnings_15d": round(earnings_15d, 2),
        "cap_percent": round(cap_pct, 2),
        "gross_cap": gross_cap,
        "open_advance": round(open_advance, 2),
        "eligible_limit": eligible_limit,
    }


# ============================================================
# ✅ ADMIN DIRECT ADVANCE DISBURSEMENT
# ============================================================
@app.route("/api/admin/issue_advance", methods=["POST"])
@role_required("admin")
def api_admin_issue_advance():
    data = request.get_json(silent=True) or {}
    aid, err = get_admin_tenant_id(data.get("author_id"))
    if err:
        return err
    author_id = aid
    user_id = clean_str(data.get("user_id"))
    amount = clean_float(data.get("amount"), default=0.0)
    note = clean_str(data.get("note") or "")[:255]
    adv_date = clean_str(data.get("date"))
    funding_bank = clean_str(data.get("funding_bank") or data.get("bank_name") or "")[:100]

    if not user_id:
        return jsonify(status="error", success=False, error="Supplier user_id is required", message="Supplier user_id is required"), 400
    if amount <= 0:
        return jsonify(status="error", success=False, error="Please enter an amount greater than ₹0.", message="Please enter an amount greater than ₹0."), 400

    from datetime import date as dt_date, timedelta
    today = dt_date.today()
    if not adv_date:
        adv_date = str(today)

    con = get_db()
    con.autocommit = False
    cur = con.cursor(dictionary=True)
    try:
        _ensure_financial_columns(cur)

        # Lock member row to prevent concurrent advance race conditions
        cur.execute("SELECT user_id FROM users WHERE user_id = %s AND author_id = %s FOR UPDATE", (user_id, author_id))
        if not cur.fetchone():
            con.rollback()
            return jsonify(status="error", success=False, error="Member not found under your center"), 404

        # Enforce Advance Limit Assessment
        cur.execute("SELECT advance_cap_percent FROM authors WHERE author_id=%s", (author_id,))
        a_row = cur.fetchone() or {}
        cap_pct = float(a_row.get("advance_cap_percent") if a_row.get("advance_cap_percent") is not None else 50.0)

        date_15_days_ago = today - timedelta(days=15)
        cur.execute("""
            SELECT COALESCE(SUM(total_amount), 0) AS earnings_15d
            FROM milk_records
            WHERE user_id = %s AND author_id = %s AND date >= %s AND date <= %s
        """, (user_id, author_id, date_15_days_ago, today))
        earnings_15d = float(Decimal(str((cur.fetchone() or {}).get("earnings_15d") or "0.00")))

        cur.execute("""
            SELECT COALESCE(SUM(GREATEST(0, amount - recovered)), 0) AS open_advance
            FROM advances
            WHERE user_id = %s AND author_id = %s AND status = 'OPEN'
        """, (user_id, author_id))
        open_advance = float(Decimal(str((cur.fetchone() or {}).get("open_advance") or "0.00")))

        gross_cap = round((earnings_15d * cap_pct) / 100.0, 2)
        eligible_ceiling = max(0.0, round(gross_cap - open_advance, 2))

        if amount > eligible_ceiling:
            con.rollback()
            err_msg = f"Amount exceeds the maximum limit of ₹{eligible_ceiling:,.2f}."
            return jsonify(
                status="error",
                success=False,
                error=err_msg,
                message=err_msg,
                eligible_ceiling=eligible_ceiling,
                gross_cap=gross_cap,
                open_advance=open_advance
            ), 400

        # Create auto-approved farmer_requests entry
        adv_type = clean_str(data.get("request_type") or data.get("type") or "CASH_ADVANCE").upper()
        type_label = "Loan" if "LOAN" in adv_type else "Advance"
        full_note = f"[{type_label}] " + (f"Funding: {funding_bank}. " if funding_bank else "") + (note or "Directly disbursed by center admin")
        cur.execute("""
            INSERT INTO farmer_requests (author_id, user_id, request_type, amount, note, status, admin_note, decided_at)
            VALUES (%s, %s, 'CASH_ADVANCE', %s, %s, 'APPROVED', %s, NOW())
        """, (author_id, user_id, amount, full_note, "Direct disbursement recorded by admin"))
        req_id = cur.lastrowid

        # Insert row into advances (active advances stored with status = 'OPEN')
        cur.execute("""
            INSERT INTO advances (author_id, user_id, date, amount, recovered, status, request_id, funding_bank)
            VALUES (%s, %s, %s, %s, 0.00, 'OPEN', %s, %s)
        """, (author_id, user_id, adv_date, amount, req_id, funding_bank or None))
        adv_id = cur.lastrowid

        con.commit()
        security_event("advance_issued", author_id=author_id, user_id=user_id, amount=str(amount), advance_id=adv_id)

        notify(
            author_id,
            user_id,
            "advance",
            "Cash Advance Disbursed",
            f"₹{amount:,.2f} cash advance disbursed on {_format_dmy_str(adv_date)}." + (f" Note: {note}" if note else ""),
            link="passbookSection"
        )
        return jsonify(
            status="success",
            success=True,
            message=f"Cash advance of ₹{amount:.2f} disbursed to member {user_id} successfully.",
            advance_id=adv_id,
            request_id=req_id,
            eligible_ceiling=eligible_ceiling
        )
    except Exception as e:
        con.rollback()
        app.logger.error("Internal error in issue_advance: %s", str(e))
        return jsonify(status="error", success=False, error="Something went wrong"), 500
    finally:
        cur.close()
        con.close()



# ============================================================
# ✅ ADVANCE SETTLEMENT & RECOVERY HELPER
# ============================================================
@app.route("/api/admin/settle_advances", methods=["POST"])
@role_required("admin")
def api_admin_settle_advances():
    """
    Settles/recovers open advances against member milk payouts,
    updating recovered amounts and setting status to 'CLEARED' when completed.
    """
    data = request.get_json(silent=True) or {}
    aid, err = get_admin_tenant_id(data.get("author_id"))
    if err:
        return err
    author_id = aid
    user_id = clean_str(data.get("user_id"))
    settle_amount = clean_float(data.get("amount"), default=0.0)

    if not user_id:
        return jsonify(success=False, error="user_id required"), 400
    if settle_amount <= 0:
        return jsonify(success=False, error="Settlement recovery amount must be positive"), 400

    con = get_db()
    con.autocommit = False
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT id, amount, recovered, status FROM advances
            WHERE author_id = %s AND user_id = %s AND status = 'OPEN'
            ORDER BY date ASC, id ASC FOR UPDATE
        """, (author_id, user_id))
        open_advances = cur.fetchall()

        if not open_advances:
            con.rollback()
            return jsonify(success=False, message="No OPEN advances found for this member"), 404

        remaining_to_recover = Decimal(str(settle_amount))
        total_recovered_now = Decimal("0.00")

        for adv in open_advances:
            if remaining_to_recover <= 0:
                break
            adv_id = adv["id"]
            orig_amt = Decimal(str(adv["amount"] or "0.00"))
            already_rec = Decimal(str(adv["recovered"] or "0.00"))
            outstanding = max(Decimal("0.00"), orig_amt - already_rec)

            if outstanding <= 0:
                cur.execute("UPDATE advances SET status = 'CLEARED' WHERE id = %s", (adv_id,))
                continue

            deduct = min(outstanding, remaining_to_recover)
            new_rec = already_rec + deduct
            new_status = "CLEARED" if new_rec >= orig_amt else "OPEN"

            cur.execute("""
                UPDATE advances
                SET recovered = %s, status = %s
                WHERE id = %s
            """, (new_rec, new_status, adv_id))

            remaining_to_recover -= deduct
            total_recovered_now += deduct

        con.commit()
        return jsonify(
            success=True,
            recovered=float(total_recovered_now),
            remaining_unallocated=float(remaining_to_recover),
            message=f"Recovered ₹{float(total_recovered_now):.2f} from open advances."
        )
    except Exception as e:
        con.rollback()
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, error="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


# ============================================================
# ✅ CENTER-WIDE FINANCIAL OVERVIEW & KPI AGGREGATION
# ============================================================
@app.route("/api/admin/center_financial_overview", methods=["GET"])
@role_required("admin")
def api_admin_center_financial_overview():
    """
    Center-Wide Financial Overview endpoint:
    Calculates the 5 Summary KPI cards for the active/selected billing cycle for the authenticated author_id:
    - Milk Credits (+): Total monetary credit accumulated from morning and evening milk collection entries in active cycle.
    - Feed Deductions (−): Total accumulated cost of cattle feed bags, silage, and mineral supplements issued on credit.
    - Open Advances (−): Outstanding unrecovered cash advances currently held by farmers (status = 'OPEN').
    - Total Payable (=): Center-wide net financial obligation to all farmers: sum(Milk Credits - Feed Deductions - Recovered Advances).
    - Paid / Not Paid Ratio: Count comparing members whose payments have cleared against members with pending dues (e.g., "12 / 18 Paid").
    """
    aid, err = get_admin_tenant_id(request.args.get("author_id"))
    if err:
        return err
    author_id = aid

    start_date = clean_str(request.args.get("start_date") or request.args.get("from_date") or request.args.get("from"))
    end_date = clean_str(request.args.get("end_date") or request.args.get("to_date") or request.args.get("to"))

    from datetime import date as dt_date, timedelta
    today = dt_date.today()
    if not start_date:
        start_date = str(dt_date(today.year, today.month, 1))
    if not end_date:
        if today.month == 12:
            next_month = dt_date(today.year + 1, 1, 1)
        else:
            next_month = dt_date(today.year, today.month + 1, 1)
        end_date = str(next_month - timedelta(days=1))

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        _ensure_financial_columns(cur)

        # 1. Milk Credits (+)
        cur.execute("""
            SELECT COALESCE(SUM(total_amount), 0) AS total_milk
            FROM milk_records
            WHERE author_id = %s AND date >= %s AND date <= %s
        """, (author_id, start_date, end_date))
        total_milk = Decimal(str((cur.fetchone() or {}).get("total_milk") or "0.00"))

        # 2. Feed Deductions (−)
        cur.execute("""
            SELECT COUNT(*) AS cnt FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'feed_details' AND COLUMN_NAME = 'author_id'
        """)
        has_author_feed = int((cur.fetchone() or {}).get("cnt") or 0) > 0

        if has_author_feed:
            cur.execute("""
                SELECT COALESCE(SUM(amount), 0) AS total_feed
                FROM feed_details
                WHERE author_id = %s AND date >= %s AND date <= %s
            """, (author_id, start_date, end_date))
        else:
            cur.execute("""
                SELECT COALESCE(SUM(f.amount), 0) AS total_feed
                FROM feed_details f
                JOIN users u ON f.user_id = u.user_id
                WHERE u.author_id = %s AND f.date >= %s AND f.date <= %s
            """, (author_id, start_date, end_date))
        total_feed = Decimal(str((cur.fetchone() or {}).get("total_feed") or "0.00"))

        # 3. Open Advances (−) currently held by farmers (status = 'OPEN')
        cur.execute("""
            SELECT COALESCE(SUM(GREATEST(0, amount - recovered)), 0) AS open_advances
            FROM advances
            WHERE author_id = %s AND status = 'OPEN'
        """, (author_id,))
        open_advances = Decimal(str((cur.fetchone() or {}).get("open_advances") or "0.00"))

        # 4. Recovered Advances in billing cycle
        cur.execute("""
            SELECT COALESCE(SUM(recovered), 0) AS recovered_advances
            FROM advances
            WHERE author_id = %s
              AND (
                  (cleared_date IS NOT NULL AND cleared_date >= %s AND cleared_date <= %s)
                  OR (cleared_date IS NULL AND status = 'CLEARED' AND date >= %s AND date <= %s)
              )
        """, (author_id, start_date, end_date, start_date, end_date))
        recovered_advances = Decimal(str((cur.fetchone() or {}).get("recovered_advances") or "0.00"))

        # 5. Total Payable (=) = sum(Milk Credits - Feed Deductions - Recovered Advances)
        total_payable = max(Decimal("0.00"), total_milk - total_feed - recovered_advances)

        # 6. Paid / Not Paid Ratio and Member Counts
        cur.execute("SELECT user_id, user_name FROM users WHERE author_id = %s", (author_id,))
        all_members = cur.fetchall()
        total_members_count = len(all_members)

        cur.execute("""
            SELECT user_id,
                   COALESCE(SUM(total_amount), 0) AS member_milk,
                   COUNT(*) AS milk_entries_count,
                   COALESCE(SUM(CASE WHEN payment_status = 'Paid' THEN 1 ELSE 0 END), 0) AS paid_entries_count,
                   COALESCE(SUM(CASE WHEN payment_status != 'Paid' THEN 1 ELSE 0 END), 0) AS unpaid_entries_count
            FROM milk_records
            WHERE author_id = %s AND date >= %s AND date <= %s
            GROUP BY user_id
        """, (author_id, start_date, end_date))
        member_milk_map = {str(r["user_id"]): r for r in cur.fetchall()}

        if has_author_feed:
            cur.execute("""
                SELECT user_id, COALESCE(SUM(amount), 0) AS member_feed
                FROM feed_details
                WHERE author_id = %s AND date >= %s AND date <= %s
                GROUP BY user_id
            """, (author_id, start_date, end_date))
        else:
            cur.execute("""
                SELECT f.user_id, COALESCE(SUM(f.amount), 0) AS member_feed
                FROM feed_details f
                JOIN users u ON f.user_id = u.user_id
                WHERE u.author_id = %s AND f.date >= %s AND f.date <= %s
                GROUP BY f.user_id
            """, (author_id, start_date, end_date))
        member_feed_map = {str(r["user_id"]): Decimal(str(r["member_feed"] or "0.00")) for r in cur.fetchall()}

        cur.execute("""
            SELECT user_id, COALESCE(SUM(GREATEST(0, amount - recovered)), 0) AS member_open_adv
            FROM advances
            WHERE author_id = %s AND status = 'OPEN'
            GROUP BY user_id
        """, (author_id,))
        member_adv_map = {str(r["user_id"]): Decimal(str(r["member_open_adv"] or "0.00")) for r in cur.fetchall()}

        cur.execute("""
            SELECT user_id, COALESCE(SUM(amount), 0) AS member_payouts, COUNT(*) AS payout_count
            FROM payouts
            WHERE author_id = %s AND date >= %s AND date <= %s
            GROUP BY user_id
        """, (author_id, start_date, end_date))
        member_pay_map = {str(r["user_id"]): r for r in cur.fetchall()}

        paid_members_count = 0
        unpaid_members_count = 0

        for mu in all_members:
            u_id = str(mu["user_id"])
            m_stat = member_milk_map.get(u_id, {})
            u_milk = Decimal(str(m_stat.get("member_milk") or "0.00"))
            paid_entries = int(m_stat.get("paid_entries_count") or 0)
            unpaid_entries = int(m_stat.get("unpaid_entries_count") or 0)

            u_feed = member_feed_map.get(u_id, Decimal("0.00"))
            u_open_adv = member_adv_map.get(u_id, Decimal("0.00"))
            p_stat = member_pay_map.get(u_id, {})
            p_count = int(p_stat.get("payout_count") or 0)

            net_due = u_milk - u_feed - u_open_adv

            if net_due > 0 and (unpaid_entries > 0 or p_count == 0):
                unpaid_members_count += 1
            elif p_count > 0 or (paid_entries > 0 and unpaid_entries == 0):
                paid_members_count += 1

        paid_ratio_display = f"{paid_members_count} / {unpaid_members_count} Paid"

        return jsonify(
            status="success",
            success=True,
            cycle={
                "start_date": start_date,
                "end_date": end_date
            },
            kpi={
                "milk_credits": float(round(total_milk, 2)),
                "feed_deductions": float(round(total_feed, 2)),
                "open_advances": float(round(open_advances, 2)),
                "recovered_advances": float(round(recovered_advances, 2)),
                "total_payable": float(round(total_payable, 2)),
                "paid_members_count": paid_members_count,
                "unpaid_members_count": unpaid_members_count,
                "total_members_count": total_members_count,
                "paid_ratio_display": paid_ratio_display
            }
        )
    except Exception as e:
        app.logger.error("Error in center_financial_overview: %s", str(e))
        return jsonify(status="error", success=False, error="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


# ============================================================
# ✅ ATOMIC PAYOUT EXECUTION
# ============================================================
@app.route("/api/admin/execute_payout", methods=["POST"])
@app.route("/api/admin/record_payout", methods=["POST"])
@role_required("admin")
def api_admin_execute_payout():
    """
    Atomic Payout Execution:
    - Safety Lockout Guard: Calculate member's closing balance/net payable. If closing balance <= 0,
      REJECT the transaction with HTTP 400 and error message:
      "Member has no dues or owes money to the center. Payout cannot be disbursed."
    - Generate Reference Number matching pattern: PAY-YYYYMMDD-XXXX.
    - Insert payout record into payouts table with user_id, amount, payment_mode, reference_no, bank_name, notes.
    - Transition all active advances for this member from status = 'OPEN' to status = 'CLEARED' with recovered = amount.
    - Update member's milk_records for the cycle to payment_status = 'Paid', recording payment_utr = reference_no and payment_date = NOW().
    - Return JSON with reference_no, amount, member_status = 'Paid', and cleared_advances_count.
    """
    data = request.get_json(silent=True) or {}
    aid, err = get_admin_tenant_id(data.get("author_id"))
    if err:
        return err
    author_id = aid
    user_id = clean_str(data.get("user_id"))
    amount = clean_float(data.get("amount"), default=0.0)
    payment_mode = clean_str(data.get("payment_mode") or "NET_BANKING").upper()
    bank_name = clean_str(data.get("bank_name") or "")[:100]
    notes = clean_str(data.get("notes") or "")[:255]
    payout_date = clean_str(data.get("date"))

    if not user_id:
        return jsonify(status="error", success=False, error="Member user_id is required", message="Member user_id is required"), 400
    if amount <= 0:
        return jsonify(status="error", success=False, error="Payout amount must be greater than ₹0", message="Payout amount must be greater than ₹0"), 400

    from datetime import date as dt_date, timedelta
    today = dt_date.today()
    if not payout_date:
        payout_date = str(today)

    start_date = clean_str(data.get("start_date") or data.get("from_date") or data.get("from"))
    end_date = clean_str(data.get("end_date") or data.get("to_date") or data.get("to"))
    if not start_date:
        start_date = str(dt_date(today.year, today.month, 1))
    if not end_date:
        if today.month == 12:
            next_month = dt_date(today.year + 1, 1, 1)
        else:
            next_month = dt_date(today.year, today.month + 1, 1)
        end_date = str(next_month - timedelta(days=1))

    con = get_db()
    con.autocommit = False
    cur = con.cursor(dictionary=True)
    try:
        _ensure_financial_columns(cur)

        # Verify and lock member row to prevent duplicate payout race conditions (TOCTOU)
        cur.execute("SELECT user_id, user_name FROM users WHERE author_id = %s AND user_id = %s FOR UPDATE", (author_id, user_id))
        user_row = cur.fetchone()
        if not user_row:
            con.rollback()
            return jsonify(status="error", success=False, error=f"Member {user_id} not found under your center"), 404

        # 1. Safety Lockout Guard: Calculate member's closing balance / net payable
        cur.execute("""
            SELECT COALESCE(SUM(total_amount), 0) AS total_milk,
                   COALESCE(SUM(quantity), 0) AS total_litres
            FROM milk_records
            WHERE author_id = %s AND user_id = %s AND date >= %s AND date <= %s
        """, (author_id, user_id, start_date, end_date))
        m_row = cur.fetchone() or {}
        m_milk = Decimal(str(m_row.get("total_milk") or "0.00"))
        m_litres = Decimal(str(m_row.get("total_litres") or "0.00"))

        cur.execute("""
            SELECT COUNT(*) AS cnt FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'feed_details' AND COLUMN_NAME = 'author_id'
        """)
        has_author_feed = int((cur.fetchone() or {}).get("cnt") or 0) > 0

        if has_author_feed:
            cur.execute("""
                SELECT COALESCE(SUM(amount), 0) AS total_feed
                FROM feed_details
                WHERE author_id = %s AND user_id = %s AND date >= %s AND date <= %s
            """, (author_id, user_id, start_date, end_date))
        else:
            cur.execute("""
                SELECT COALESCE(SUM(f.amount), 0) AS total_feed
                FROM feed_details f
                JOIN users u ON f.user_id = u.user_id
                WHERE u.author_id = %s AND f.user_id = %s AND f.date >= %s AND f.date <= %s
            """, (author_id, user_id, start_date, end_date))
        m_feed = Decimal(str((cur.fetchone() or {}).get("total_feed") or "0.00"))

        cur.execute("""
            SELECT COALESCE(SUM(GREATEST(0, amount - recovered)), 0) AS open_adv,
                   COALESCE(SUM(recovered), 0) AS rec_adv
            FROM advances
            WHERE author_id = %s AND user_id = %s
        """, (author_id, user_id))
        adv_res = cur.fetchone() or {}
        m_open_adv = Decimal(str(adv_res.get("open_adv") or "0.00"))
        m_rec_adv = Decimal(str(adv_res.get("rec_adv") or "0.00"))

        cur.execute("""
            SELECT COALESCE(SUM(amount), 0) AS cycle_payouts
            FROM payouts
            WHERE author_id = %s AND user_id = %s AND date >= %s AND date <= %s
        """, (author_id, user_id, start_date, end_date))
        m_cycle_pay = Decimal(str((cur.fetchone() or {}).get("cycle_payouts") or "0.00"))

        closing_balance = m_milk - m_feed - m_open_adv - m_rec_adv - m_cycle_pay

        if closing_balance <= Decimal("0.00"):
            con.rollback()
            return jsonify(
                status="error",
                success=False,
                error="Member has no dues or owes money to the center. Payout cannot be disbursed.",
                message="Member has no dues or owes money to the center. Payout cannot be disbursed.",
                closing_balance=float(round(closing_balance, 2))
            ), 400

        amount_dec = Decimal(str(amount)).quantize(Decimal("0.01"))
        if amount_dec > closing_balance:
            con.rollback()
            return jsonify(
                status="error",
                success=False,
                error=f"Payout amount (₹{amount_dec:,.2f}) exceeds closing balance (₹{closing_balance:,.2f}).",
                message=f"Payout amount (₹{amount_dec:,.2f}) exceeds closing balance (₹{closing_balance:,.2f}).",
                closing_balance=float(round(closing_balance, 2))
            ), 400

        # 2. Reference Number: Use user-provided reference_no or UTR, else auto-generate PAY-YYYYMMDD-XXXXXXXX
        import secrets, string
        custom_ref = clean_str(data.get("reference_no") or data.get("utr_number"))
        if custom_ref:
            ref_no = custom_ref[:100]
        else:
            suffix = ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(8))
            ref_no = f"PAY-{today.strftime('%Y%m%d')}-{suffix}"

        # 3. Insert into payouts (with cycle breakdown columns)
        total_deductions = m_feed + m_open_adv
        cur.execute("""
            INSERT INTO payouts (
                author_id, user_id, date, amount, payment_mode, reference_no, bank_name, notes,
                cycle_start, cycle_end, milk_litres, milk_amount, deductions, status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'Paid')
        """, (
            author_id, user_id, payout_date, amount, payment_mode, ref_no, bank_name or None, notes or None,
            start_date, end_date, m_litres, m_milk, total_deductions
        ))
        payout_id = cur.lastrowid

        # 4. Transition active advances from OPEN to CLEARED
        cur.execute("""
            SELECT id, amount, recovered FROM advances
            WHERE author_id = %s AND user_id = %s AND status = 'OPEN'
            FOR UPDATE
        """, (author_id, user_id))
        open_advances = cur.fetchall()
        cleared_advances_count = len(open_advances)

        for adv in open_advances:
            cur.execute("""
                UPDATE advances
                SET status = 'CLEARED',
                    recovered = amount,
                    cleared_date = %s
                WHERE id = %s
            """, (payout_date, adv["id"]))

        # 5. Update member's milk_records for the cycle to Paid
        cur.execute("""
            UPDATE milk_records
            SET payment_status = 'Paid',
                payment_utr = %s,
                payment_date = NOW()
            WHERE author_id = %s AND user_id = %s AND date >= %s AND date <= %s AND payment_status != 'Paid'
        """, (ref_no, author_id, user_id, start_date, end_date))

        con.commit()
        security_event("payout_executed", author_id=author_id, user_id=user_id, amount=str(amount_dec), reference_no=ref_no, payment_mode=payment_mode)

        notify(
            author_id,
            user_id,
            "payout",
            "Payment Settled",
            f"₹{float(Decimal(str(amount))):,.2f} settled via {payment_mode} on {_format_dmy_str(payout_date)} (Ref: {ref_no}) for {_format_dmy_str(start_date)} to {_format_dmy_str(end_date)}.",
            link="passbookSection"
        )
        return jsonify(
            status="success",
            success=True,
            reference_no=ref_no,
            amount=float(round(Decimal(str(amount)), 2)),
            member_status="Paid",
            cleared_advances_count=cleared_advances_count,
            message="Payout successfully disbursed and recorded",
            payout_id=payout_id
        )
    except Exception as e:
        con.rollback()
        app.logger.error("Internal error in execute_payout: %s", str(e))
        return jsonify(status="error", success=False, error="Something went wrong", message="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


# ============================================================
# ✅ MEMBER ADVANCE DETAILS & CEILING CALCULATION
# ============================================================
@app.route("/api/admin/member_advance_details/<user_id>", methods=["GET"])
@role_required("admin")
def api_admin_member_advance_details(user_id):
    aid, err = get_admin_tenant_id(request.args.get("author_id"))
    if err:
        return err
    author_id = aid

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("SELECT user_id, user_name, phone FROM users WHERE author_id = %s AND user_id = %s", (author_id, user_id))
        user_row = cur.fetchone() or {}
        user_name = user_row.get("user_name") or user_id
        phone = user_row.get("phone") or ""

        cur.execute("SELECT advance_cap_percent FROM authors WHERE author_id=%s", (author_id,))
        a_row = cur.fetchone() or {}
        cap_pct = float(a_row.get("advance_cap_percent") if a_row.get("advance_cap_percent") is not None else 50.0)

        from datetime import date as dt_date, timedelta
        today = dt_date.today()
        date_15_days_ago = today - timedelta(days=15)

        cur.execute("""
            SELECT COALESCE(SUM(total_amount), 0) AS earnings_15d
            FROM milk_records
            WHERE user_id = %s AND author_id = %s AND date >= %s AND date <= %s
        """, (user_id, author_id, date_15_days_ago, today))
        e_row = cur.fetchone() or {}
        earnings_15d = float(Decimal(str(e_row.get("earnings_15d") or "0.00")))

        cur.execute("""
            SELECT COALESCE(SUM(GREATEST(0, amount - recovered)), 0) AS open_advance
            FROM advances
            WHERE user_id = %s AND author_id = %s AND status = 'OPEN'
        """, (user_id, author_id))
        adv_row = cur.fetchone() or {}
        open_advance = float(Decimal(str(adv_row.get("open_advance") or "0.00")))

        gross_cap = round((earnings_15d * cap_pct) / 100.0, 2)
        eligible_ceiling = max(0.0, round(gross_cap - open_advance, 2))
        is_locked = bool(open_advance >= gross_cap)

        bal_info = compute_member_financial_balance(cur, author_id, user_id)
        closing_balance = float(bal_info.get("net_balance") or 0.0)

        return jsonify(
            status="success",
            success=True,
            user_id=user_id,
            user_name=user_name,
            phone=phone,
            earnings_15d=earnings_15d,
            cap_percent=cap_pct,
            gross_cap=gross_cap,
            open_advance=open_advance,
            eligible_ceiling=eligible_ceiling,
            max_give=eligible_ceiling,
            is_locked=is_locked,
            closing_balance=closing_balance
        )
    except Exception as e:
        app.logger.error("Error fetching member advance details: %s", str(e))
        return jsonify(status="error", success=False, error="Something went wrong"), 500
    finally:
        cur.close()
        con.close()



@app.route("/api/admin/member_bill/<user_id>", methods=["GET"])
@role_required("admin")
def api_admin_member_bill(user_id):
    """
    Returns itemized bill breakdown for a specific member:
    Opening balance + Total milk amount - Feed deduction - Advance cash recovered = Final amount to pay
    """
    aid, err = get_admin_tenant_id(request.args.get("author_id"))
    if err:
        return err
    author_id = aid
    user_id = clean_str(user_id)

    from datetime import date as dt_date, timedelta
    today = dt_date.today()
    start_date = clean_str(request.args.get("start_date") or request.args.get("from_date") or request.args.get("from"))
    end_date = clean_str(request.args.get("end_date") or request.args.get("to_date") or request.args.get("to"))
    if not start_date:
        start_date = str(dt_date(today.year, today.month, 1))
    if not end_date:
        if today.month == 12:
            next_month = dt_date(today.year + 1, 1, 1)
        else:
            next_month = dt_date(today.year, today.month + 1, 1)
        end_date = str(next_month - timedelta(days=1))

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        _ensure_financial_columns(cur)
        cur.execute("SELECT user_id, user_name, phone, bank_name, bank_account_no, ifsc_code FROM users WHERE author_id = %s AND user_id = %s", (author_id, user_id))
        user_row = cur.fetchone()
        if not user_row:
            return jsonify(status="error", success=False, error="Member not found under your center"), 404

        # Opening balance before start_date
        cur.execute("SELECT COALESCE(SUM(total_amount), 0) AS m_prior FROM milk_records WHERE author_id=%s AND user_id=%s AND date < %s", (author_id, user_id, start_date))
        m_prior = Decimal(str((cur.fetchone() or {}).get("m_prior") or "0.00"))

        cur.execute("SELECT COALESCE(SUM(amount), 0) AS p_prior FROM payouts WHERE author_id=%s AND user_id=%s AND date < %s", (author_id, user_id, start_date))
        p_prior = Decimal(str((cur.fetchone() or {}).get("p_prior") or "0.00"))

        cur.execute("""
            SELECT COUNT(*) AS cnt FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'feed_details' AND COLUMN_NAME = 'author_id'
        """)
        has_feed_aid = int((cur.fetchone() or {}).get("cnt") or 0) > 0

        if has_feed_aid:
            cur.execute("SELECT COALESCE(SUM(amount), 0) AS f_prior FROM feed_details WHERE author_id=%s AND user_id=%s AND date < %s", (author_id, user_id, start_date))
        else:
            cur.execute("SELECT COALESCE(SUM(f.amount), 0) AS f_prior FROM feed_details f JOIN users u ON f.user_id=u.user_id WHERE u.author_id=%s AND f.user_id=%s AND f.date < %s", (author_id, user_id, start_date))
        f_prior = Decimal(str((cur.fetchone() or {}).get("f_prior") or "0.00"))

        opening_balance = m_prior - p_prior - f_prior

        # Total milk in period
        cur.execute("SELECT COALESCE(SUM(total_amount), 0) AS total_milk FROM milk_records WHERE author_id=%s AND user_id=%s AND date >= %s AND date <= %s", (author_id, user_id, start_date, end_date))
        total_milk = Decimal(str((cur.fetchone() or {}).get("total_milk") or "0.00"))

        # Feed in period
        if has_feed_aid:
            cur.execute("SELECT COALESCE(SUM(amount), 0) AS total_feed FROM feed_details WHERE author_id=%s AND user_id=%s AND date >= %s AND date <= %s", (author_id, user_id, start_date, end_date))
        else:
            cur.execute("SELECT COALESCE(SUM(f.amount), 0) AS total_feed FROM feed_details f JOIN users u ON f.user_id=u.user_id WHERE u.author_id=%s AND f.user_id=%s AND f.date >= %s AND f.date <= %s", (author_id, user_id, start_date, end_date))
        total_feed = Decimal(str((cur.fetchone() or {}).get("total_feed") or "0.00"))

        # Advances to be recovered / already recovered
        cur.execute("SELECT COALESCE(SUM(GREATEST(0, amount - recovered)), 0) AS open_adv, COALESCE(SUM(recovered), 0) AS rec_adv FROM advances WHERE author_id=%s AND user_id=%s", (author_id, user_id))
        adv_row = cur.fetchone() or {}
        advance_recovered = Decimal(str(adv_row.get("open_adv") or "0.00")) + Decimal(str(adv_row.get("rec_adv") or "0.00"))

        # Already paid in this cycle
        cur.execute("SELECT COALESCE(SUM(amount), 0) AS paid_cycle FROM payouts WHERE author_id=%s AND user_id=%s AND date >= %s AND date <= %s", (author_id, user_id, start_date, end_date))
        paid_cycle = Decimal(str((cur.fetchone() or {}).get("paid_cycle") or "0.00"))

        final_amount = opening_balance + total_milk - total_feed - advance_recovered - paid_cycle
        final_amount_rounded = round(float(final_amount), 2)

        if final_amount_rounded <= 0.0:
            if total_milk > 0 or paid_cycle > 0:
                payment_status = "Paid"
            else:
                payment_status = "No dues"
            can_disburse = False
            lockout_reason = "Member has no dues or owes money to the center. Payout cannot be disbursed."
        else:
            payment_status = "Not paid"
            can_disburse = True
            lockout_reason = None

        return jsonify(
            status="success",
            success=True,
            user_id=user_id,
            user_name=user_row.get("user_name") or user_id,
            phone=user_row.get("phone") or "",
            bank_name=user_row.get("bank_name") or "",
            bank_account_no=mask(user_row.get("bank_account_no"), keep=4) if user_row.get("bank_account_no") else "--",
            ifsc_code=user_row.get("ifsc_code") or "",
            start_date=start_date,
            end_date=end_date,
            opening_balance=round(float(opening_balance), 2),
            total_milk_amount=round(float(total_milk), 2),
            feed_deduction=round(float(total_feed), 2),
            advance_cash_recovered=round(float(advance_recovered), 2),
            paid_cycle=round(float(paid_cycle), 2),
            final_amount_to_pay=final_amount_rounded,
            payment_status=payment_status,
            can_disburse=can_disburse,
            lockout_reason=lockout_reason
        )
    except Exception as e:
        app.logger.error("Error in api_admin_member_bill: %s", str(e))
        return jsonify(status="error", success=False, error="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


# ============================================================
# ✅ PAYOUT & ADVANCE ACTIVITY STREAM
# ============================================================
@app.route("/api/admin/payout_activity", methods=["GET"])
@role_required("admin")
def api_admin_payout_activity():
    aid, err = get_admin_tenant_id(request.args.get("author_id"))
    if err:
        return err
    author_id = aid

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        _ensure_financial_columns(cur)

        # Fetch latest payouts
        cur.execute("""
            SELECT p.id, p.user_id, COALESCE(u.user_name, p.user_id) AS user_name,
                   p.date, p.amount, p.payment_mode, p.reference_no, 'PAYOUT' AS activity_type,
                   'Settled' AS status
            FROM payouts p
            LEFT JOIN users u ON p.user_id = u.user_id AND (u.author_id = p.author_id OR u.author_id IS NULL)
            WHERE p.author_id = %s
            ORDER BY p.date DESC, p.id DESC
            LIMIT 30
        """, (author_id,))
        payout_rows = cur.fetchall()

        # Fetch latest advances
        cur.execute("""
            SELECT a.id, a.user_id, COALESCE(u.user_name, a.user_id) AS user_name,
                   a.date, a.amount, 'CASH' AS payment_mode, CONCAT('ADV-', a.id) AS reference_no, 'ADVANCE' AS activity_type,
                   CASE WHEN a.status = 'OPEN' THEN 'Pending' ELSE 'Settled' END AS status
            FROM advances a
            LEFT JOIN users u ON a.user_id = u.user_id AND (u.author_id = a.author_id OR u.author_id IS NULL)
            WHERE a.author_id = %s
            ORDER BY a.date DESC, a.id DESC
            LIMIT 30
        """, (author_id,))
        adv_rows = cur.fetchall()

        combined = []
        for r in payout_rows + adv_rows:
            combined.append({
                "id": r["id"],
                "type": r["activity_type"],
                "activity_type": r["activity_type"],
                "reference_no": r["reference_no"] or f"REF-{r['id']}",
                "user_id": r["user_id"],
                "user_name": r["user_name"],
                "amount": float(Decimal(str(r["amount"] or "0.00"))),
                "date": str(r["date"])[:10],
                "status": r["status"],
                "payment_mode": r.get("payment_mode") or "CASH"
            })
        combined.sort(key=lambda x: (x["date"], x["id"]), reverse=True)
        return jsonify(
            status="success",
            success=True,
            activities=combined[:30],
            data=combined[:30]
        )
    except Exception as e:
        app.logger.error("Error fetching payout activity: %s", str(e))
        return jsonify(status="error", success=False, error="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


# ============================================================
# ✅ MEMBER PAYOUT PORTAL DATA (REAL DB RECORDS)
# ============================================================
@app.route("/api/admin/member_payout_portal_data", methods=["GET"])
@role_required("admin")
def api_admin_member_payout_portal_data():
    """
    Returns real database records for the Member payout portal tab:
    - members (users under author_id)
    - milk_entries within [from_date, to_date]
    - feed_purchases within [from_date, to_date]
    - disburse_history (advances + payouts under author_id)
    - advances (full list for accurate deduction calculations)
    - payouts (full list for settlement status calculations)
    - requests (farmer_requests under author_id)
    """
    aid, err = get_admin_tenant_id(request.args.get("author_id"))
    if err:
        return err
    author_id = aid

    from datetime import date as dt_date, timedelta
    today = dt_date.today()
    default_from = str(today - timedelta(days=6))
    default_to = str(today)

    from_date = clean_str(request.args.get("from_date") or request.args.get("start_date") or request.args.get("from")) or default_from
    to_date = clean_str(request.args.get("to_date") or request.args.get("end_date") or request.args.get("to")) or default_to

    if from_date > to_date:
        return jsonify(success=False, error="From date cannot be later than To date."), 400

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        _ensure_financial_columns(cur)

        # 1. Registered members
        cur.execute("""
            SELECT user_id, user_name
            FROM users
            WHERE author_id = %s
            ORDER BY user_id ASC
        """, (author_id,))
        members = [
            {"id": str(r["user_id"]), "name": r.get("user_name") or str(r["user_id"])}
            for r in cur.fetchall()
        ]

        # 2. Milk entries in range
        cur.execute("""
            SELECT id, user_id, date, quantity, fat, snf, total_amount
            FROM milk_records
            WHERE author_id = %s AND date >= %s AND date <= %s
            ORDER BY date ASC, id ASC
        """, (author_id, from_date, to_date))
        milk_entries = []
        for r in cur.fetchall():
            milk_entries.append({
                "id": r["id"],
                "memberId": str(r["user_id"]),
                "date": str(r["date"])[:10] if r.get("date") else "",
                "quantity": float(Decimal(str(r.get("quantity") or "0.00"))),
                "fat": float(Decimal(str(r.get("fat") or "0.00"))),
                "snf": float(Decimal(str(r.get("snf") or "0.00"))),
                "amount": float(Decimal(str(r.get("total_amount") or "0.00"))),
            })

        # 3. Feed purchases in range
        cur.execute("""
            SELECT COUNT(*) AS cnt FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'feed_details' AND COLUMN_NAME = 'author_id'
        """)
        has_feed_aid = int((cur.fetchone() or {}).get("cnt") or 0) > 0

        if has_feed_aid:
            cur.execute("""
                SELECT id, user_id, date, feed_type, quantity, amount
                FROM feed_details
                WHERE author_id = %s AND date >= %s AND date <= %s
                ORDER BY date ASC, id ASC
            """, (author_id, from_date, to_date))
        else:
            cur.execute("""
                SELECT f.id, f.user_id, f.date, f.feed_type, f.quantity, f.amount
                FROM feed_details f
                JOIN users u ON f.user_id = u.user_id
                WHERE u.author_id = %s AND f.date >= %s AND f.date <= %s
                ORDER BY f.date ASC, f.id ASC
            """, (author_id, from_date, to_date))
        feed_purchases = []
        for r in cur.fetchall():
            feed_purchases.append({
                "id": r["id"],
                "memberId": str(r["user_id"]),
                "date": str(r["date"])[:10] if r.get("date") else "",
                "note": r.get("feed_type") or "Feed purchase",
                "quantity": float(Decimal(str(r.get("quantity") or "0.00"))),
                "amount": float(Decimal(str(r.get("amount") or "0.00"))),
            })

        # 4. Advances (all rows for center so deductions and history match backend)
        cur.execute("""
            SELECT id, user_id, date, amount, recovered, status, funding_bank
            FROM advances
            WHERE author_id = %s
            ORDER BY date DESC, id DESC
        """, (author_id,))
        advances = []
        disburse_history = []
        for r in cur.fetchall():
            adv_amt = float(Decimal(str(r.get("amount") or "0.00")))
            adv_rec = float(Decimal(str(r.get("recovered") or "0.00")))
            adv_date = str(r["date"])[:10] if r.get("date") else ""
            status = (r.get("status") or "OPEN").upper()
            advances.append({
                "id": r["id"],
                "memberId": str(r["user_id"]),
                "date": adv_date,
                "amount": adv_amt,
                "recovered": adv_rec,
                "status": status,
                "fundingBank": r.get("funding_bank") or "",
            })
            disburse_history.append({
                "id": r["id"],
                "memberId": str(r["user_id"]),
                "date": adv_date,
                "type": "Advance",
                "note": f"Cash advance ({status.title()})",
                "mode": r.get("funding_bank") or "Cash",
                "amount": adv_amt,
            })

        # 5. Payouts (all rows for center)
        cur.execute("""
            SELECT id, user_id, date, amount, payment_mode, reference_no, notes, bank_name
            FROM payouts
            WHERE author_id = %s
            ORDER BY date DESC, id DESC
        """, (author_id,))
        payouts = []
        for r in cur.fetchall():
            p_amt = float(Decimal(str(r.get("amount") or "0.00")))
            p_date = str(r["date"])[:10] if r.get("date") else ""
            p_mode = r.get("payment_mode") or "Cash"
            p_note = r.get("notes") or (f"Ref: {r['reference_no']}" if r.get("reference_no") else "Payout settlement")
            payouts.append({
                "id": r["id"],
                "memberId": str(r["user_id"]),
                "date": p_date,
                "amount": p_amt,
                "mode": p_mode,
                "referenceNo": r.get("reference_no") or "",
                "note": p_note,
            })
            disburse_history.append({
                "id": 1000000 + int(r["id"]),
                "memberId": str(r["user_id"]),
                "date": p_date,
                "type": "Payout",
                "note": p_note,
                "mode": p_mode,
                "amount": p_amt,
            })

        disburse_history.sort(key=lambda x: (x["date"], x["id"]), reverse=True)

        # 6. Farmer requests
        cur.execute("""
            SELECT id, user_id, request_type, feed_type, quantity, amount, note, status, created_at
            FROM farmer_requests
            WHERE author_id = %s
            ORDER BY created_at DESC, id DESC
        """, (author_id,))
        requests_list = []
        for r in cur.fetchall():
            req_type = (r.get("request_type") or "").upper()
            amt = float(Decimal(str(r.get("amount") or "0.00")))
            qty = float(Decimal(str(r.get("quantity") or "0.00")))
            note = (r.get("note") or "").strip()
            if not note:
                if req_type == "CASH_ADVANCE":
                    note = f"Cash advance request of ₹{amt:,.2f}"
                elif req_type == "FEED_ORDER":
                    note = f"Feed order: {qty:g} x {r.get('feed_type') or 'Feed'}"
                else:
                    note = req_type.replace("_", " ").title() or "Member request"
            created = str(r["created_at"])[:10] if r.get("created_at") else ""
            requests_list.append({
                "id": str(r["id"]),
                "memberId": str(r["user_id"]),
                "date": created,
                "text": note,
                "isCash": req_type == "CASH_ADVANCE",
                "amount": amt,
                "status": (r.get("status") or "PENDING").lower(),
            })

        return jsonify(
            success=True,
            from_date=from_date,
            to_date=to_date,
            today=str(today),
            members=members,
            milkEntries=milk_entries,
            feedPurchases=feed_purchases,
            advances=advances,
            payouts=payouts,
            disburseHistory=disburse_history,
            requests=requests_list,
        )
    except Exception as e:
        app.logger.error("Error in api_admin_member_payout_portal_data: %s", str(e))
        return jsonify(success=False, error="Failed to load member payout data"), 500
    finally:
        cur.close()
        con.close()


@app.route("/api/admin/set_payout_settlement_status", methods=["POST"])
@role_required("admin")
def api_admin_set_payout_settlement_status():
    """
    Sets whether a member's payment for the given period is Settled or Not Settled.
    - If status == 'SETTLED' (or True):
      Updates milk_records for author_id, user_id in date range to payment_status = 'Paid'.
    - If status == 'NOT_SETTLED' (or False):
      Updates milk_records for author_id, user_id in date range to payment_status = 'Pending'.
    """
    data = request.get_json(silent=True) or {}
    aid, err = get_admin_tenant_id(data.get("author_id"))
    if err:
        return err
    author_id = aid

    user_id = clean_str(data.get("user_id"))
    if not user_id or user_id == "OVERALL":
        return jsonify(success=False, error="Valid Member user_id is required"), 400

    from_date = clean_str(data.get("from_date") or data.get("from"))
    to_date = clean_str(data.get("to_date") or data.get("to"))
    if data.get("is_settled") is not None:
        is_settle = bool(data.get("is_settled"))
    else:
        status_str = clean_str(data.get("status") or ("SETTLED" if data.get("settled") else "NOT_SETTLED")).upper()
        is_settle = status_str in ("SETTLED", "PAID", "TRUE", "1")

    from datetime import date as dt_date, timedelta
    today = dt_date.today()
    if not from_date:
        from_date = str(dt_date(today.year, today.month, 1))
    if not to_date:
        if today.month == 12:
            next_month = dt_date(today.year + 1, 1, 1)
        else:
            next_month = dt_date(today.year, today.month + 1, 1)
        to_date = str(next_month - timedelta(days=1))

    con = get_db()
    con.autocommit = False
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("SELECT user_id, user_name FROM users WHERE author_id = %s AND user_id = %s", (author_id, user_id))
        user_row = cur.fetchone()
        if not user_row:
            return jsonify(success=False, error=f"Member {user_id} not found under your author account"), 404

        u_name = user_row["user_name"]

        if is_settle:
            ref_no = clean_str(data.get("reference_no") or f"SETTLE-{today.strftime('%Y%m%d')}")[:50]
            cur.execute("""
                UPDATE milk_records
                SET payment_status = 'Paid',
                    payment_date = NOW(),
                    payment_utr = %s
                WHERE author_id = %s AND user_id = %s AND date BETWEEN %s AND %s AND payment_status != 'Paid'
            """, (ref_no, author_id, user_id, from_date, to_date))
            updated_count = cur.rowcount
            msg = f"Payment marked as Settled for {u_name} ({updated_count} records updated)."
        else:
            cur.execute("""
                UPDATE milk_records
                SET payment_status = 'Pending',
                    payment_date = NULL,
                    payment_utr = NULL
                WHERE author_id = %s AND user_id = %s AND date BETWEEN %s AND %s AND payment_status = 'Paid'
            """, (author_id, user_id, from_date, to_date))
            reverted_count = cur.rowcount
            msg = f"Payment marked as Not Settled (Pending) for {u_name} ({reverted_count} records reopened)."

        con.commit()

        if is_settle:
            notify(
                author_id,
                user_id,
                "payout",
                "Payment Marked Settled",
                f"Your milk payment for {_format_dmy_str(from_date)} to {_format_dmy_str(to_date)} has been marked as Settled.",
                link="passbookSection"
            )
        else:
            notify(
                author_id,
                user_id,
                "payout",
                "Payment Status Updated",
                f"Your milk payment for {_format_dmy_str(from_date)} to {_format_dmy_str(to_date)} has been reopened as Pending.",
                link="passbookSection"
            )
        return jsonify(
            success=True,
            message=msg,
            user_id=user_id,
            user_name=u_name,
            is_settled=is_settle,
            payment_status="SETTLED" if is_settle else "NOT_SETTLED"
        )
    except Exception as e:
        con.rollback()
        app.logger.error("Error setting payout settlement status: %s", str(e))
        return jsonify(success=False, error="Failed to update settlement status"), 500
    finally:
        cur.close()
        con.close()




@app.route("/api/farmer/disputes", methods=["GET"])
@role_required("farmer")
def api_farmer_get_disputes():
    user_id, author_id = get_logged_in_farmer()
    if not user_id or not author_id:
        return jsonify(success=False, error="Unauthorized: Active farmer session required"), 401

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT d.id, d.record_id, d.user_id, d.author_id, d.query_text, d.status,
                   d.resolution_note, d.created_at, d.resolved_at,
                   m.date AS record_date, m.shift AS record_shift, m.quantity AS record_qty, m.total_amount AS record_amt
            FROM disputes d
            JOIN milk_records m ON d.record_id = m.id AND m.author_id = %s AND m.user_id = %s
            WHERE d.author_id = %s AND d.user_id = %s
            ORDER BY d.created_at DESC
        """, (author_id, user_id, author_id, user_id))
        rows = cur.fetchall()
        for r in rows:
            if r.get("created_at"):
                r["created_at"] = str(r["created_at"])
            if r.get("resolved_at"):
                r["resolved_at"] = str(r["resolved_at"])
            if r.get("record_date"):
                r["record_date"] = str(r["record_date"])
            for dec_col in ["record_qty", "record_amt"]:
                if r.get(dec_col) is not None:
                    r[dec_col] = float(Decimal(str(r[dec_col])))
        return jsonify(success=True, data=rows)
    finally:
        cur.close()
        con.close()


@app.route("/api/farmer/create_dispute", methods=["POST"])
@role_required("farmer")
def api_farmer_create_dispute():
    user_id, author_id = get_logged_in_farmer()
    if not user_id or not author_id:
        return jsonify(success=False, error="Unauthorized: Active farmer session required"), 401

    data = request.json or {}
    record_id = data.get("record_id")
    query_text = clean_str(data.get("query_text"))

    if not record_id or not query_text:
        return jsonify(success=False, error="record_id and query_text are required"), 400

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        # Validate that the record belongs to this farmer and author
        cur.execute("""
            SELECT id FROM milk_records
            WHERE id = %s AND user_id = %s AND author_id = %s
        """, (record_id, user_id, author_id))
        rec = cur.fetchone()
        if not rec:
            return jsonify(success=False, error="Invalid milk collection record ID"), 404

        cur.execute("""
            INSERT INTO disputes (record_id, user_id, author_id, query_text, status)
            VALUES (%s, %s, %s, %s, 'open')
        """, (record_id, user_id, author_id, query_text))
        con.commit()
        return jsonify(success=True, message="Dispute ticket created successfully")
    except Exception as e:
        con.rollback()
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, error="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


def notify(author_id, user_id, type, title, body, link=None):
    """
    Inserts an in-app notification row into `notifications`.
    Leaves SMS dispatch as a clearly marked TODO hook.
    """
    if not author_id or not user_id:
        return False
    con = get_db()
    cur = con.cursor()
    try:
        cur.execute("""
            INSERT INTO notifications (author_id, user_id, type, title, body, link, is_read)
            VALUES (%s, %s, %s, %s, %s, %s, 0)
        """, (author_id, user_id, type, title, body, link))
        con.commit()
        # TODO: Hook for external SMS dispatch when SMS integration is enabled for this center
        # e.g., if sms_enabled: send_sms(user_phone, f"{title}: {body}")
        return True
    except Exception as e:
        con.rollback()
        print(f"[NOTIFY ERROR] Failed to create notification: {e}")
        return False
    finally:
        cur.close()
        con.close()


@app.route("/api/farmer/notifications", methods=["GET"])
@role_required("farmer")
def api_farmer_notifications():
    user_id, author_id = get_logged_in_farmer()
    if not user_id or not author_id:
        return jsonify(success=False, error="Unauthorized: Active farmer session required"), 401

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT id, type, title, body, link, is_read, created_at
            FROM notifications
            WHERE user_id = %s AND author_id = %s
            ORDER BY created_at DESC
            LIMIT 50
        """, (user_id, author_id))
        notifs = cur.fetchall()
        for n in notifs:
            if n.get("created_at"):
                n["created_at"] = str(n["created_at"])

        cur.execute("""
            SELECT COUNT(*) AS unread_count
            FROM notifications
            WHERE user_id = %s AND author_id = %s AND is_read = 0
        """, (user_id, author_id))
        unread_row = cur.fetchone() or {}
        unread_count = int(unread_row.get("unread_count") or 0)

        return jsonify(success=True, data=notifs, unread_count=unread_count)
    finally:
        cur.close()
        con.close()


@app.route("/api/farmer/notifications/read", methods=["POST"])
@role_required("farmer")
def api_farmer_notifications_read():
    user_id, author_id = get_logged_in_farmer()
    if not user_id or not author_id:
        return jsonify(success=False, error="Unauthorized: Active farmer session required"), 401

    data = request.get_json(silent=True) or {}
    notif_id = data.get("id")

    con = get_db()
    cur = con.cursor()
    try:
        if notif_id and str(notif_id).lower() != "all":
            cur.execute("""
                UPDATE notifications
                SET is_read = 1
                WHERE id = %s AND user_id = %s AND author_id = %s
            """, (notif_id, user_id, author_id))
        else:
            cur.execute("""
                UPDATE notifications
                SET is_read = 1
                WHERE user_id = %s AND author_id = %s
            """, (user_id, author_id))
        con.commit()
        return jsonify(success=True, message="Notifications marked as read")
    except Exception as e:
        con.rollback()
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, error="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


@app.route("/api/farmer/slab-gap", methods=["GET"])
@role_required("farmer")
def api_farmer_slab_gap():
    """
    Slab-gap indicator endpoint.
    Retrieves 30-day average FAT, SNF, and average daily litres for the farmer (per milk_type).
    Simulates small increases in FAT and SNF using calc_rate to identify the next threshold jump.
    Returns {success, current_rate, fat_gap, snf_gap, est_monthly_gain, avg_daily_litres, milk_type, is_continuous}.
    """
    uid, aid, err = get_tenant_and_farmer(request.args.get("user_id"), request.args.get("author_id"))
    if err:
        return err
    user_id = uid
    author_id = aid

    milk_type = clean_str(request.args.get("milk_type") or "Cow")
    if milk_type not in ["Cow", "Buffalo"]:
        milk_type = "Cow"

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT 
                COALESCE(AVG(fat), 0) AS avg_fat,
                COALESCE(AVG(snf), 0) AS avg_snf,
                COALESCE(SUM(quantity), 0) AS total_litres,
                COUNT(DISTINCT date) AS active_days,
                COUNT(*) AS total_entries
            FROM milk_records
            WHERE author_id = %s AND user_id = %s AND milk_type = %s
              AND date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
        """, (author_id, user_id, milk_type))
        stats = cur.fetchone() or {}

        total_litres = float(stats.get("total_litres") or 0.0)
        active_days = max(int(stats.get("active_days") or 0), 1) if total_litres > 0 else 30
        avg_daily_litres = round(total_litres / active_days, 2) if total_litres > 0 else 0.0

        avg_fat = round(float(stats.get("avg_fat") or 0.0), 2)
        avg_snf = round(float(stats.get("avg_snf") or 0.0), 2)

        if avg_fat == 0.0 and avg_snf == 0.0:
            cur.execute("""
                SELECT fat, snf, quantity 
                FROM milk_records 
                WHERE author_id = %s AND user_id = %s AND milk_type = %s
                ORDER BY id DESC LIMIT 1
            """, (author_id, user_id, milk_type))
            last_rec = cur.fetchone()
            if last_rec:
                avg_fat = round(float(last_rec.get("fat") or 0.0), 2)
                avg_snf = round(float(last_rec.get("snf") or 0.0), 2)
                avg_daily_litres = round(float(last_rec.get("quantity") or 5.0), 2)
            else:
                avg_fat = 4.0 if milk_type == "Cow" else 6.5
                avg_snf = 8.5 if milk_type == "Cow" else 9.0
                avg_daily_litres = 5.0

        def calc_bound_rate(m_type, f_val, s_val):
            return calc_rate(m_type, f_val, s_val, author_id=author_id, con=con)

        current_rate = calc_bound_rate(milk_type, avg_fat, avg_snf)

        step_01_gain = round(calc_bound_rate(milk_type, avg_fat + 0.1, avg_snf) - current_rate, 2)
        step_02_gain = round(calc_bound_rate(milk_type, avg_fat + 0.2, avg_snf) - current_rate, 2)
        is_continuous = (step_01_gain > 0 and abs(step_02_gain - 2 * step_01_gain) < 0.05)

        fat_gap = first_gain(calc_bound_rate, milk_type, avg_fat, avg_snf, "fat", step=0.1, max_steps=15)
        snf_gap = first_gain(calc_bound_rate, milk_type, avg_fat, avg_snf, "snf", step=0.1, max_steps=15)

        best_gain_per_litre = 0.0
        if snf_gap and snf_gap.get("gain_per_litre", 0) > 0:
            best_gain_per_litre = snf_gap["gain_per_litre"]
        elif fat_gap and fat_gap.get("gain_per_litre", 0) > 0:
            best_gain_per_litre = fat_gap["gain_per_litre"]
        elif step_01_gain > 0:
            best_gain_per_litre = step_01_gain

        effective_litres = avg_daily_litres if avg_daily_litres > 0 else 5.0
        est_monthly_gain = round(best_gain_per_litre * effective_litres * 30, 2)

        return jsonify(
            success=True,
            milk_type=milk_type,
            avg_fat=avg_fat,
            avg_snf=avg_snf,
            avg_daily_litres=avg_daily_litres,
            current_rate=current_rate,
            fat_gap=fat_gap,
            snf_gap=snf_gap,
            gain_per_litre=best_gain_per_litre,
            step_01_fat_gain=step_01_gain,
            is_continuous=is_continuous,
            est_monthly_gain=est_monthly_gain
        )
    finally:
        cur.close()
        con.close()


@app.route("/api/farmer/advance_eligibility", methods=["GET"])
@role_required("farmer")
def api_farmer_advance_eligibility():
    uid, aid, err = get_tenant_and_farmer(request.args.get("user_id"), request.args.get("author_id"))
    if err:
        return err
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        _ensure_financial_columns(cur)
        elig = _get_farmer_advance_eligibility(cur, aid, uid)
        cur.execute("""
            SELECT id FROM farmer_requests
            WHERE author_id = %s AND user_id = %s AND request_type = 'CASH_ADVANCE' AND status = 'PENDING'
            LIMIT 1
        """, (aid, uid))
        has_pending = bool(cur.fetchone())
        return jsonify(success=True, has_pending_request=has_pending, **elig)
    except Exception as e:
        app.logger.error("Error in api_farmer_advance_eligibility: %s", str(e))
        return jsonify(success=False, error="Failed to load advance eligibility"), 500
    finally:
        cur.close()
        con.close()


@app.route("/api/farmer/advances", methods=["GET"])
@role_required("farmer")
def api_farmer_advances():
    uid, aid, err = get_tenant_and_farmer(request.args.get("user_id"), request.args.get("author_id"))
    if err:
        return err
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        _ensure_financial_columns(cur)
        # 1. Requests joined with advances (if approved)
        cur.execute("""
            SELECT r.id AS request_id,
                   r.amount AS requested_amount,
                   r.note,
                   r.status AS req_status,
                   r.admin_note,
                   r.decided_at,
                   r.created_at,
                   a.id AS advance_id,
                   a.date AS advance_date,
                   a.amount AS approved_amount,
                   a.recovered AS amount_recovered,
                   a.status AS adv_status
            FROM farmer_requests r
            LEFT JOIN advances a ON a.request_id = r.id AND a.author_id = r.author_id AND a.user_id = r.user_id
            WHERE r.author_id = %s AND r.user_id = %s AND r.request_type = 'CASH_ADVANCE'
            ORDER BY r.created_at DESC, r.id DESC
        """, (aid, uid))
        rows = cur.fetchall()
        seen_adv_ids = set()
        results = []
        for r in rows:
            if r.get("advance_id") is not None:
                seen_adv_ids.add(r["advance_id"])
            req_amt = float(Decimal(str(r.get("requested_amount") or "0.00")))
            app_amt = float(Decimal(str(r["approved_amount"]))) if r.get("approved_amount") is not None else None
            rec_amt = float(Decimal(str(r["amount_recovered"]))) if r.get("amount_recovered") is not None else (0.0 if app_amt is not None else None)
            bal_due = round(max(0.0, (app_amt or 0.0) - (rec_amt or 0.0)), 2) if app_amt is not None else None
            req_status = (r.get("req_status") or "PENDING").upper()
            adv_status = (r.get("adv_status") or "").upper()
            display_status = "CLEARED" if adv_status == "CLEARED" else req_status
            req_date = str(r.get("created_at") or r.get("advance_date") or "")[:10]
            results.append({
                "id": f"REQ-{r['request_id']}",
                "request_id": r["request_id"],
                "advance_id": r.get("advance_id"),
                "request_date": req_date,
                "requested_amount": req_amt,
                "approved_amount": app_amt,
                "status": display_status,
                "request_status": req_status,
                "advance_status": adv_status or None,
                "amount_recovered": rec_amt,
                "balance_due": bal_due,
                "note": r.get("note") or "",
                "admin_note": r.get("admin_note") or "",
                "decided_at": str(r["decided_at"]) if r.get("decided_at") else None,
                "can_cancel": req_status == "PENDING",
            })

        # 2. Direct admin-issued advances not linked to a farmer_requests row
        cur.execute("""
            SELECT id, date, amount, recovered, status
            FROM advances
            WHERE author_id = %s AND user_id = %s
            ORDER BY date DESC, id DESC
        """, (aid, uid))
        for a in cur.fetchall():
            if a["id"] in seen_adv_ids:
                continue
            app_amt = float(Decimal(str(a.get("amount") or "0.00")))
            rec_amt = float(Decimal(str(a.get("recovered") or "0.00")))
            bal_due = round(max(0.0, app_amt - rec_amt), 2)
            a_status = (a.get("status") or "OPEN").upper()
            results.append({
                "id": f"ADV-{a['id']}",
                "request_id": None,
                "advance_id": a["id"],
                "request_date": str(a.get("date") or "")[:10],
                "requested_amount": app_amt,
                "approved_amount": app_amt,
                "status": "CLEARED" if a_status == "CLEARED" else "APPROVED",
                "request_status": "APPROVED",
                "advance_status": a_status,
                "amount_recovered": rec_amt,
                "balance_due": bal_due,
                "note": "Direct center advance",
                "admin_note": "",
                "decided_at": None,
                "can_cancel": False,
            })

        results.sort(key=lambda x: (x["request_date"] or "", x["id"]), reverse=True)
        return jsonify(success=True, data=results)
    except Exception as e:
        app.logger.error("Error in api_farmer_advances: %s", str(e))
        return jsonify(success=False, error="Failed to load advance history"), 500
    finally:
        cur.close()
        con.close()


@app.route("/api/farmer/payments", methods=["GET"])
@role_required("farmer")
def api_farmer_payments():
    uid, aid, err = get_tenant_and_farmer(request.args.get("user_id"), request.args.get("author_id"))
    if err:
        return err
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        _ensure_financial_columns(cur)
        cur.execute("""
            SELECT id, date, amount, payment_mode, reference_no, notes, bank_name,
                   cycle_start, cycle_end, milk_litres, milk_amount, deductions, status
            FROM payouts
            WHERE author_id = %s AND user_id = %s
            ORDER BY date DESC, id DESC
        """, (aid, uid))
        payout_rows = cur.fetchall()
        payments = []
        seen_utrs = set()

        for p in payout_rows:
            utr = (p.get("reference_no") or "").strip()
            if utr:
                seen_utrs.add(utr)
            c_start = str(p["cycle_start"])[:10] if p.get("cycle_start") else None
            c_end = str(p["cycle_end"])[:10] if p.get("cycle_end") else None
            m_litres = float(Decimal(str(p["milk_litres"]))) if p.get("milk_litres") is not None else None
            m_amount = float(Decimal(str(p["milk_amount"]))) if p.get("milk_amount") is not None else None
            ded = float(Decimal(str(p["deductions"]))) if p.get("deductions") is not None else None

            if (m_amount is None or m_litres is None) and utr:
                cur.execute("""
                    SELECT COALESCE(SUM(quantity), 0) AS qty, COALESCE(SUM(total_amount), 0) AS amt,
                           MIN(date) AS min_d, MAX(date) AS max_d
                    FROM milk_records
                    WHERE author_id = %s AND user_id = %s AND payment_utr = %s
                """, (aid, uid, utr))
                mr = cur.fetchone() or {}
                if mr.get("min_d"):
                    if m_litres is None:
                        m_litres = float(Decimal(str(mr.get("qty") or "0.00")))
                    if m_amount is None:
                        m_amount = float(Decimal(str(mr.get("amt") or "0.00")))
                    if not c_start:
                        c_start = str(mr["min_d"])[:10]
                    if not c_end:
                        c_end = str(mr["max_d"])[:10]

            billing_cycle = f"{_format_dmy_str(c_start)} to {_format_dmy_str(c_end)}" if (c_start and c_end) else None
            payments.append({
                "id": p["id"],
                "paid_date": str(p["date"])[:10] if p.get("date") else "",
                "cycle_start": c_start,
                "cycle_end": c_end,
                "billing_cycle": billing_cycle,
                "milk_litres": m_litres,
                "milk_amount": m_amount,
                "deductions": ded,
                "net_paid": float(Decimal(str(p.get("amount") or "0.00"))),
                "utr": utr or "-",
                "payment_mode": p.get("payment_mode") or "Cash",
                "status": p.get("status") or "Paid",
                "notes": p.get("notes") or "",
                "receipt_url": f"/api/farmer/payments/{p['id']}/receipt",
            })

        return jsonify(success=True, data=payments)
    except Exception as e:
        app.logger.error("Error in api_farmer_payments: %s", str(e))
        return jsonify(success=False, error="Failed to load payment history"), 500
    finally:
        cur.close()
        con.close()


@app.route("/api/farmer/payments/<int:payout_id>/receipt", methods=["GET"])
@role_required("farmer")
def api_farmer_payment_receipt(payout_id):
    uid, aid, err = get_tenant_and_farmer(request.args.get("user_id"), request.args.get("author_id"))
    if err:
        return err
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        _ensure_financial_columns(cur)
        cur.execute("""
            SELECT p.id, p.date, p.amount, p.payment_mode, p.reference_no, p.notes, p.bank_name,
                   p.cycle_start, p.cycle_end, p.milk_litres, p.milk_amount, p.deductions, p.status,
                   u.user_name, u.phone, u.bank_account_no, u.bank_name AS user_bank_name, u.ifsc_code,
                   a.milk_center_name, a.author_name, a.phone AS center_phone
            FROM payouts p
            LEFT JOIN users u ON u.user_id = p.user_id AND u.author_id = p.author_id
            LEFT JOIN authors a ON a.author_id = p.author_id
            WHERE p.id = %s AND p.author_id = %s AND p.user_id = %s
        """, (payout_id, aid, uid))
        p = cur.fetchone()
        if not p:
            return jsonify(success=False, error="Payout receipt not found"), 404

        c_start = str(p["cycle_start"])[:10] if p.get("cycle_start") else None
        c_end = str(p["cycle_end"])[:10] if p.get("cycle_end") else None
        cycle_label = f"{_format_dmy_str(c_start)} to {_format_dmy_str(c_end)}" if (c_start and c_end) else "—"
        m_litres = f"{float(Decimal(str(p['milk_litres']))):.2f} L" if p.get("milk_litres") is not None else "—"
        m_amount = f"Rs. {float(Decimal(str(p['milk_amount']))):,.2f}" if p.get("milk_amount") is not None else "—"
        ded = f"Rs. {float(Decimal(str(p['deductions']))):,.2f}" if p.get("deductions") is not None else "—"
        net_paid = f"Rs. {float(Decimal(str(p.get('amount') or '0.00'))):,.2f}"
        masked_acct = _mask_bank_last4(p.get("bank_account_no"))

        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.units import inch

        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=0.7 * inch, bottomMargin=0.7 * inch)
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle("PayoutTitle", parent=styles["Heading1"], fontSize=18, textColor=colors.HexColor("#1F4EAA"), alignment=1, spaceAfter=4)
        sub_style = ParagraphStyle("PayoutSub", parent=styles["Normal"], fontSize=10, textColor=colors.HexColor("#64748B"), alignment=1, spaceAfter=14)
        center_name = xml_sax.escape(p.get("milk_center_name") or p.get("author_name") or "Milk Hub Dairy Center")

        story = [
            Paragraph(center_name, title_style),
            Paragraph("PAYOUT SETTLEMENT RECEIPT", sub_style),
        ]

        rows = [
            ["Receipt ID", f"PAY-{p['id']}"],
            ["Member", f"{p.get('user_name') or uid} ({uid})"],
            ["Paid Date", _format_dmy_str(p.get("date"))],
            ["Billing Cycle", cycle_label],
            ["UTR / Reference", p.get("reference_no") or "—"],
            ["Payment Mode", p.get("payment_mode") or "Cash"],
            ["Bank Account", f"{p.get('user_bank_name') or p.get('bank_name') or '—'} ({masked_acct})"],
            ["Milk Litres", m_litres],
            ["Milk Amount", m_amount],
            ["Deductions", ded],
            ["Net Paid", net_paid],
            ["Status", p.get("status") or "Paid"],
        ]
        if p.get("notes"):
            rows.append(["Notes", str(p["notes"])])

        tbl = Table(rows, colWidths=[2.1 * inch, 4.1 * inch])
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F1F5F9")),
            ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#334155")),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTNAME", (1, 10), (1, 10), "Helvetica-Bold"),
            ("TEXTCOLOR", (1, 10), (1, 10), colors.HexColor("#15803D")),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ]))
        story.append(tbl)
        story.append(Spacer(1, 0.3 * inch))
        story.append(Paragraph("This is a computer-generated payout receipt from Milk Hub ERP.", ParagraphStyle("Foot", parent=styles["Normal"], fontSize=8, textColor=colors.HexColor("#94A3B8"), alignment=1)))

        doc.build(story)
        buf.seek(0)
        return send_file(
            buf,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=f"Payout_Receipt_{p['id']}.pdf"
        )
    except Exception as e:
        app.logger.error("Error generating payout receipt: %s", str(e))
        return jsonify(success=False, error="Failed to generate payout receipt"), 500
    finally:
        cur.close()
        con.close()


@app.route("/api/farmer/passbook", methods=["GET"])
@role_required("farmer")
def api_farmer_passbook():
    uid, aid, err = get_tenant_and_farmer(request.args.get("user_id"), request.args.get("author_id"))
    if err:
        return err
    user_id = uid
    author_id = aid

    from_date = request.args.get("from", "").strip()
    to_date = request.args.get("to", "").strip()

    from datetime import date as dt_date, timedelta
    today = dt_date.today()
    if not from_date:
        from_date = str(dt_date(today.year, today.month, 1))
    if not to_date:
        # Default to end of current month or today
        if today.month == 12:
            next_month = dt_date(today.year + 1, 1, 1)
        else:
            next_month = dt_date(today.year, today.month + 1, 1)
        to_date = str(next_month - timedelta(days=1))

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        _ensure_financial_columns(cur)
        # Check if feed_details has author_id column dynamically
        cur.execute("""
            SELECT COUNT(*) AS cnt FROM information_schema.columns
            WHERE table_schema = DATABASE() AND table_name = 'feed_details' AND column_name = 'author_id'
        """)
        has_author_feed = int((cur.fetchone() or {}).get("cnt") or 0) > 0

        # 1. Calculate Opening Balance before from_date
        # Credits before from_date (Milk collections)
        cur.execute("""
            SELECT COALESCE(SUM(total_amount), 0) AS opening_credits
            FROM milk_records
            WHERE author_id = %s AND user_id = %s AND date < %s
        """, (author_id, user_id, from_date))
        op_credit_row = cur.fetchone() or {}
        opening_credits = Decimal(str(op_credit_row.get("opening_credits") or "0.00"))

        # Feed debits before from_date
        if has_author_feed:
            cur.execute("""
                SELECT COALESCE(SUM(amount), 0) AS opening_feed_debits
                FROM feed_details
                WHERE author_id = %s AND user_id = %s AND date < %s
            """, (author_id, user_id, from_date))
        else:
            cur.execute("""
                SELECT COALESCE(SUM(f.amount), 0) AS opening_feed_debits
                FROM feed_details f
                JOIN users u ON f.user_id = u.user_id
                WHERE u.author_id = %s AND u.user_id = %s AND f.date < %s
            """, (author_id, user_id, from_date))
        op_feed_row = cur.fetchone() or {}
        opening_feed_debits = Decimal(str(op_feed_row.get("opening_feed_debits") or "0.00"))

        # Cash advances disbursed before from_date
        cur.execute("""
            SELECT COALESCE(SUM(amount), 0) AS opening_advance_debits
            FROM advances
            WHERE author_id = %s AND user_id = %s AND date < %s
        """, (author_id, user_id, from_date))
        op_adv_row = cur.fetchone() or {}
        opening_advance_debits = Decimal(str(op_adv_row.get("opening_advance_debits") or "0.00"))

        # Payout debits before from_date
        cur.execute("""
            SELECT COALESCE(SUM(amount), 0) AS opening_payouts
            FROM payouts
            WHERE author_id = %s AND user_id = %s AND date < %s
        """, (author_id, user_id, from_date))
        op_dedicated_payouts = Decimal(str((cur.fetchone() or {}).get("opening_payouts") or "0.00"))

        cur.execute("""
            SELECT COALESCE(SUM(total_amount), 0) AS opening_payout_debits
            FROM milk_records
            WHERE author_id = %s AND user_id = %s 
              AND payment_status = 'Paid'
              AND (
                (payment_date IS NOT NULL AND DATE(payment_date) < %s)
                OR (payment_date IS NULL AND date < %s)
              )
        """, (author_id, user_id, from_date, from_date))
        op_payout_row = cur.fetchone() or {}
        opening_payout_debits = op_dedicated_payouts + Decimal(str(op_payout_row.get("opening_payout_debits") or "0.00"))

        # Opening balance = amount payable to farmer
        opening_balance = opening_credits - opening_feed_debits - opening_advance_debits - opening_payout_debits

        # 2. Query period entries: Milk Credits
        cur.execute("""
            SELECT id, date, 'MILK' AS type, CONCAT(shift, ' - ', quantity, ' L') AS description,
                   total_amount AS credit, 0.00 AS debit, payment_status, payment_utr, payment_date, quantity
            FROM milk_records
            WHERE author_id = %s AND user_id = %s AND date BETWEEN %s AND %s
            ORDER BY date ASC, id ASC
        """, (author_id, user_id, from_date, to_date))
        period_milk = cur.fetchall()

        # 3. Query period entries: Feed Debits
        if has_author_feed:
            cur.execute("""
                SELECT id, date, 'FEED' AS type, CONCAT(feed_type, ' × ', quantity) AS description,
                       0.00 AS credit, amount AS debit, '-' AS payment_status, '-' AS payment_utr, NULL AS payment_date
                FROM feed_details
                WHERE author_id = %s AND user_id = %s AND date BETWEEN %s AND %s
                ORDER BY date ASC, id ASC
            """, (author_id, user_id, from_date, to_date))
        else:
            cur.execute("""
                SELECT f.id, f.date, 'FEED' AS type, CONCAT(f.feed_type, ' × ', f.quantity) AS description,
                       0.00 AS credit, f.amount AS debit, '-' AS payment_status, '-' AS payment_utr, NULL AS payment_date
                FROM feed_details f
                JOIN users u ON f.user_id = u.user_id
                WHERE u.author_id = %s AND u.user_id = %s AND f.date BETWEEN %s AND %s
                ORDER BY f.date ASC, f.id ASC
            """, (author_id, user_id, from_date, to_date))
        period_feed = cur.fetchall()

        # 3b. Query period entries: Cash Advance Debits (Disbursed)
        cur.execute("""
            SELECT id, date, 'ADVANCE' AS type,
                   CONCAT('Cash Advance Disbursed', IF(status = 'CLEARED', ' (Recovered)', ' (Open)')) AS description,
                   0.00 AS credit, amount AS debit, status AS payment_status, '-' AS payment_utr, NULL AS payment_date
            FROM advances
            WHERE author_id = %s AND user_id = %s AND date BETWEEN %s AND %s
            ORDER BY date ASC, id ASC
        """, (author_id, user_id, from_date, to_date))
        period_advances = cur.fetchall()

        # 4. Query period entries: Settled Payout Debits (Disbursed to farmer)
        cur.execute("""
            SELECT id, date, 'PAYOUT' AS type,
                   CONCAT('Payout Settled (', payment_mode, IF(reference_no IS NOT NULL AND reference_no != '', CONCAT(' • Ref: ', reference_no), ''), IF(notes IS NOT NULL AND notes != '', CONCAT(' • ', notes), ''), ')') AS description,
                   0.00 AS credit,
                   amount AS debit,
                   payment_mode, reference_no, notes
            FROM payouts
            WHERE author_id = %s AND user_id = %s AND date BETWEEN %s AND %s
            ORDER BY date ASC, id ASC
        """, (author_id, user_id, from_date, to_date))
        period_dedicated_payouts = cur.fetchall()

        cur.execute("""
            SELECT id, 
                   COALESCE(DATE(payment_date), date) AS date,
                   'PAYOUT' AS type,
                   CONCAT('Bank Payout Settled', IF(payment_utr IS NOT NULL AND payment_utr != '', CONCAT(' (UTR: ', payment_utr, ')'), '')) AS description,
                   0.00 AS credit,
                   total_amount AS debit,
                   payment_status, payment_utr, payment_date
            FROM milk_records
            WHERE author_id = %s AND user_id = %s
              AND payment_status = 'Paid'
              AND (
                (payment_date IS NOT NULL AND DATE(payment_date) BETWEEN %s AND %s)
                OR (payment_date IS NULL AND date BETWEEN %s AND %s)
              )
            ORDER BY date ASC, id ASC
        """, (author_id, user_id, from_date, to_date, from_date, to_date))
        period_legacy_payouts = cur.fetchall()

        # Combine all period transactions
        raw_events = []
        for m in period_milk:
            raw_events.append({
                "date": str(m["date"]),
                "type": m["type"],
                "description": m["description"],
                "credit": Decimal(str(m["credit"] or "0.00")),
                "debit": Decimal("0.00"),
                "order_weight": 1
            })
        for f in period_feed:
            raw_events.append({
                "date": str(f["date"]),
                "type": f["type"],
                "description": f["description"],
                "credit": Decimal("0.00"),
                "debit": Decimal(str(f["debit"] or "0.00")),
                "order_weight": 2
            })
        for a in period_advances:
            raw_events.append({
                "date": str(a["date"]),
                "type": a["type"],
                "description": a["description"],
                "credit": Decimal("0.00"),
                "debit": Decimal(str(a["debit"] or "0.00")),
                "order_weight": 3
            })
        for p in period_dedicated_payouts:
            raw_events.append({
                "date": str(p["date"]),
                "type": p["type"],
                "description": p["description"],
                "credit": Decimal("0.00"),
                "debit": Decimal(str(p["debit"] or "0.00")),
                "order_weight": 4
            })
        for lp in period_legacy_payouts:
            raw_events.append({
                "date": str(lp["date"]),
                "type": lp["type"],
                "description": lp["description"],
                "credit": Decimal("0.00"),
                "debit": Decimal(str(lp["debit"] or "0.00")),
                "order_weight": 4
            })

        # Sort chronologically, then by order weight (Credits before debits on same date)
        raw_events.sort(key=lambda x: (x["date"], x["order_weight"]))

        running_balance = opening_balance
        ledger_rows = []

        # Opening balance entry
        ledger_rows.append({
            "date": from_date,
            "type": "OPENING",
            "description": "Opening Balance (Carried Forward)",
            "credit": float(opening_balance) if opening_balance > 0 else 0.0,
            "debit": float(abs(opening_balance)) if opening_balance < 0 else 0.0,
            "balance": float(round(running_balance, 2))
        })

        # Calculate exact settlement breakdown components
        milk_total = sum(Decimal(str(m["credit"] or "0.00")) for m in period_milk)
        member_total_litres = sum(Decimal(str(m.get("quantity") or "0.00")) for m in period_milk)
        feed_total = sum(Decimal(str(f["debit"] or "0.00")) for f in period_feed)
        final_amount = milk_total - feed_total
        advance_total = sum(Decimal(str(a["debit"] or "0.00")) for a in period_advances)
        payout_total = sum(Decimal(str(p["debit"] or "0.00")) for p in period_dedicated_payouts) + sum(Decimal(str(lp["debit"] or "0.00")) for lp in period_legacy_payouts)

        total_credits = Decimal("0.00")
        total_debits = Decimal("0.00")

        for ev in raw_events:
            c = ev["credit"]
            d = ev["debit"]
            running_balance += (c - d)
            total_credits += c
            total_debits += d
            ledger_rows.append({
                "date": ev["date"],
                "type": ev["type"],
                "description": ev["description"],
                "credit": float(c),
                "debit": float(d),
                "balance": float(round(running_balance, 2))
            })

        closing_balance = running_balance
        cash_to_hand_over = closing_balance

        # 5. Fetch Member Bank Details & Payment Schedule Analytics
        cur.execute("""
            SELECT user_id, user_name, phone, bank_account_no, ifsc_code, bank_name
            FROM users
            WHERE author_id = %s AND user_id = %s
        """, (author_id, user_id))
        user_row = cur.fetchone() or {}

        # 6. Fetch Most Recent Received Payment (from dedicated payouts or milk records)
        cur.execute("""
            SELECT id, date, amount AS total_amount, reference_no AS payment_utr, payment_mode,
                   cycle_start, cycle_end, milk_litres, milk_amount, deductions, status, notes
            FROM payouts
            WHERE author_id = %s AND user_id = %s
            ORDER BY date DESC, id DESC
            LIMIT 1
        """, (author_id, user_id))
        last_dedicated_payout = cur.fetchone()

        cur.execute("""
            SELECT date, payment_date, total_amount, payment_utr, quantity
            FROM milk_records
            WHERE author_id = %s AND user_id = %s AND payment_status = 'Paid'
            ORDER BY COALESCE(payment_date, date) DESC, id DESC
            LIMIT 1
        """, (author_id, user_id))
        last_legacy_payment = cur.fetchone()

        last_payment_row = None
        is_dedicated_last = False
        if last_dedicated_payout and last_legacy_payment:
            d_d = str(last_dedicated_payout.get("date") or "")[:10]
            l_d = str(last_legacy_payment.get("payment_date") or last_legacy_payment.get("date") or "")[:10]
            if d_d >= l_d:
                last_payment_row = last_dedicated_payout
                is_dedicated_last = True
            else:
                last_payment_row = last_legacy_payment
        elif last_dedicated_payout:
            last_payment_row = last_dedicated_payout
            is_dedicated_last = True
        elif last_legacy_payment:
            last_payment_row = last_legacy_payment

        last_received_payment = None
        if last_payment_row:
            pay_date = last_payment_row.get("payment_date") or last_payment_row.get("date")
            pay_date_str = str(pay_date)[:10] if pay_date else ""
            days_ago = None
            if pay_date:
                try:
                    import datetime as dtm
                    if isinstance(pay_date, (dtm.date, dtm.datetime)):
                        p_d = pay_date.date() if isinstance(pay_date, dtm.datetime) else pay_date
                    else:
                        p_d = dtm.datetime.strptime(str(pay_date)[:10], "%Y-%m-%d").date()
                    days_ago = max(0, (today - p_d).days)
                except Exception:
                    days_ago = None

            p_id = last_payment_row.get("id") if is_dedicated_last else None
            c_start = str(last_payment_row.get("cycle_start"))[:10] if last_payment_row.get("cycle_start") else None
            c_end = str(last_payment_row.get("cycle_end"))[:10] if last_payment_row.get("cycle_end") else None
            m_litres = float(Decimal(str(last_payment_row["milk_litres"]))) if last_payment_row.get("milk_litres") is not None else None
            m_amount = float(Decimal(str(last_payment_row["milk_amount"]))) if last_payment_row.get("milk_amount") is not None else None
            p_ded = float(Decimal(str(last_payment_row["deductions"]))) if last_payment_row.get("deductions") is not None else None
            p_utr = last_payment_row.get("payment_utr") or "-"
            p_status = last_payment_row.get("status") or "Paid"

            if is_dedicated_last and (m_litres is None or m_amount is None) and p_utr and p_utr != "-":
                cur.execute("""
                    SELECT COALESCE(SUM(quantity), 0) AS qty, COALESCE(SUM(total_amount), 0) AS amt,
                           MIN(date) AS min_d, MAX(date) AS max_d
                    FROM milk_records
                    WHERE author_id = %s AND user_id = %s AND payment_utr = %s
                """, (author_id, user_id, p_utr))
                mr_agg = cur.fetchone() or {}
                if mr_agg.get("min_d"):
                    if m_litres is None:
                        m_litres = float(Decimal(str(mr_agg.get("qty") or "0.00")))
                    if m_amount is None:
                        m_amount = float(Decimal(str(mr_agg.get("amt") or "0.00")))
                    if not c_start:
                        c_start = str(mr_agg["min_d"])[:10]
                    if not c_end:
                        c_end = str(mr_agg["max_d"])[:10]
            elif not is_dedicated_last:
                m_litres = float(Decimal(str(last_payment_row.get("quantity") or "0.00")))
                m_amount = float(Decimal(str(last_payment_row.get("total_amount") or "0.00")))
                p_ded = 0.0

            billing_cycle = f"{_format_dmy_str(c_start)} to {_format_dmy_str(c_end)}" if (c_start and c_end) else None

            last_received_payment = {
                "payout_id": p_id,
                "date": pay_date_str,
                "amount": float(Decimal(str(last_payment_row.get("total_amount") or "0.00"))),
                "utr": p_utr,
                "days_ago": days_ago,
                "cycle_start": c_start,
                "cycle_end": c_end,
                "billing_cycle": billing_cycle,
                "milk_litres": m_litres,
                "milk_amount": m_amount,
                "deductions": p_ded,
                "status": p_status,
                "bank_last4": _mask_bank_last4(user_row.get("bank_account_no")),
                "receipt_url": f"/api/farmer/payments/{p_id}/receipt" if p_id else None,
            }

        # 7. Next Payout Schedule Cycle calculation (Dairies typically settle 10-day or 15-day bill cycles: 1st-10th, 11th-20th, 21st-EOM)
        curr_day = today.day
        if curr_day <= 10:
            cycle_end = dt_date(today.year, today.month, 10)
            next_payout_date = dt_date(today.year, today.month, 11)
        elif curr_day <= 20:
            cycle_end = dt_date(today.year, today.month, 20)
            next_payout_date = dt_date(today.year, today.month, 21)
        else:
            if today.month == 12:
                next_payout_date = dt_date(today.year + 1, 1, 1)
            else:
                next_payout_date = dt_date(today.year, today.month + 1, 1)
            cycle_end = next_payout_date - timedelta(days=1)

        days_to_payout = max(0, (next_payout_date - today).days)

        payment_schedule = {
            "cycle_label": f"10-Day Billing Cycle (Ending {cycle_end.strftime('%d-%m-%Y')})",
            "next_payout_date": next_payout_date.strftime("%d-%m-%Y"),
            "next_payout_date_iso": str(next_payout_date),
            "days_to_payout": days_to_payout,
            "status": f"{days_to_payout} day{'s' if days_to_payout != 1 else ''} to next cycle payout" if days_to_payout > 0 else "Disbursement scheduled today"
        }

        bank_details = {
            "account_no": _mask_bank_last4(user_row.get("bank_account_no")),
            "ifsc": user_row.get("ifsc_code") or "Not Provided",
            "bank_name": user_row.get("bank_name") or "Bank Account Not Linked"
        }

        member_details = {
            "user_id": user_row.get("user_id") or user_id,
            "user_name": user_row.get("user_name") or "--",
            "phone": user_row.get("phone") or "Not Provided"
        }

        # Calculate member-wise rollups for Overall Record view
        overall_members = []
        if user_id == "OVERALL":
            cur.execute("""
                SELECT user_id, user_name, phone, bank_name, bank_account_no, ifsc_code
                FROM users WHERE author_id = %s
                ORDER BY CAST(user_id AS UNSIGNED) ASC, user_id ASC
            """, (author_id,))
            mem_users = cur.fetchall()

            cur.execute("""
                SELECT user_id, 
                       COALESCE(SUM(quantity), 0) AS total_litres, 
                       COALESCE(SUM(total_amount), 0) AS total_milk,
                       COALESCE(SUM(CASE WHEN payment_status = 'Paid' THEN total_amount ELSE 0 END), 0) AS paid_milk,
                       COALESCE(SUM(CASE WHEN payment_status != 'Paid' THEN total_amount ELSE 0 END), 0) AS unpaid_milk,
                       COUNT(CASE WHEN payment_status != 'Paid' THEN 1 END) AS unpaid_count,
                       COUNT(*) AS total_count
                FROM milk_records WHERE author_id = %s AND date BETWEEN %s AND %s
                GROUP BY user_id
            """, (author_id, from_date, to_date))
            milk_map = {str(r["user_id"]): r for r in cur.fetchall()}

            if has_author_feed:
                cur.execute("""
                    SELECT user_id, feed_type, COALESCE(SUM(quantity), 0) AS qty, COALESCE(SUM(amount), 0) AS amt
                    FROM feed_details WHERE author_id = %s AND date BETWEEN %s AND %s
                    GROUP BY user_id, feed_type
                """, (author_id, from_date, to_date))
            else:
                cur.execute("""
                    SELECT f.user_id, f.feed_type, COALESCE(SUM(f.quantity), 0) AS qty, COALESCE(SUM(f.amount), 0) AS amt
                    FROM feed_details f
                    JOIN users u ON f.user_id = u.user_id
                    WHERE u.author_id = %s AND f.date BETWEEN %s AND %s
                    GROUP BY f.user_id, f.feed_type
                """, (author_id, from_date, to_date))
            feed_rows = cur.fetchall()
            feed_map = {}
            for fr in feed_rows:
                u_id = str(fr["user_id"])
                if u_id not in feed_map:
                    feed_map[u_id] = {"items": [], "total_amt": Decimal("0.00")}
                item_str = f"{fr['feed_type']} ({float(fr['qty']):g})" if fr.get("feed_type") else f"{float(fr['qty']):g}"
                feed_map[u_id]["items"].append(item_str)
                feed_map[u_id]["total_amt"] += Decimal(str(fr["amt"] or "0.00"))

            cur.execute("""
                SELECT user_id, COALESCE(SUM(amount), 0) AS total_adv
                FROM advances WHERE author_id = %s AND date BETWEEN %s AND %s
                GROUP BY user_id
            """, (author_id, from_date, to_date))
            adv_map = {str(r["user_id"]): Decimal(str(r["total_adv"] or "0.00")) for r in cur.fetchall()}

            cur.execute("""
                SELECT user_id, COALESCE(SUM(amount), 0) AS total_pay
                FROM payouts WHERE author_id = %s AND date BETWEEN %s AND %s
                GROUP BY user_id
            """, (author_id, from_date, to_date))
            pay_map = {str(r["user_id"]): Decimal(str(r["total_pay"] or "0.00")) for r in cur.fetchall()}

            cur.execute("""
                SELECT user_id, COALESCE(SUM(total_amount), 0) AS total_leg
                FROM milk_records WHERE author_id = %s AND payment_status = 'Paid'
                  AND ((payment_date IS NOT NULL AND DATE(payment_date) BETWEEN %s AND %s) OR (payment_date IS NULL AND date BETWEEN %s AND %s))
                GROUP BY user_id
            """, (author_id, from_date, to_date, from_date, to_date))
            leg_map = {str(r["user_id"]): Decimal(str(r["total_leg"] or "0.00")) for r in cur.fetchall()}

            for mu in mem_users:
                u_id = str(mu["user_id"])
                m_rec = milk_map.get(u_id, {})
                t_litres = Decimal(str(m_rec.get("total_litres") or "0.00"))
                t_milk = Decimal(str(m_rec.get("total_milk") or "0.00"))

                f_info = feed_map.get(u_id, {"items": [], "total_amt": Decimal("0.00")})
                f_desc = ", ".join(f_info["items"]) if f_info["items"] else "-"
                f_amt = f_info["total_amt"]

                a_amt = adv_map.get(u_id, Decimal("0.00"))
                p_amt = pay_map.get(u_id, Decimal("0.00")) + leg_map.get(u_id, Decimal("0.00"))
                adv_and_pay = a_amt + p_amt

                net_tot = t_milk - f_amt - adv_and_pay

                unpaid_count = int(m_rec.get("unpaid_count") or 0)
                tot_count = int(m_rec.get("total_count") or 0)
                paid_milk = Decimal(str(m_rec.get("paid_milk") or "0.00"))

                if tot_count > 0:
                    is_settled = (unpaid_count == 0) or (p_amt >= t_milk and net_tot <= 0)
                else:
                    is_settled = (net_tot <= 0)
                
                pay_status = "SETTLED" if is_settled else "NOT_SETTLED"

                overall_members.append({
                    "id": u_id,
                    "user_id": u_id,
                    "name": mu.get("user_name") or "--",
                    "user_name": mu.get("user_name") or "--",
                    "phone": mu.get("phone") or "-",
                    "bank_name": mu.get("bank_name") or "-",
                    "bank_account_no": mu.get("bank_account_no") or "-",
                    "ifsc_code": mu.get("ifsc_code") or "-",
                    "total_litres": float(round(t_litres, 2)),
                    "total_milk_amount": float(round(t_milk, 2)),
                    "feed_details": f_desc,
                    "feed_deduction": float(round(f_amt, 2)),
                    "advances_and_payouts": float(round(adv_and_pay, 2)),
                    "advances_amount": float(round(a_amt, 2)),
                    "payouts_amount": float(round(p_amt, 2)),
                    "total_amount": float(round(net_tot, 2)),
                    "net_amount": float(round(net_tot, 2)),
                    "is_settled": bool(is_settled),
                    "payment_status": pay_status,
                    "paid_milk": float(round(paid_milk, 2)),
                    "unpaid_count": unpaid_count,
                    "total_count": tot_count
                })

            # Rollup totals for overall view
            member_total_litres = sum(Decimal(str(m["total_litres"])) for m in overall_members)
            milk_total = sum(Decimal(str(m["total_milk_amount"])) for m in overall_members)
            feed_total = sum(Decimal(str(m["feed_deduction"])) for m in overall_members)
            final_amount = milk_total - feed_total
            advance_total = sum(Decimal(str(m["advances_amount"])) for m in overall_members)
            payout_total = sum(Decimal(str(m["payouts_amount"])) for m in overall_members)
            closing_balance = sum(Decimal(str(m["net_amount"])) for m in overall_members)
            cash_to_hand_over = closing_balance
            is_single_settled = False
            single_pay_status = "OVERALL"
        else:
            # Single member settlement calculation
            cur.execute("""
                SELECT COUNT(*) AS total_count,
                       COUNT(CASE WHEN payment_status != 'Paid' THEN 1 END) AS unpaid_count,
                       COALESCE(SUM(total_amount), 0) AS total_milk
                FROM milk_records
                WHERE author_id = %s AND user_id = %s AND date BETWEEN %s AND %s
            """, (author_id, user_id, from_date, to_date))
            s_chk = cur.fetchone() or {}
            s_tot = int(s_chk.get("total_count") or 0)
            s_unpaid = int(s_chk.get("unpaid_count") or 0)
            if s_tot > 0:
                is_single_settled = (s_unpaid == 0) or (payout_total >= milk_total and closing_balance <= 0)
            else:
                is_single_settled = (closing_balance <= 0)
            single_pay_status = "SETTLED" if is_single_settled else "NOT_SETTLED"

        return jsonify(
            success=True,
            from_date=from_date,
            to_date=to_date,
            total_litres=float(round(member_total_litres, 2)),
            opening_balance=float(round(opening_balance, 2)),
            closing_balance=float(round(closing_balance, 2)),
            total_credit=float(round(total_credits, 2)),
            total_debit=float(round(total_debits, 2)),
            milk_total=float(round(milk_total, 2)),
            feed_total=float(round(feed_total, 2)),
            final_amount=float(round(final_amount, 2)),
            advance_total=float(round(advance_total, 2)),
            payout_total=float(round(payout_total, 2)),
            cash_to_hand_over=float(round(cash_to_hand_over, 2)),
            member_details=member_details,
            bank_details=bank_details,
            last_received_payment=last_received_payment,
            payment_schedule=payment_schedule,
            rows=ledger_rows,
            overall_members=overall_members,
            is_settled=bool(is_single_settled if user_id != "OVERALL" else False),
            payment_status=single_pay_status if user_id != "OVERALL" else "OVERALL"
        )
    finally:
        cur.close()
        con.close()


@app.route("/api/admin/members_payment_details", methods=["GET"])
@role_required("admin")
def api_admin_members_payment_details():
    aid, err = get_admin_tenant_id(request.args.get("author_id"))
    if err:
        return err
    author_id = aid

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        # Check feed_details author_id column
        cur.execute("""
            SELECT COUNT(*) AS cnt FROM information_schema.columns
            WHERE table_schema = DATABASE() AND table_name = 'feed_details' AND column_name = 'author_id'
        """)
        has_feed_aid = int((cur.fetchone() or {}).get("cnt") or 0) > 0

        # Fetch all registered members under this author
        cur.execute("""
            SELECT user_id, user_name, phone, bank_account_no, ifsc_code, bank_name
            FROM users
            WHERE author_id = %s
            ORDER BY user_id ASC
        """, (author_id,))
        users = cur.fetchall()

        members_list = []
        for u in users:
            uid = u["user_id"]

            # 1. Total milk earnings & pending amount
            cur.execute("""
                SELECT 
                    COALESCE(SUM(total_amount), 0) AS total_milk,
                    COALESCE(SUM(CASE WHEN payment_status != 'Paid' THEN total_amount ELSE 0 END), 0) AS pending_payout,
                    COALESCE(SUM(CASE WHEN payment_status = 'Paid' THEN total_amount ELSE 0 END), 0) AS settled_payout
                FROM milk_records
                WHERE author_id = %s AND user_id = %s
            """, (author_id, uid))
            milk_res = cur.fetchone() or {}
            total_milk = Decimal(str(milk_res.get("total_milk") or "0.00"))
            pending_payout = Decimal(str(milk_res.get("pending_payout") or "0.00"))
            settled_payout = Decimal(str(milk_res.get("settled_payout") or "0.00"))

            cur.execute("""
                SELECT COALESCE(SUM(amount), 0) AS total_payouts
                FROM payouts
                WHERE author_id = %s AND user_id = %s
            """, (author_id, uid))
            dedicated_payouts = Decimal(str((cur.fetchone() or {}).get("total_payouts") or "0.00"))
            settled_payout += dedicated_payouts

            # 2. Total feed deductions
            if has_feed_aid:
                cur.execute("""
                    SELECT COALESCE(SUM(amount), 0) AS total_feed
                    FROM feed_details
                    WHERE author_id = %s AND user_id = %s
                """, (author_id, uid))
            else:
                cur.execute("""
                    SELECT COALESCE(SUM(f.amount), 0) AS total_feed
                    FROM feed_details f
                    JOIN users u2 ON f.user_id = u2.user_id
                    WHERE u2.author_id = %s AND u2.user_id = %s
                """, (author_id, uid))
            feed_res = cur.fetchone() or {}
            total_feed = Decimal(str(feed_res.get("total_feed") or "0.00"))

            # 3. Open cash advances
            cur.execute("""
                SELECT COALESCE(SUM(amount), 0) AS open_advance
                FROM advances
                WHERE author_id = %s AND user_id = %s AND status = 'OPEN'
            """, (author_id, uid))
            adv_res = cur.fetchone() or {}
            open_advance = Decimal(str(adv_res.get("open_advance") or "0.00"))

            # Net balance
            net_balance = total_milk - (settled_payout + total_feed + open_advance)

            # 4. Last settled payment
            cur.execute("""
                SELECT date, payment_date, total_amount, payment_utr
                FROM milk_records
                WHERE author_id = %s AND user_id = %s AND payment_status = 'Paid'
                ORDER BY COALESCE(payment_date, date) DESC, id DESC
                LIMIT 1
            """, (author_id, uid))
            last_pay = cur.fetchone()

            cur.execute("""
                SELECT date, amount AS total_amount, reference_no AS payment_utr, payment_mode
                FROM payouts
                WHERE author_id = %s AND user_id = %s
                ORDER BY date DESC, id DESC
                LIMIT 1
            """, (author_id, uid))
            last_payout = cur.fetchone()

            if last_payout and (not last_pay or str(last_payout.get("date") or "") >= str(last_pay.get("payment_date") or last_pay.get("date") or "")):
                last_pay = last_payout

            members_list.append({
                "user_id": uid,
                "user_name": u.get("user_name") or "--",
                "phone": u.get("phone") or "Not Provided",
                "bank_name": u.get("bank_name") or "Not Configured",
                "bank_account_no": mask(u.get("bank_account_no"), keep=4) or "--",
                "ifsc_code": u.get("ifsc_code") or "--",
                "total_milk": float(total_milk),
                "total_feed": float(total_feed),
                "open_advance": float(open_advance),
                "pending_payout": float(pending_payout),
                "settled_payout": float(settled_payout),
                "net_balance": float(round(net_balance, 2)),
                "last_payment_amt": float(last_pay["total_amount"]) if last_pay else 0.0,
                "last_payment_date": str(last_pay["payment_date"] or last_pay["date"])[:10] if last_pay else "--",
                "last_payment_utr": last_pay["payment_utr"] if last_pay and last_pay.get("payment_utr") else "-"
            })

        return jsonify(success=True, members=members_list)
    except Exception as e:
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, error="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


@app.route("/api/farmer/passbook/pdf", methods=["GET"])
@role_required("farmer")
def api_farmer_passbook_pdf():
    uid, aid, err = get_tenant_and_farmer(request.args.get("user_id"), request.args.get("author_id"))
    if err:
        return err
    user_id = uid
    author_id = aid

    from_date = request.args.get("from", "").strip()
    to_date = request.args.get("to", "").strip()

    from datetime import date as dt_date, timedelta
    today = dt_date.today()
    if not from_date:
        from_date = str(dt_date(today.year, today.month, 1))
    if not to_date:
        if today.month == 12:
            next_month = dt_date(today.year + 1, 1, 1)
        else:
            next_month = dt_date(today.year, today.month + 1, 1)
        to_date = str(next_month - timedelta(days=1))

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        # Check if requesting Overall Center Report PDF
        if user_id == "OVERALL":
            cur.execute("""
                SELECT author_name, milk_center_name, phone AS center_phone, address AS center_address
                FROM authors WHERE author_id = %s
            """, (author_id,))
            author_meta = cur.fetchone() or {}
            center_name = author_meta.get("milk_center_name") or "Milk Collection Center"

            cur.execute("""
                SELECT COUNT(*) AS cnt FROM information_schema.columns
                WHERE table_schema = DATABASE() AND table_name = 'feed_details' AND column_name = 'author_id'
            """)
            has_author_feed = int((cur.fetchone() or {}).get("cnt") or 0) > 0

            cur.execute("""
                SELECT user_id, user_name, phone, bank_name, bank_account_no
                FROM users WHERE author_id = %s
                ORDER BY CAST(user_id AS UNSIGNED) ASC, user_id ASC
            """, (author_id,))
            mem_users = cur.fetchall()

            cur.execute("""
                SELECT user_id, 
                       COALESCE(SUM(quantity), 0) AS total_litres, 
                       COALESCE(SUM(total_amount), 0) AS total_milk,
                       COALESCE(SUM(CASE WHEN payment_status = 'Paid' THEN total_amount ELSE 0 END), 0) AS paid_milk,
                       COUNT(CASE WHEN payment_status != 'Paid' THEN 1 END) AS unpaid_count,
                       COUNT(*) AS total_count
                FROM milk_records WHERE author_id = %s AND date BETWEEN %s AND %s
                GROUP BY user_id
            """, (author_id, from_date, to_date))
            milk_map = {str(r["user_id"]): r for r in cur.fetchall()}

            if has_author_feed:
                cur.execute("""
                    SELECT user_id, COALESCE(SUM(amount), 0) AS amt
                    FROM feed_details WHERE author_id = %s AND date BETWEEN %s AND %s
                    GROUP BY user_id
                """, (author_id, from_date, to_date))
            else:
                cur.execute("""
                    SELECT f.user_id, COALESCE(SUM(f.amount), 0) AS amt
                    FROM feed_details f
                    JOIN users u ON f.user_id = u.user_id
                    WHERE u.author_id = %s AND f.date BETWEEN %s AND %s
                    GROUP BY f.user_id
                """, (author_id, from_date, to_date))
            feed_map = {str(r["user_id"]): Decimal(str(r["amt"] or "0.00")) for r in cur.fetchall()}

            cur.execute("""
                SELECT user_id, COALESCE(SUM(amount), 0) AS total_adv
                FROM advances WHERE author_id = %s AND date BETWEEN %s AND %s
                GROUP BY user_id
            """, (author_id, from_date, to_date))
            adv_map = {str(r["user_id"]): Decimal(str(r["total_adv"] or "0.00")) for r in cur.fetchall()}

            cur.execute("""
                SELECT user_id, COALESCE(SUM(amount), 0) AS total_pay
                FROM payouts WHERE author_id = %s AND date BETWEEN %s AND %s
                GROUP BY user_id
            """, (author_id, from_date, to_date))
            pay_map = {str(r["user_id"]): Decimal(str(r["total_pay"] or "0.00")) for r in cur.fetchall()}

            cur.execute("""
                SELECT user_id, COALESCE(SUM(total_amount), 0) AS total_leg
                FROM milk_records WHERE author_id = %s AND payment_status = 'Paid'
                  AND ((payment_date IS NOT NULL AND DATE(payment_date) BETWEEN %s AND %s) OR (payment_date IS NULL AND date BETWEEN %s AND %s))
                GROUP BY user_id
            """, (author_id, from_date, to_date, from_date, to_date))
            leg_map = {str(r["user_id"]): Decimal(str(r["total_leg"] or "0.00")) for r in cur.fetchall()}

            import io
            from reportlab.lib.pagesizes import A4, landscape
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib import colors

            buffer = io.BytesIO()
            doc = SimpleDocTemplate(
                buffer,
                pagesize=landscape(A4),
                leftMargin=24, rightMargin=24, topMargin=24, bottomMargin=24
            )
            story = []
            styles = getSampleStyleSheet()

            title_style = ParagraphStyle('CTitle', parent=styles['Heading1'], fontSize=15, leading=19, textColor=colors.HexColor('#1e3a8a'), alignment=1)
            sub_style = ParagraphStyle('CSub', parent=styles['Normal'], fontSize=9, leading=12, textColor=colors.HexColor('#4b5563'), alignment=1)

            story.append(Paragraph(f"<b>{center_name}</b>", title_style))
            story.append(Paragraph(f"CENTER-WIDE OVERALL PAYOUT &amp; SETTLEMENT REPORT (Period: {from_date} to {to_date})", sub_style))
            story.append(Spacer(1, 10))

            ov_table_data = [
                ["ID", "Farmer Name", "Bank", "Delivered (L)", "Milk Val (₹)", "Feed (₹)", "Adv/Loan (₹)", "Net Payable (₹)", "Status"]
            ]

            tot_l = Decimal("0.00")
            tot_m = Decimal("0.00")
            tot_f = Decimal("0.00")
            tot_a = Decimal("0.00")
            tot_net = Decimal("0.00")
            settled_cnt = 0

            for mu in mem_users:
                u_id = str(mu["user_id"])
                m_rec = milk_map.get(u_id, {})
                t_litres = Decimal(str(m_rec.get("total_litres") or "0.00"))
                t_milk = Decimal(str(m_rec.get("total_milk") or "0.00"))
                f_amt = feed_map.get(u_id, Decimal("0.00"))
                a_amt = adv_map.get(u_id, Decimal("0.00"))
                p_amt = pay_map.get(u_id, Decimal("0.00")) + leg_map.get(u_id, Decimal("0.00"))
                net_amt = t_milk - f_amt - a_amt - p_amt

                tot_count = int(m_rec.get("total_count") or 0)
                unpaid_count = int(m_rec.get("unpaid_count") or 0)
                is_settled = (unpaid_count == 0) if tot_count > 0 else (net_amt <= 0)
                if is_settled:
                    settled_cnt += 1

                tot_l += t_litres
                tot_m += t_milk
                tot_f += f_amt
                tot_a += a_amt
                tot_net += net_amt

                ov_table_data.append([
                    u_id,
                    mu.get("user_name") or "--",
                    mu.get("bank_name") or "Direct Cash",
                    f"{t_litres:.2f}",
                    f"{t_milk:.2f}",
                    f"{f_amt:.2f}",
                    f"{a_amt:.2f}",
                    f"{net_amt:.2f}",
                    "Settled" if is_settled else "Pending"
                ])

            ov_table_data.append([
                "TOTAL", f"{len(mem_users)} Farmers", "-", f"{tot_l:.2f} L",
                f"{tot_m:.2f}", f"{tot_f:.2f}", f"{tot_a:.2f}", f"{tot_net:.2f}",
                f"{settled_cnt} Settled"
            ])

            t = Table(ov_table_data, colWidths=[65, 140, 110, 80, 85, 80, 80, 95, 60])
            t.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1e40af')),
                ('TEXTCOLOR', (0,0), (-1,0), colors.white),
                ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
                ('FONTSIZE', (0,0), (-1,0), 8),
                ('ALIGN', (0,0), (2,-1), 'LEFT'),
                ('ALIGN', (3,0), (-2,-1), 'RIGHT'),
                ('ALIGN', (-1,0), (-1,-1), 'CENTER'),
                ('BACKGROUND', (0,-1), (-1,-1), colors.HexColor('#e2e8f0')),
                ('FONTNAME', (0,-1), (-1,-1), 'Helvetica-Bold'),
                ('FONTSIZE', (0,1), (-1,-1), 8),
                ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
                ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#94a3b8')),
                ('ROWBACKGROUNDS', (0,1), (-1,-2), [colors.white, colors.HexColor('#f8fafc')])
            ]))
            story.append(t)
            doc.build(story)
            buffer.seek(0)
            return send_file(
                buffer,
                mimetype="application/pdf",
                as_attachment=True,
                download_name=f"Center_Overall_Payout_Report_{from_date}_{to_date}.pdf"
            )

        # Fetch Farmer & Milk Centre metadata
        cur.execute("""
            SELECT u.user_id, u.user_name, u.phone, u.bank_account_no, u.ifsc_code, u.bank_name,
                   a.author_name, a.milk_center_name, a.phone AS center_phone, a.address AS center_address
            FROM users u
            LEFT JOIN authors a ON u.author_id = a.author_id
            WHERE u.user_id = %s AND u.author_id = %s
        """, (user_id, author_id))
        farmer_meta = cur.fetchone() or {}

        # Re-use passbook calculations
        # Check feed_details column
        cur.execute("""
            SELECT COUNT(*) AS cnt FROM information_schema.columns
            WHERE table_schema = DATABASE() AND table_name = 'feed_details' AND column_name = 'author_id'
        """)
        has_author_feed = int((cur.fetchone() or {}).get("cnt") or 0) > 0

        # Opening balance
        cur.execute("""
            SELECT COALESCE(SUM(total_amount), 0) AS opening_credits
            FROM milk_records
            WHERE author_id = %s AND user_id = %s AND date < %s
        """, (author_id, user_id, from_date))
        op_credit_row = cur.fetchone() or {}
        opening_credits = Decimal(str(op_credit_row.get("opening_credits") or "0.00"))

        if has_author_feed:
            cur.execute("""
                SELECT COALESCE(SUM(amount), 0) AS opening_feed_debits
                FROM feed_details
                WHERE author_id = %s AND user_id = %s AND date < %s
            """, (author_id, user_id, from_date))
        else:
            cur.execute("""
                SELECT COALESCE(SUM(f.amount), 0) AS opening_feed_debits
                FROM feed_details f
                JOIN users u ON f.user_id = u.user_id
                WHERE u.author_id = %s AND u.user_id = %s AND f.date < %s
            """, (author_id, user_id, from_date))
        op_feed_row = cur.fetchone() or {}
        opening_feed_debits = Decimal(str(op_feed_row.get("opening_feed_debits") or "0.00"))

        # Cash advances disbursed before from_date
        cur.execute("""
            SELECT COALESCE(SUM(amount), 0) AS opening_advance_debits
            FROM advances
            WHERE author_id = %s AND user_id = %s AND date < %s
        """, (author_id, user_id, from_date))
        op_adv_row = cur.fetchone() or {}
        opening_advance_debits = Decimal(str(op_adv_row.get("opening_advance_debits") or "0.00"))

        # Payout debits before from_date
        cur.execute("""
            SELECT COALESCE(SUM(amount), 0) AS opening_payouts
            FROM payouts
            WHERE author_id = %s AND user_id = %s AND date < %s
        """, (author_id, user_id, from_date))
        op_dedicated_payouts = Decimal(str((cur.fetchone() or {}).get("opening_payouts") or "0.00"))

        cur.execute("""
            SELECT COALESCE(SUM(total_amount), 0) AS opening_payout_debits
            FROM milk_records
            WHERE author_id = %s AND user_id = %s 
              AND payment_status = 'Paid'
              AND (
                (payment_date IS NOT NULL AND DATE(payment_date) < %s)
                OR (payment_date IS NULL AND date < %s)
              )
        """, (author_id, user_id, from_date, from_date))
        op_payout_row = cur.fetchone() or {}
        opening_payout_debits = op_dedicated_payouts + Decimal(str(op_payout_row.get("opening_payout_debits") or "0.00"))

        opening_balance = opening_credits - opening_feed_debits - opening_advance_debits - opening_payout_debits

        # Transactions
        cur.execute("""
            SELECT id, date, 'MILK' AS type, CONCAT(shift, ' · ', quantity, ' L') AS description,
                   total_amount AS credit, 0.00 AS debit
            FROM milk_records
            WHERE author_id = %s AND user_id = %s AND date BETWEEN %s AND %s
            ORDER BY date ASC, id ASC
        """, (author_id, user_id, from_date, to_date))
        period_milk = cur.fetchall()

        if has_author_feed:
            cur.execute("""
                SELECT id, date, 'FEED' AS type, CONCAT(feed_type, ' × ', quantity) AS description,
                       0.00 AS credit, amount AS debit
                FROM feed_details
                WHERE author_id = %s AND user_id = %s AND date BETWEEN %s AND %s
                ORDER BY date ASC, id ASC
            """, (author_id, user_id, from_date, to_date))
        else:
            cur.execute("""
                SELECT f.id, f.date, 'FEED' AS type, CONCAT(f.feed_type, ' × ', f.quantity) AS description,
                       0.00 AS credit, f.amount AS debit
                FROM feed_details f
                JOIN users u ON f.user_id = u.user_id
                WHERE u.author_id = %s AND u.user_id = %s AND f.date BETWEEN %s AND %s
                ORDER BY f.date ASC, f.id ASC
            """, (author_id, user_id, from_date, to_date))
        period_feed = cur.fetchall()

        # Cash Advance debits
        cur.execute("""
            SELECT id, date, 'ADVANCE' AS type,
                   CONCAT('Cash Advance Disbursed', IF(status = 'CLEARED', ' (Recovered)', ' (Open)')) AS description,
                   0.00 AS credit, amount AS debit
            FROM advances
            WHERE author_id = %s AND user_id = %s AND date BETWEEN %s AND %s
            ORDER BY date ASC, id ASC
        """, (author_id, user_id, from_date, to_date))
        period_advances = cur.fetchall()

        # Dedicated Payouts
        cur.execute("""
            SELECT id, date, 'PAYOUT' AS type,
                   CONCAT('Payout Settled (', payment_mode, IF(reference_no IS NOT NULL AND reference_no != '', CONCAT(' • Ref: ', reference_no), ''), ')') AS description,
                   0.00 AS credit, amount AS debit
            FROM payouts
            WHERE author_id = %s AND user_id = %s AND date BETWEEN %s AND %s
            ORDER BY date ASC, id ASC
        """, (author_id, user_id, from_date, to_date))
        period_dedicated_payouts = cur.fetchall()

        cur.execute("""
            SELECT id, 
                   COALESCE(DATE(payment_date), date) AS date,
                   'PAYOUT' AS type,
                   CONCAT('Bank Payout Settled', IF(payment_utr IS NOT NULL AND payment_utr != '', CONCAT(' (UTR: ', payment_utr, ')'), '')) AS description,
                   0.00 AS credit,
                   total_amount AS debit
            FROM milk_records
            WHERE author_id = %s AND user_id = %s
              AND payment_status = 'Paid'
              AND (
                (payment_date IS NOT NULL AND DATE(payment_date) BETWEEN %s AND %s)
                OR (payment_date IS NULL AND date BETWEEN %s AND %s)
              )
            ORDER BY date ASC, id ASC
        """, (author_id, user_id, from_date, to_date, from_date, to_date))
        period_payouts = cur.fetchall()

        raw_events = []
        for m in period_milk:
            raw_events.append({
                "date": str(m["date"]),
                "type": m["type"],
                "description": m["description"],
                "credit": Decimal(str(m["credit"] or "0.00")),
                "debit": Decimal("0.00"),
                "order_weight": 1
            })
        for f in period_feed:
            raw_events.append({
                "date": str(f["date"]),
                "type": f["type"],
                "description": f["description"],
                "credit": Decimal("0.00"),
                "debit": Decimal(str(f["debit"] or "0.00")),
                "order_weight": 2
            })
        for a in period_advances:
            raw_events.append({
                "date": str(a["date"]),
                "type": a["type"],
                "description": a["description"],
                "credit": Decimal("0.00"),
                "debit": Decimal(str(a["debit"] or "0.00")),
                "order_weight": 3
            })
        for p in period_dedicated_payouts:
            raw_events.append({
                "date": str(p["date"]),
                "type": p["type"],
                "description": p["description"],
                "credit": Decimal("0.00"),
                "debit": Decimal(str(p["debit"] or "0.00")),
                "order_weight": 4
            })
        for p in period_payouts:
            raw_events.append({
                "date": str(p["date"]),
                "type": p["type"],
                "description": p["description"],
                "credit": Decimal("0.00"),
                "debit": Decimal(str(p["debit"] or "0.00")),
                "order_weight": 4
            })

        raw_events.sort(key=lambda x: (x["date"], x["order_weight"]))

        running_balance = opening_balance
        table_data = [
            ["Date", "Description", "Credit (₹)", "Debit (₹)", "Balance (₹)"]
        ]
        table_data.append([
            from_date,
            "Opening Balance (Carried Forward)",
            f"{opening_balance:.2f}" if opening_balance > 0 else "-",
            f"{abs(opening_balance):.2f}" if opening_balance < 0 else "-",
            f"{running_balance:.2f}"
        ])

        total_credits = Decimal("0.00")
        total_debits = Decimal("0.00")

        for ev in raw_events:
            c = ev["credit"]
            d = ev["debit"]
            running_balance += (c - d)
            total_credits += c
            total_debits += d
            table_data.append([
                ev["date"],
                ev["description"],
                f"{c:.2f}" if c > 0 else "-",
                f"{d:.2f}" if d > 0 else "-",
                f"{running_balance:.2f}"
            ])

        # Generate PDF with reportlab
        import io
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=36,
            rightMargin=36,
            topMargin=36,
            bottomMargin=36
        )
        story = []
        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            'TitleStyle',
            parent=styles['Heading1'],
            fontSize=18,
            leading=22,
            textColor=colors.HexColor('#1e3a8a'),
            alignment=1
        )
        subtitle_style = ParagraphStyle(
            'SubtitleStyle',
            parent=styles['Normal'],
            fontSize=11,
            leading=14,
            textColor=colors.HexColor('#4b5563'),
            alignment=1
        )
        meta_style = ParagraphStyle(
            'MetaStyle',
            parent=styles['Normal'],
            fontSize=9,
            leading=13,
            textColor=colors.HexColor('#1f2937')
        )

        center_name = farmer_meta.get("milk_center_name") or "Milk Collection Center"
        farmer_name = farmer_meta.get("user_name") or "Farmer"
        farmer_phone = farmer_meta.get("phone") or "-"

        story.append(Paragraph(f"<b>{center_name}</b>", title_style))
        story.append(Paragraph("DIGITAL PASSBOOK & SETTLEMENT STATEMENT", subtitle_style))
        story.append(Spacer(1, 14))

        meta_table_data = [
            [
                Paragraph(f"<b>Farmer Name:</b> {farmer_name}<br/><b>Farmer ID:</b> {user_id}<br/><b>Contact:</b> {farmer_phone}", meta_style),
                Paragraph(f"<b>Statement Period:</b> {from_date} to {to_date}<br/><b>Bank Account:</b> {farmer_meta.get('bank_account_no') or 'N/A'}<br/><b>IFSC:</b> {farmer_meta.get('ifsc_code') or 'N/A'}", meta_style)
            ]
        ]
        meta_table = Table(meta_table_data, colWidths=[260, 260])
        meta_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f8fafc')),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#cbd5e1')),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
            ('TOPPADDING', (0,0), (-1,-1), 8),
            ('BOTTOMPADDING', (0,0), (-1,-1), 8),
            ('LEFTPADDING', (0,0), (-1,-1), 10),
            ('RIGHTPADDING', (0,0), (-1,-1), 10),
        ]))
        story.append(meta_table)
        story.append(Spacer(1, 14))

        # Ledger Table
        t = Table(table_data, colWidths=[75, 205, 80, 80, 80])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1e40af')),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,0), 9),
            ('BOTTOMPADDING', (0,0), (-1,0), 6),
            ('TOPPADDING', (0,0), (-1,0), 6),
            ('ALIGN', (0,0), (1,-1), 'LEFT'),
            ('ALIGN', (2,0), (-1,-1), 'RIGHT'),
            ('FONTSIZE', (0,1), (-1,-1), 8),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e5e7eb')),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#9ca3af')),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f9fafb')])
        ]))
        story.append(t)
        story.append(Spacer(1, 14))

        summary_table_data = [
            ["Opening Balance", f"₹ {opening_balance:.2f}"],
            ["Total Milk Credits (Earned)", f"₹ {total_credits:.2f}"],
            ["Total Debits (Feed & Payouts)", f"₹ {total_debits:.2f}"],
            ["Closing Balance (Payable)", f"₹ {running_balance:.2f}"]
        ]
        sum_t = Table(summary_table_data, colWidths=[360, 160])
        sum_t.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f0fdf4')),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#86efac')),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#bbf7d0')),
            ('ALIGN', (1,0), (1,-1), 'RIGHT'),
            ('FONTNAME', (0,-1), (-1,-1), 'Helvetica-Bold'),
            ('TOPPADDING', (0,0), (-1,-1), 6),
            ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ]))
        story.append(sum_t)

        doc.build(story)
        buffer.seek(0)

        filename = f"Passbook_{user_id}_{from_date}_to_{to_date}.pdf"
        return send_file(
            buffer,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=filename
        )
    finally:
        cur.close()
        con.close()


# Backward compatible route for legacy client
@app.route("/farmer/insights", methods=["GET"])
@role_required("admin")
def farmer_insights_legacy():
    return api_farmer_insights()


# ============================================================
# MONTHLY STATEMENT PDF (ReportLab in-memory)
# ============================================================
@app.route("/api/farmer/statement", methods=["GET"])
@role_required("farmer")
def api_farmer_statement():
    """
    GET /api/farmer/statement?month=2026-09
    Builds the monthly milk statement in memory using ReportLab.
    Returns summary (litres, average fat/SNF, gross, feed deductions, net),
    daily table of milk collections, and settled payouts with UTR numbers.
    """
    uid, aid, err = get_tenant_and_farmer(request.args.get("user_id"), request.args.get("author_id"))
    if err:
        return err
    user_id = uid
    author_id = aid

    req_from = clean_str(request.args.get("from") or "")
    req_to = clean_str(request.args.get("to") or "")
    month_str = clean_str(request.args.get("month") or "")
    from datetime import date as dt_date, timedelta
    today = dt_date.today()

    if req_from and req_to:
        from_date = req_from
        to_date = req_to
    else:
        if not month_str or "-" not in month_str:
            month_str = today.strftime("%Y-%m")

        try:
            parts = month_str.split("-")
            yyyy = int(parts[0])
            mm = int(parts[1])
            from_date = str(dt_date(yyyy, mm, 1))
            if mm == 12:
                next_m = dt_date(yyyy + 1, 1, 1)
            else:
                next_m = dt_date(yyyy, mm + 1, 1)
            to_date = str(next_m - timedelta(days=1))
        except Exception:
            from_date = str(dt_date(today.year, today.month, 1))
            to_date = str(today)

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        # Farmer and Center info
        cur.execute("""
            SELECT u.user_id, u.user_name, u.phone, u.bank_account_no, u.ifsc_code, u.bank_name,
                   a.author_name, a.milk_center_name, a.phone AS center_phone, a.address AS center_address
            FROM users u
            LEFT JOIN authors a ON u.author_id = a.author_id
            WHERE u.user_id = %s AND u.author_id = %s
        """, (user_id, author_id))
        meta = cur.fetchone() or {}

        # Daily milk collections
        cur.execute("""
            SELECT date, shift, milk_type, quantity, fat, snf, clr, per_litre, total_amount, payment_status, payment_utr
            FROM milk_records
            WHERE author_id = %s AND user_id = %s AND date BETWEEN %s AND %s
            ORDER BY date ASC, shift DESC
        """, (author_id, user_id, from_date, to_date))
        milk_rows = cur.fetchall()

        # Feed details
        cur.execute("""
            SELECT COUNT(*) AS cnt FROM information_schema.columns
            WHERE table_schema = DATABASE() AND table_name = 'feed_details' AND column_name = 'author_id'
        """)
        has_feed_aid = int((cur.fetchone() or {}).get("cnt") or 0) > 0

        if has_feed_aid:
            cur.execute("""
                SELECT date, feed_type, quantity, amount
                FROM feed_details
                WHERE author_id = %s AND user_id = %s AND date BETWEEN %s AND %s
                ORDER BY date ASC
            """, (author_id, user_id, from_date, to_date))
        else:
            cur.execute("""
                SELECT f.date, f.feed_type, f.quantity, f.amount
                FROM feed_details f
                JOIN users u ON f.user_id = u.user_id
                WHERE u.author_id = %s AND u.user_id = %s AND f.date BETWEEN %s AND %s
                ORDER BY f.date ASC
            """, (author_id, user_id, from_date, to_date))
        feed_rows = cur.fetchall()

        # Settled Payouts
        cur.execute("""
            SELECT date, payment_date, total_amount, payment_utr
            FROM milk_records
            WHERE author_id = %s AND user_id = %s AND payment_status = 'Paid'
              AND (
                (payment_date IS NOT NULL AND DATE(payment_date) BETWEEN %s AND %s)
                OR (payment_date IS NULL AND date BETWEEN %s AND %s)
              )
            ORDER BY COALESCE(payment_date, date) ASC
        """, (author_id, user_id, from_date, to_date, from_date, to_date))
        payout_rows = cur.fetchall()

        # Computations
        tot_litres = sum(float(r["quantity"] or 0) for r in milk_rows)
        avg_fat = sum(float(r["fat"] or 0) for r in milk_rows) / len(milk_rows) if milk_rows else 0.0
        avg_snf = sum(float(r["snf"] or 0) for r in milk_rows) / len(milk_rows) if milk_rows else 0.0
        gross_earnings = sum(float(r["total_amount"] or 0) for r in milk_rows)
        feed_deductions = sum(float(r["amount"] or 0) for r in feed_rows)
        total_payouts = sum(float(r["total_amount"] or 0) for r in payout_rows)
        net_payable = gross_earnings - feed_deductions

        # Generate PDF with ReportLab
        import io
        from reportlab.lib.pagesizes import letter
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors

        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
        styles = getSampleStyleSheet()

        title_style = ParagraphStyle('TitleStyle', parent=styles['Heading1'], fontSize=16, leading=20, textColor=colors.HexColor('#1e3a8a'))
        sub_style = ParagraphStyle('SubStyle', parent=styles['Normal'], fontSize=9, leading=12, textColor=colors.HexColor('#64748b'))
        h2_style = ParagraphStyle('H2Style', parent=styles['Heading2'], fontSize=11, leading=14, textColor=colors.HexColor('#0f172a'))
        cell_style = ParagraphStyle('CellStyle', parent=styles['Normal'], fontSize=8, leading=10)

        story = []

        # Header Title
        center_title = meta.get("milk_center_name") or "Milk Hub Dairy Centre"
        story.append(Paragraph(f"<b>{center_title}</b>", title_style))
        story.append(Paragraph(f"Monthly Milk Supply & Settlement Statement — Period: {from_date} to {to_date}", sub_style))
        story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#2563eb'), spaceAfter=10, spaceBefore=4))

        # Farmer Details Card
        u_name = meta.get("user_name") or user_id
        acc = meta.get("bank_account_no") or "Not Linked"
        ifsc = meta.get("ifsc_code") or "-"
        bname = meta.get("bank_name") or "-"
        farmer_meta_table = [
            [f"Member ID: {user_id}", f"Member Name: {u_name}", f"Bank: {bname}"],
            [f"Phone: {meta.get('phone') or '-'}", f"Center: {center_title}", f"A/C: {acc} (IFSC: {ifsc})"]
        ]
        fmt = Table(farmer_meta_table, colWidths=[180, 180, 180])
        fmt.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f8fafc')),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#e2e8f0')),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#f1f5f9')),
            ('FONTSIZE', (0,0), (-1,-1), 8),
            ('TOPPADDING', (0,0), (-1,-1), 4),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ]))
        story.append(fmt)
        story.append(Spacer(1, 10))

        # Financial & Performance Summary Strip
        summary_table_data = [
            ["Total Litres Supplied", "Average FAT", "Average SNF", "Gross Earnings", "Feed Deductions", "Net Payable"],
            [f"{tot_litres:.1f} L", f"{avg_fat:.2f}%", f"{avg_snf:.2f}%", f"₹ {gross_earnings:.2f}", f"₹ {feed_deductions:.2f}", f"₹ {net_payable:.2f}"]
        ]
        st = Table(summary_table_data, colWidths=[90, 85, 85, 95, 95, 90])
        st.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1e40af')),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,0), 8),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('BACKGROUND', (0,1), (-1,1), colors.HexColor('#eff6ff')),
            ('FONTNAME', (0,1), (-1,1), 'Helvetica-Bold'),
            ('FONTSIZE', (0,1), (-1,1), 9),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#93c5fd')),
            ('TOPPADDING', (0,0), (-1,-1), 5),
            ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ]))
        story.append(st)
        story.append(Spacer(1, 12))

        # Daily Collection Table
        story.append(Paragraph("<b>Daily Collection Records</b>", h2_style))
        story.append(Spacer(1, 4))
        daily_data = [["Date", "Shift", "Type", "Qty (L)", "FAT %", "SNF %", "Rate (₹/L)", "Amount (₹)"]]
        for r in milk_rows:
            daily_data.append([
                str(r["date"]),
                str(r["shift"]),
                str(r["milk_type"]),
                f"{float(r['quantity']):.1f}",
                f"{float(r['fat']):.2f}",
                f"{float(r['snf']):.2f}",
                f"{float(r['per_litre']):.2f}",
                f"{float(r['total_amount']):.2f}"
            ])
        if len(daily_data) == 1:
            daily_data.append(["No records", "-", "-", "-", "-", "-", "-", "-"])

        dt = Table(daily_data, colWidths=[75, 55, 60, 65, 65, 65, 75, 80])
        dt.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#f1f5f9')),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,-1), 7.5),
            ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
            ('ALIGN', (3,0), (-1,-1), 'RIGHT'),
            ('TOPPADDING', (0,0), (-1,-1), 3),
            ('BOTTOMPADDING', (0,0), (-1,-1), 3),
        ]))
        story.append(dt)
        story.append(Spacer(1, 12))

        # Payouts Table (Bank Settlements)
        story.append(Paragraph("<b>Settled Bank Payouts</b>", h2_style))
        story.append(Spacer(1, 4))
        payout_data = [["Payment Date", "Amount (₹)", "Status", "Bank UTR / Reference"]]
        for p in payout_rows:
            pay_d = str(p.get("payment_date") or p.get("date"))[:10]
            payout_data.append([
                pay_d,
                f"₹ {float(p['total_amount']):.2f}",
                "Paid (Disbursed)",
                str(p.get("payment_utr") or "-")
            ])
        if len(payout_data) == 1:
            payout_data.append(["No settled payouts in this cycle", "-", "-", "-"])

        pt = Table(payout_data, colWidths=[120, 110, 110, 200])
        pt.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#fef3c7')),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,-1), 8),
            ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#fde68a')),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#fef3c7')),
            ('ALIGN', (1,0), (1,-1), 'RIGHT'),
            ('TOPPADDING', (0,0), (-1,-1), 4),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ]))
        story.append(pt)

        doc.build(story)
        buf.seek(0)
        return send_file(buf, mimetype="application/pdf", as_attachment=True, download_name=f"Statement_{user_id}_{month_str}.pdf")
    finally:
        cur.close()
        con.close()


# ============================================================
# VERIFIABLE SUPPLY CERTIFICATES (QR Code + ReportLab)
# ============================================================
@app.route("/api/farmer/certificates", methods=["POST"])
@role_required("farmer")
def api_farmer_create_certificate():
    """
    POST /api/farmer/certificates
    Body: { "period_from": "YYYY-MM-DD", "period_to": "YYYY-MM-DD" }
    Generates a secure 8-character token_urlsafe cert_code, computes
    milk supply totals for that period, and stores the verifiable certificate.
    """
    data = request.get_json(silent=True) or {}
    uid, aid, err = get_tenant_and_farmer(data.get("user_id"), data.get("author_id"))
    if err:
        return err
    user_id = uid
    author_id = aid
    period_from = clean_str(data.get("period_from"))
    period_to = clean_str(data.get("period_to"))

    from datetime import date as dt_date, timedelta
    today = dt_date.today()
    if not period_from:
        period_from = str(today - timedelta(days=90))
    if not period_to:
        period_to = str(today)

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        # Check aggregates
        cur.execute("""
            SELECT 
                COALESCE(SUM(quantity), 0) AS total_litres,
                COALESCE(AVG(fat), 0) AS avg_fat,
                COALESCE(AVG(snf), 0) AS avg_snf,
                COALESCE(SUM(total_amount), 0) AS total_earnings
            FROM milk_records
            WHERE author_id = %s AND user_id = %s AND date BETWEEN %s AND %s
        """, (author_id, user_id, period_from, period_to))
        stats = cur.fetchone() or {}

        total_litres = round(float(stats.get("total_litres") or 0.0), 2)
        avg_fat = round(float(stats.get("avg_fat") or 0.0), 2)
        avg_snf = round(float(stats.get("avg_snf") or 0.0), 2)
        total_earnings = round(float(stats.get("total_earnings") or 0.0), 2)

        import secrets
        cert_code = secrets.token_urlsafe(8)

        cur.execute("""
            INSERT INTO supply_certificates 
            (cert_code, author_id, user_id, period_from, period_to, total_litres, avg_fat, avg_snf, total_earnings)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (cert_code, author_id, user_id, period_from, period_to, total_litres, avg_fat, avg_snf, total_earnings))
        con.commit()

        return jsonify(
            success=True,
            cert_code=cert_code,
            period_from=period_from,
            period_to=period_to,
            total_litres=total_litres,
            avg_fat=avg_fat,
            avg_snf=avg_snf,
            total_earnings=total_earnings,
            pdf_url=f"/api/farmer/certificates/{cert_code}/pdf"
        )
    finally:
        cur.close()
        con.close()


@app.route("/api/farmer/certificates/<cert_code>/pdf", methods=["GET"])
@role_required("farmer")
def api_farmer_certificate_pdf(cert_code):
    """
    Renders the official Supply Certificate PDF with a scannable QR code
    linking to the public verification endpoint.
    """
    uid, aid, err = get_tenant_and_farmer(request.args.get("user_id"), request.args.get("author_id"))
    if err:
        return err
    user_id = uid
    author_id = aid

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        if session.get("role") in ("farmer", "user"):
            cur.execute("""
                SELECT c.*, u.user_name, a.milk_center_name, a.author_name
                FROM supply_certificates c
                LEFT JOIN users u ON c.user_id = u.user_id AND c.author_id = u.author_id
                LEFT JOIN authors a ON c.author_id = a.author_id
                WHERE c.cert_code = %s AND c.author_id = %s AND c.user_id = %s
            """, (cert_code, author_id, user_id))
        else:
            cur.execute("""
                SELECT c.*, u.user_name, a.milk_center_name, a.author_name
                FROM supply_certificates c
                LEFT JOIN users u ON c.user_id = u.user_id AND c.author_id = u.author_id
                LEFT JOIN authors a ON c.author_id = a.author_id
                WHERE c.cert_code = %s AND c.author_id = %s
            """, (cert_code, author_id))
        cert = cur.fetchone()
        if not cert:
            return jsonify(success=False, error="Certificate not found"), 404

        # QR Code Generation (optional fallback if qrcode not installed)
        import io
        from reportlab.lib.pagesizes import letter
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, Image as RLImage
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors

        public_base_url = os.getenv("PUBLIC_BASE_URL", "http://localhost:5000").rstrip("/")
        verify_url = f"{public_base_url}/verify/{cert_code}"

        qr_flowable = None
        try:
            import qrcode
            qr_img = qrcode.make(verify_url)
            qr_buf = io.BytesIO()
            qr_img.save(qr_buf)
            qr_buf.seek(0)
            qr_flowable = RLImage(qr_buf, width=70, height=70)
        except Exception:
            qr_flowable = None

        pdf_buf = io.BytesIO()
        doc = SimpleDocTemplate(pdf_buf, pagesize=letter, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
        styles = getSampleStyleSheet()

        title_style = ParagraphStyle('CertTitle', parent=styles['Heading1'], fontSize=20, leading=24, alignment=1, textColor=colors.HexColor('#1e3a8a'))
        center_style = ParagraphStyle('CenterText', parent=styles['Normal'], fontSize=10, leading=14, alignment=1, textColor=colors.HexColor('#475569'))
        body_style = ParagraphStyle('CertBody', parent=styles['Normal'], fontSize=11, leading=16, alignment=1, textColor=colors.HexColor('#1e293b'))
        code_style = ParagraphStyle('CertCode', parent=styles['Normal'], fontSize=9, leading=12, alignment=1, fontName='Helvetica-Bold', textColor=colors.HexColor('#2563eb'))

        story = []
        center_name = cert.get("milk_center_name") or "Milk Hub Dairy Centre"
        u_name = cert.get("user_name") or f"Farmer #{cert['user_id']}"

        story.append(Paragraph(f"<b>{center_name.upper()}</b>", title_style))
        story.append(Paragraph("OFFICIAL MILK SUPPLY & REVENUE CERTIFICATE", ParagraphStyle('SubHeader', parent=title_style, fontSize=12, leading=16, textColor=colors.HexColor('#059669'))))
        story.append(Spacer(1, 15))
        story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor('#10b981'), spaceAfter=15, spaceBefore=0))

        story.append(Paragraph(
            f"This is to certify that <b>{u_name}</b> (Supplier ID: <b>{cert['user_id']}</b>) has actively supplied milk to "
            f"<b>{center_name}</b> during the audited period from <b>{cert['period_from']}</b> to <b>{cert['period_to']}</b>.",
            body_style
        ))
        story.append(Spacer(1, 20))

        # Verified Metrics Grid
        grid_data = [
            ["Audited Supply Volume", f"{float(cert['total_litres']):,.1f} Litres"],
            ["Average Quality FAT", f"{float(cert['avg_fat']):.2f} %"],
            ["Average Quality SNF", f"{float(cert['avg_snf']):.2f} %"],
            ["Total Gross Payout Value", f"₹ {float(cert['total_earnings']):,.2f}"],
            ["Certificate Status", "VERIFIED & ACTIVE" if cert["revoked"] == 0 else "REVOKED"]
        ]
        t = Table(grid_data, colWidths=[240, 240])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (0,-1), colors.HexColor('#f8fafc')),
            ('BACKGROUND', (1,0), (1,-1), colors.HexColor('#ffffff')),
            ('FONTNAME', (0,0), (0,-1), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,-1), 10),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#cbd5e1')),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
            ('TOPPADDING', (0,0), (-1,-1), 8),
            ('BOTTOMPADDING', (0,0), (-1,-1), 8),
            ('TEXTCOLOR', (1,-1), (1,-1), colors.HexColor('#15803d') if cert["revoked"] == 0 else colors.HexColor('#dc2626')),
        ]))
        story.append(t)
        story.append(Spacer(1, 25))

        # QR and Authentication Panel
        rl_qr = RLImage(qr_buf, width=100, height=100)
        auth_note = Paragraph(
            f"<b>Scannable Authenticity Verification</b><br/>"
            f"Scan the QR code with any smartphone or bank scanner to verify this certificate on the Milk Hub registry.<br/><br/>"
            f"<b>Verification Code:</b> {cert_code}<br/>"
            f"<b>Issued At:</b> {str(cert['issued_at'])[:19]}",
            ParagraphStyle('AuthNote', parent=styles['Normal'], fontSize=8.5, leading=12, textColor=colors.HexColor('#475569'))
        )
        auth_table = Table([[rl_qr, auth_note]], colWidths=[120, 360])
        auth_table.setStyle(TableStyle([
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f0fdf4')),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#bbf7d0')),
            ('PADDING', (0,0), (-1,-1), 10),
        ]))
        story.append(auth_table)

        doc.build(story)
        pdf_buf.seek(0)
        return send_file(pdf_buf, mimetype="application/pdf", as_attachment=True, download_name=f"Milk_Certificate_{cert_code}.pdf")
    finally:
        cur.close()
        con.close()


@app.route("/verify/<cert_code>", methods=["GET"])
@limiter.limit("30 per minute")
def public_verify_certificate(cert_code):
    """
    Public verification endpoint (safe for banks and credit unions).
    Rate-limited (max 30 requests per minute per IP) via Flask-Limiter.
    Renders clean verification page showing only:
    center name, partial farmer name, period, litres, earnings, and valid/revoked status.
    NEVER leaks Aadhaar, bank account, or phone number.
    """
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT c.*, u.user_name, a.milk_center_name
            FROM supply_certificates c
            LEFT JOIN users u ON c.user_id = u.user_id AND c.author_id = u.author_id
            LEFT JOIN authors a ON c.author_id = a.author_id
            WHERE c.cert_code = %s
        """, (cert_code,))
        cert = cur.fetchone()

        if not cert:
            return """
            <!DOCTYPE html><html><head><title>Invalid Certificate</title><meta name='viewport' content='width=device-width, initial-scale=1.0'>
            <style>body{font-family:sans-serif;background:#f8fafc;padding:40px;text-align:center;color:#1e293b;}</style></head><body>
            <div style='max-width:500px;margin:auto;background:white;padding:30px;border-radius:12px;border:1px solid #e2e8f0;'>
            <h2 style='color:#dc2626;'>Certificate Not Found</h2>
            <p>The certificate code is invalid or has expired.</p>
            </div></body></html>
            """, 404

        raw_name = cert.get("user_name") or f"Farmer {cert['user_id']}"
        # Partial masking: "Ramesh Kumar" -> "R***** K****"
        def mask_name(name):
            parts = name.split()
            masked = []
            for p in parts:
                if len(p) <= 2:
                    masked.append(p[0] + "*")
                else:
                    masked.append(p[0] + ("*" * (len(p) - 1)))
            return " ".join(masked)

        partial_name = mask_name(raw_name)
        center_name = cert.get("milk_center_name") or "Milk Hub Dairy Centre"
        is_revoked = cert["revoked"] == 1
        status_badge = "<span style='background:#fee2e2;color:#b91c1c;padding:4px 12px;border-radius:16px;font-weight:bold;'>REVOKED</span>" if is_revoked else "<span style='background:#dcfce7;color:#15803d;padding:4px 12px;border-radius:16px;font-weight:bold;'>OFFICIALLY VERIFIED</span>"

        safe_code = escape(cert_code)
        safe_center = escape(center_name)
        safe_name = escape(partial_name)
        safe_period_from = escape(str(cert['period_from']))
        safe_period_to = escape(str(cert['period_to']))
        safe_issued_at = escape(str(cert['issued_at'])[:10])

        return f"""
        <!DOCTYPE html>
        <html lang="en">
        <head>
          <meta charset="utf-8">
          <meta name="viewport" content="width=device-width, initial-scale=1.0">
          <title>Verify Certificate {safe_code} — Milk Hub</title>
          <style>
            body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #f1f5f9; padding: 30px 15px; margin: 0; color: #1e293b; }}
            .card {{ max-width: 540px; margin: 20px auto; background: white; border-radius: 12px; padding: 28px; box-shadow: 0 4px 12px rgba(0,0,0,0.06); border: 1px solid #e2e8f0; }}
            .title {{ font-size: 1.25rem; font-weight: 700; color: #1e3a8a; margin: 0 0 4px 0; }}
            .sub {{ font-size: 0.85rem; color: #64748b; margin-bottom: 20px; }}
            .row {{ display: flex; justify-content: space-between; padding: 10px 0; border-bottom: 1px solid #f1f5f9; font-size: 0.92rem; }}
            .label {{ color: #64748b; font-weight: 500; }}
            .val {{ font-weight: 600; color: #0f172a; text-align: right; }}
            .footer {{ text-align: center; margin-top: 20px; font-size: 0.78rem; color: #94a3b8; }}
          </style>
        </head>
        <body>
          <div class="card">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom: 12px;">
              <span style="font-size: 0.8rem; font-family: monospace; color: #2563eb; font-weight: bold;">ID: {safe_code}</span>
              {status_badge}
            </div>
            <div class="title">Milk Hub Verification Registry</div>
            <div class="sub">Audited Milk Supply & Performance Record</div>

            <div class="row">
              <span class="label">Collection Centre</span>
              <span class="val">{safe_center}</span>
            </div>
            <div class="row">
              <span class="label">Farmer Name</span>
              <span class="val">{safe_name}</span>
            </div>
            <div class="row">
              <span class="label">Audited Period</span>
              <span class="val">{safe_period_from} to {safe_period_to}</span>
            </div>
            <div class="row">
              <span class="label">Total Litres Supplied</span>
              <span class="val">{float(cert['total_litres']):,.1f} Litres</span>
            </div>
            <div class="row">
              <span class="label">Average Quality</span>
              <span class="val">FAT {float(cert['avg_fat']):.2f}% | SNF {float(cert['avg_snf']):.2f}%</span>
            </div>
            <div class="row">
              <span class="label">Total Earnings Value</span>
              <span class="val" style="color:#15803d; font-size:1.05rem;">₹ {float(cert['total_earnings']):,.2f}</span>
            </div>
            <div class="row" style="border-bottom:none;">
              <span class="label">Issued Date</span>
              <span class="val">{safe_issued_at}</span>
            </div>

            <div class="footer">
              Tamper-evident digital supply certificate record.<br/>Personal identifiers (Aadhaar, phone, account) are protected.
            </div>
          </div>
        </body>
        </html>
        """
    finally:
        cur.close()
        con.close()


# ============================================================
# 5. ANIMAL PROFILES API (FARMER & ADMINISTRATOR)
# ============================================================
def compute_animal_metrics(animal):
    """
    Derived values (not stored in DB):
    days in milk = today - last_calving_date
    Stage: early < 100, mid 100-200, late > 200
    """
    from datetime import date as dt_date, datetime as dt_datetime
    today = dt_date.today()

    last_calving = animal.get("last_calving_date")
    status = animal.get("status") or "MILKING"
    days_in_milk = None
    lactation_stage = None

    if last_calving:
        if isinstance(last_calving, str):
            try:
                last_calving = dt_datetime.strptime(last_calving.split(" ")[0], "%Y-%m-%d").date()
            except Exception:
                last_calving = None
        elif isinstance(last_calving, dt_datetime):
            last_calving = last_calving.date()

        if last_calving and last_calving <= today:
            diff_days = (today - last_calving).days
            days_in_milk = diff_days
            if status == "MILKING":
                if diff_days < 100:
                    lactation_stage = "Early"
                elif diff_days <= 200:
                    lactation_stage = "Mid"
                else:
                    lactation_stage = "Late"
            elif status == "DRY":
                lactation_stage = "Dry Period"
            elif status == "PREGNANT":
                lactation_stage = "Pregnant"
            else:
                lactation_stage = status.title()

    animal["days_in_milk"] = days_in_milk
    animal["lactation_stage"] = lactation_stage
    if animal.get("date_of_birth"):
        animal["date_of_birth"] = str(animal["date_of_birth"])
    if animal.get("last_calving_date"):
        animal["last_calving_date"] = str(animal["last_calving_date"])
    if animal.get("created_at"):
        animal["created_at"] = str(animal["created_at"])
    return animal


# ============================================================
# LIVESTOCK HERD DEFAULTS & CONFIGURATION
# ============================================================
HERD_DEFAULTS = {
    "pregnancy_check_days": 60,
    "gestation_days": {
        "COW": 283,
        "BUFFALO": 310
    },
    "dry_off_days_before_calving": 60
}

THI_LEVELS = {
    "COMFORTABLE": (0, 72, "none"),
    "MILD": (72, 78, "mild"),
    "MODERATE": (78, 89, "moderate"),
    "SEVERE": (89, 98, "severe"),
    "EXTREME": (98, 999, "extreme")
}

LEVEL_RANKS = {"none": 0, "mild": 1, "moderate": 2, "severe": 3, "extreme": 4}

def get_thi_level(thi, buffalo_shift=False):
    """
    Computes THI category according to standard dairy livestock thresholds:
      below 72: none (comfortable)
      72 to <78: mild
      78 to <89: moderate
      89 to <98: severe
      98 and above: extreme
    Buffalo sensitivity shift: Buffaloes have fewer sweat glands (~1/6th of cattle)
    and dark hide, so a 1-level sensitivity shift applies when buffaloes predominate.
    """
    if thi < 72:
        level = "none"
    elif thi < 78:
        level = "mild"
    elif thi < 89:
        level = "moderate"
    elif thi < 98:
        level = "severe"
    else:
        level = "extreme"

    if buffalo_shift and level != "none":
        shift_map = {
            "mild": "moderate",
            "moderate": "severe",
            "severe": "extreme",
            "extreme": "extreme"
        }
        level = shift_map.get(level, level)

    return level


def compute_heat_stress_window(weather_data, buffalo_shift=False):
    """
    Computes hourly Temperature-Humidity Index over the 48h forecast window.
    THI formula: thi = (1.8*t + 32) - (0.55 - 0.0055*rh) * (1.8*t - 26)
    The window is the longest contiguous run of hours at the highest non-comfortable level.
    """
    from datetime import date as dt_date, datetime as dt_datetime
    hourly = weather_data.get("hourly") or {}
    times = hourly.get("time") or []
    temps = hourly.get("temperature_2m") or []
    rhs = hourly.get("relative_humidity_2m") or []

    if not times or not temps or not rhs:
        return {
            "success": True,
            "level": "none",
            "peak_thi": None,
            "window": None,
            "date": str(dt_date.today()),
            "tips": []
        }

    n = min(len(times), len(temps), len(rhs))
    hour_entries = []
    max_rank = 0
    max_thi = 0.0

    for i in range(n):
        t = float(temps[i])
        rh = float(rhs[i])
        thi = (1.8 * t + 32.0) - (0.55 - 0.0055 * rh) * (1.8 * t - 26.0)
        level = get_thi_level(thi, buffalo_shift=buffalo_shift)
        rank = LEVEL_RANKS.get(level, 0)
        if thi > max_thi:
            max_thi = thi
        if rank > max_rank:
            max_rank = rank

        hour_entries.append({
            "time": times[i],
            "temp": t,
            "rh": rh,
            "thi": thi,
            "level": level,
            "rank": rank
        })

    if max_rank == 0:
        return {
            "success": True,
            "level": "none",
            "peak_thi": round(max_thi, 1),
            "window": None,
            "date": str(dt_date.today()),
            "tips": []
        }

    peak_level = [k for k, v in LEVEL_RANKS.items() if v == max_rank][0]

    runs = []
    current_run = []
    for entry in hour_entries:
        if entry["rank"] == max_rank:
            current_run.append(entry)
        else:
            if current_run:
                runs.append(current_run)
                current_run = []
    if current_run:
        runs.append(current_run)

    longest_run = max(runs, key=len) if runs else []

    window = None
    alert_date = str(dt_date.today())

    if longest_run:
        first_t = longest_run[0]["time"]
        last_t = longest_run[-1]["time"]
        try:
            dt_start = dt_datetime.fromisoformat(first_t)
            dt_end = dt_datetime.fromisoformat(last_t)
            alert_date = str(dt_start.date())

            today = dt_date.today()
            if dt_start.date() == today:
                day_word = "today"
            elif (dt_start.date() - today).days == 1:
                day_word = "tomorrow"
            else:
                day_word = dt_start.strftime("%b %d")

            start_fmt = dt_start.strftime("%I %p").lstrip("0")
            end_fmt = dt_end.strftime("%I %p").lstrip("0")
            label = f"{start_fmt} - {end_fmt} {day_word}"

            window = {
                "start": dt_start.strftime("%H:%M"),
                "end": dt_end.strftime("%H:%M"),
                "label": label,
                "date": str(dt_start.date()),
                "duration_hours": len(longest_run)
            }
        except Exception:
            window = {
                "start": first_t,
                "end": last_t,
                "label": f"{first_t} to {last_t}",
                "date": alert_date,
                "duration_hours": len(longest_run)
            }

    tips = [
        "Provide continuous, clean, cool drinking water in shaded troughs (cattle require up to 150L/day).",
        "Keep animals in well-ventilated sheds with active fans, misters, or roof thatch shade.",
        "Shift concentrate and fodder feeding to cooler hours (early morning before 7 AM or after 7 PM).",
        "Avoid moving, vaccinating, deworming, or exerting livestock during midday heat hours."
    ]
    if buffalo_shift:
        tips.append("Splash or wallow buffaloes with cool water 2-3 times daily to aid evaporative cooling.")

    return {
        "success": True,
        "level": peak_level,
        "peak_thi": round(max_thi, 1),
        "window": window,
        "date": alert_date,
        "tips": tips
    }


# ============================================================
# FARMER ANIMAL & EVENT APIS
# ============================================================
@app.route("/api/farmer/animals", methods=["GET", "POST"])
@role_required("farmer")
def api_farmer_animals():
    data = request.get_json(silent=True) or {}
    req_uid = request.args.get("user_id") or data.get("user_id")
    req_aid = request.args.get("author_id") or data.get("author_id")
    uid, aid, err = get_tenant_and_farmer(req_uid, req_aid)
    if err:
        return err
    user_id = uid
    author_id = aid
    is_farmer = (session.get("role") in ("farmer", "user"))

    con = get_db()
    cur = con.cursor(dictionary=True)

    if request.method == "GET":
        try:
            status_filter = clean_str(request.args.get("status"))
            species_filter = clean_str(request.args.get("species")).upper()

            params = [author_id]
            query = """
                SELECT a.*, u.user_name
                FROM animals a
                LEFT JOIN users u ON a.user_id = u.user_id AND a.author_id = u.author_id
                WHERE a.author_id = %s
            """

            if user_id:
                query += " AND a.user_id = %s"
                params.append(user_id)
            elif is_farmer:
                return jsonify(success=False, error="User ID required for member view"), 400

            if status_filter:
                query += " AND a.status = %s"
                params.append(status_filter)

            if species_filter and species_filter in ["COW", "BUFFALO"]:
                query += " AND a.species = %s"
                params.append(species_filter)

            query += " ORDER BY a.status = 'MILKING' DESC, a.created_at DESC"
            cur.execute(query, tuple(params))
            rows = cur.fetchall()

            processed = [compute_animal_metrics(r) for r in rows]
            return jsonify(success=True, data=processed, count=len(processed))
        finally:
            cur.close()
            con.close()

    # POST - Create Animal Profile
    data = request.json or {}
    target_user_id = user_id if is_farmer else clean_str(data.get("user_id") or user_id)
    tag_no = clean_str(data.get("tag_no")).upper()
    name = clean_str(data.get("name"))
    species = clean_str(data.get("species")).upper()
    breed = clean_str(data.get("breed"))
    dob = clean_str(data.get("date_of_birth")) or None
    lactation_no = int(data.get("lactation_no") or 1)
    last_calving = clean_str(data.get("last_calving_date")) or None
    status = clean_str(data.get("status") or "MILKING").upper()
    notes = clean_str(data.get("notes") or "")[:255]

    if not target_user_id:
        return jsonify(success=False, error="User/Farmer ID is required"), 400
    if not tag_no:
        return jsonify(success=False, error="Tag Number is required"), 400
    if species not in ["COW", "BUFFALO"]:
        return jsonify(success=False, error="Species must be COW or BUFFALO"), 400
    if status not in ["MILKING", "DRY", "PREGNANT", "SOLD", "DEAD"]:
        status = "MILKING"

    try:
        cur.execute("""
            SELECT id FROM animals
            WHERE author_id = %s AND user_id = %s AND tag_no = %s
            LIMIT 1
        """, (author_id, target_user_id, tag_no))
        if cur.fetchone():
            return jsonify(success=False, error=f"An animal with Tag #{tag_no} already exists for this member"), 400

        cur.execute("""
            INSERT INTO animals (
                author_id, user_id, tag_no, name, species, breed,
                date_of_birth, lactation_no, last_calving_date, status, notes
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (author_id, target_user_id, tag_no, name, species, breed, dob, lactation_no, last_calving, status, notes))
        con.commit()
        new_id = cur.lastrowid
        invalidate_insight_cache(author_id, target_user_id)
        return jsonify(
            success=True,
            message=f"Animal #{tag_no} ({name or species}) registered successfully.",
            animal_id=new_id
        )
    except Exception as e:
        con.rollback()
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, error="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


@app.route("/api/farmer/animals/<int:id>", methods=["GET", "PUT", "DELETE"])
@role_required("farmer")
def api_farmer_animal_detail(id):
    data = request.get_json(silent=True) or {}
    req_uid = request.args.get("user_id") or data.get("user_id")
    req_aid = request.args.get("author_id") or data.get("author_id")
    uid, aid, err = get_tenant_and_farmer(req_uid, req_aid)
    if err:
        return err
    user_id = uid
    author_id = aid
    is_farmer = (session.get("role") in ("farmer", "user"))

    con = get_db()
    cur = con.cursor(dictionary=True)

    try:
        # Strict ownership verification: Farmer restricted to own animals; Admin has access to all animals in their center
        if is_farmer:
            cur.execute("""
                SELECT * FROM animals
                WHERE id = %s AND user_id = %s AND author_id = %s
            """, (id, user_id, author_id))
        else:
            cur.execute("""
                SELECT * FROM animals
                WHERE id = %s AND author_id = %s
            """, (id, author_id))
        animal = cur.fetchone()

        if not animal:
            return jsonify(success=False, error="Animal not found or access denied"), 404

        target_user_id = animal["user_id"]

        if request.method == "GET":
            return jsonify(success=True, data=compute_animal_metrics(animal))

        elif request.method == "PUT":
            data = request.json or {}
            tag_no = clean_str(data.get("tag_no") or animal["tag_no"]).upper()
            name = clean_str(data.get("name") if data.get("name") is not None else animal["name"])
            species = clean_str(data.get("species") or animal["species"]).upper()
            breed = clean_str(data.get("breed") if data.get("breed") is not None else animal["breed"])
            dob = clean_str(data.get("date_of_birth")) if "date_of_birth" in data else animal["date_of_birth"]
            lactation_no = int(data.get("lactation_no") if data.get("lactation_no") is not None else animal["lactation_no"] or 1)
            last_calving = clean_str(data.get("last_calving_date")) if "last_calving_date" in data else animal["last_calving_date"]
            status = clean_str(data.get("status") or animal["status"]).upper()
            notes = clean_str(data.get("notes") if data.get("notes") is not None else animal["notes"])[:255]

            if species not in ["COW", "BUFFALO"]:
                return jsonify(success=False, error="Species must be COW or BUFFALO"), 400
            if status not in ["MILKING", "DRY", "PREGNANT", "SOLD", "DEAD"]:
                status = animal["status"]

            if tag_no != animal["tag_no"]:
                cur.execute("""
                    SELECT id FROM animals
                    WHERE author_id = %s AND user_id = %s AND tag_no = %s AND id != %s
                """, (author_id, target_user_id, tag_no, id))
                if cur.fetchone():
                    return jsonify(success=False, error=f"Tag #{tag_no} already exists for this member"), 400

            cur.execute("""
                UPDATE animals
                SET tag_no = %s, name = %s, species = %s, breed = %s,
                    date_of_birth = %s, lactation_no = %s, last_calving_date = %s,
                    status = %s, notes = %s
                WHERE id = %s AND user_id = %s AND author_id = %s
            """, (tag_no, name, species, breed, dob or None, lactation_no, last_calving or None, status, notes, id, target_user_id, author_id))
            con.commit()
            invalidate_insight_cache(author_id, target_user_id)
            return jsonify(success=True, message=f"Animal #{tag_no} updated successfully.")

        elif request.method == "DELETE":
            data = request.json or {}
            retire_status = clean_str(data.get("status") or "SOLD").upper()
            if retire_status not in ["SOLD", "DEAD"]:
                retire_status = "SOLD"

            cur.execute("""
                UPDATE animals
                SET status = %s
                WHERE id = %s AND user_id = %s AND author_id = %s
            """, (retire_status, id, target_user_id, author_id))
            con.commit()
            invalidate_insight_cache(author_id, target_user_id)
            return jsonify(
                success=True,
                message=f"Animal #{animal['tag_no']} status updated to {retire_status}."
            )

    except Exception as e:
        con.rollback()
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, error="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


@app.route("/api/farmer/animals/<int:id>/events", methods=["GET", "POST"])
@role_required("farmer")
def api_farmer_animal_events_route(id):
    from datetime import date as dt_date, timedelta as dt_timedelta, datetime as dt_datetime
    data = request.get_json(silent=True) or {}
    req_uid = request.args.get("user_id") or data.get("user_id")
    req_aid = request.args.get("author_id") or data.get("author_id")
    uid, aid, err = get_tenant_and_farmer(req_uid, req_aid)
    if err:
        return err
    user_id = uid
    author_id = aid
    is_farmer = (session.get("role") in ("farmer", "user"))

    con = get_db()
    cur = con.cursor(dictionary=True)

    try:
        # Check animal ownership
        if user_id:
            cur.execute("SELECT * FROM animals WHERE id=%s AND user_id=%s AND author_id=%s", (id, user_id, author_id))
        else:
            cur.execute("SELECT * FROM animals WHERE id=%s AND author_id=%s", (id, author_id))
        animal = cur.fetchone()
        if not animal:
            return jsonify(success=False, error="Animal not found or access denied"), 404

        target_user_id = animal["user_id"]
        species = (animal.get("species") or "COW").upper()

        if request.method == "GET":
            cur.execute("""
                SELECT id, animal_id, user_id, author_id, event_type, due_date, done_date,
                       status, notes, notified_at, created_at
                FROM animal_events
                WHERE animal_id = %s AND user_id = %s AND author_id = %s
                ORDER BY due_date ASC, id ASC
            """, (id, target_user_id, author_id))
            events = cur.fetchall()
            for ev in events:
                if ev.get("due_date"):
                    ev["due_date"] = str(ev["due_date"])
                if ev.get("done_date"):
                    ev["done_date"] = str(ev["done_date"])
                if ev.get("notified_at"):
                    ev["notified_at"] = str(ev["notified_at"])
                if ev.get("created_at"):
                    ev["created_at"] = str(ev["created_at"])
            return jsonify(
                success=True,
                data=events,
                animal={"id": animal["id"], "tag_no": animal["tag_no"], "name": animal["name"], "species": animal["species"]},
                disclaimer="Estimated dates - please confirm with your veterinarian."
            )

        # POST: Create animal event
        data = request.json or {}
        event_type = clean_str(data.get("event_type")).upper()
        allowed_types = ['INSEMINATION', 'PREGNANCY_CHECK', 'EXPECTED_CALVING', 'CALVED', 'VACCINATION', 'DEWORMING', 'DRY_OFF', 'VET_VISIT', 'OTHER']
        if event_type not in allowed_types:
            return jsonify(success=False, error=f"Invalid event_type. Must be one of {', '.join(allowed_types)}"), 400

        due_date_str = clean_str(data.get("due_date"))
        done_date_str = clean_str(data.get("done_date")) or None
        status = clean_str(data.get("status") or "PLANNED").upper()
        if status not in ['PLANNED', 'DONE', 'SKIPPED']:
            status = "PLANNED"
        notes = clean_str(data.get("notes") or "")[:255]

        if not due_date_str:
            if done_date_str:
                due_date_str = done_date_str
            else:
                due_date_str = str(dt_date.today())

        try:
            due_date_obj = dt_datetime.strptime(due_date_str.split(" ")[0], "%Y-%m-%d").date()
        except Exception:
            return jsonify(success=False, error="Invalid due_date format (YYYY-MM-DD)"), 400

        done_date_obj = None
        if done_date_str:
            try:
                done_date_obj = dt_datetime.strptime(done_date_str.split(" ")[0], "%Y-%m-%d").date()
            except Exception:
                pass

        if status == "DONE" and not done_date_obj:
            done_date_obj = dt_date.today()

        # Insert main event
        cur.execute("""
            INSERT INTO animal_events (
                animal_id, user_id, author_id, event_type, due_date, done_date, status, notes
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (id, target_user_id, author_id, event_type, due_date_obj, done_date_obj, status, notes))
        event_id = cur.lastrowid

        created_followups = []

        # Auto follow-ups on INSEMINATION
        if event_type == "INSEMINATION":
            insem_date = done_date_obj or due_date_obj

            # Mark earlier auto-created PLANNED rows for that animal as SKIPPED so there are no duplicates
            cur.execute("""
                UPDATE animal_events
                SET status = 'SKIPPED'
                WHERE animal_id = %s AND user_id = %s AND author_id = %s
                  AND status = 'PLANNED'
                  AND event_type IN ('PREGNANCY_CHECK', 'EXPECTED_CALVING', 'DRY_OFF')
            """, (id, target_user_id, author_id))

            preg_days = HERD_DEFAULTS.get("pregnancy_check_days", 60)
            gest_days = HERD_DEFAULTS.get("gestation_days", {}).get(species, 283 if species == "COW" else 310)
            dry_off_before = HERD_DEFAULTS.get("dry_off_days_before_calving", 60)

            preg_date = insem_date + dt_timedelta(days=preg_days)
            calving_date = insem_date + dt_timedelta(days=gest_days)
            dry_off_date = calving_date - dt_timedelta(days=dry_off_before)

            followups_to_create = [
                ("PREGNANCY_CHECK", preg_date, "Auto follow-up: Veterinary pregnancy diagnosis."),
                ("EXPECTED_CALVING", calving_date, f"Auto follow-up: Expected calving (~{gest_days}d {species} gestation)."),
                ("DRY_OFF", dry_off_date, "Auto follow-up: Dry-off preparation (60d before expected calving).")
            ]

            for f_type, f_due, f_note in followups_to_create:
                cur.execute("""
                    INSERT INTO animal_events (
                        animal_id, user_id, author_id, event_type, due_date, done_date, status, notes
                    ) VALUES (%s, %s, %s, %s, %s, NULL, 'PLANNED', %s)
                """, (id, target_user_id, author_id, f_type, f_due, f_note))
                created_followups.append({
                    "id": cur.lastrowid,
                    "animal_id": id,
                    "event_type": f_type,
                    "due_date": str(f_due),
                    "status": "PLANNED",
                    "notes": f_note
                })

        # Calving: when a CALVED event is marked DONE (or is created with a done_date),
        # set animals.last_calving_date, increment lactation_no, set status to MILKING,
        # and resolve pending EXPECTED_CALVING and DRY_OFF rows in ONE database transaction
        if event_type == "CALVED" and (status == "DONE" or done_date_obj is not None):
            calve_date = done_date_obj or due_date_obj
            cur.execute("""
                UPDATE animals
                SET last_calving_date = %s,
                    lactation_no = COALESCE(lactation_no, 0) + 1,
                    status = 'MILKING'
                WHERE id = %s AND user_id = %s AND author_id = %s
            """, (calve_date, id, target_user_id, author_id))

            cur.execute("""
                UPDATE animal_events
                SET status = 'DONE', done_date = COALESCE(done_date, %s)
                WHERE animal_id = %s AND user_id = %s AND author_id = %s
                  AND status = 'PLANNED'
                  AND event_type IN ('EXPECTED_CALVING', 'DRY_OFF')
            """, (calve_date, id, target_user_id, author_id))

        con.commit()
        invalidate_insight_cache(author_id, target_user_id)

        return jsonify(
            success=True,
            message=f"Event {event_type} recorded successfully.",
            event_id=event_id,
            followups=created_followups,
            disclaimer="Estimated dates - please confirm with your veterinarian." if created_followups else None
        )
    except Exception as e:
        con.rollback()
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, error="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


@app.route("/api/farmer/events/<int:id>", methods=["PUT", "DELETE"])
@role_required("farmer")
def api_farmer_event_detail(id):
    from datetime import date as dt_date, datetime as dt_datetime
    data = request.get_json(silent=True) or {}
    req_uid = request.args.get("user_id") or data.get("user_id")
    req_aid = request.args.get("author_id") or data.get("author_id")
    uid, aid, err = get_tenant_and_farmer(req_uid, req_aid)
    if err:
        return err
    user_id = uid
    author_id = aid
    is_farmer = (session.get("role") in ("farmer", "user"))

    con = get_db()
    cur = con.cursor(dictionary=True)

    try:
        # Check event ownership
        if user_id:
            cur.execute("""
                SELECT * FROM animal_events
                WHERE id = %s AND user_id = %s AND author_id = %s
            """, (id, user_id, author_id))
        else:
            cur.execute("SELECT * FROM animal_events WHERE id = %s AND author_id = %s", (id, author_id))
        event = cur.fetchone()
        if not event:
            return jsonify(success=False, error="Event not found or access denied"), 404

        target_user_id = event["user_id"]
        animal_id = event["animal_id"]
        event_type = event["event_type"]

        if request.method == "DELETE":
            # DELETE /events/<id>: only allowed while PLANNED
            if event["status"] != "PLANNED":
                return jsonify(success=False, error="Only PLANNED events can be deleted"), 400

            cur.execute("DELETE FROM animal_events WHERE id = %s AND user_id = %s AND author_id = %s", (id, target_user_id, author_id))
            con.commit()
            invalidate_insight_cache(author_id, target_user_id)
            return jsonify(success=True, message="Event deleted successfully.")

        # PUT: Edit due_date / notes / status
        data = request.json or {}
        due_date_str = clean_str(data.get("due_date")) if "due_date" in data else str(event["due_date"])
        notes_str = clean_str(data.get("notes")) if "notes" in data else event["notes"]
        status_str = clean_str(data.get("status") or event["status"]).upper()
        if status_str not in ['PLANNED', 'DONE', 'SKIPPED']:
            status_str = event["status"]

        done_date_str = clean_str(data.get("done_date")) if "done_date" in data else (str(event["done_date"]) if event["done_date"] else None)

        # Marking DONE sets done_date to today unless one is supplied
        if status_str == "DONE" and not done_date_str:
            done_date_str = str(dt_date.today())

        cur.execute("""
            UPDATE animal_events
            SET due_date = %s, done_date = %s, status = %s, notes = %s
            WHERE id = %s AND user_id = %s AND author_id = %s
        """, (due_date_str, done_date_str, status_str, notes_str, id, target_user_id, author_id))

        # Atomic transaction: when a CALVED event is marked DONE
        if event_type == "CALVED" and status_str == "DONE":
            calve_date = done_date_str or str(dt_date.today())
            cur.execute("""
                UPDATE animals
                SET last_calving_date = %s,
                    lactation_no = COALESCE(lactation_no, 0) + 1,
                    status = 'MILKING'
                WHERE id = %s AND user_id = %s AND author_id = %s
            """, (calve_date, animal_id, target_user_id, author_id))

            cur.execute("""
                UPDATE animal_events
                SET status = 'DONE', done_date = COALESCE(done_date, %s)
                WHERE animal_id = %s AND user_id = %s AND author_id = %s
                  AND status = 'PLANNED'
                  AND event_type IN ('EXPECTED_CALVING', 'DRY_OFF')
            """, (calve_date, animal_id, target_user_id, author_id))

        con.commit()
        invalidate_insight_cache(author_id, target_user_id)
        return jsonify(success=True, message="Event updated successfully.")
    except Exception as e:
        con.rollback()
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, error="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


@app.route("/api/farmer/events/upcoming", methods=["GET"])
@login_required
def api_farmer_upcoming_events():
    uid, aid, err = get_tenant_and_farmer(request.args.get("user_id"), request.args.get("author_id"))
    if err:
        return err
    user_id = uid
    author_id = aid
    is_farmer = (session.get("role") in ("farmer", "user"))

    days = request.args.get("days", 7)
    try:
        days = int(days)
        if days < 1:
            days = 7
    except Exception:
        days = 7

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        if user_id:
            query = """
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
            """
            cur.execute(query, (author_id, user_id, days))
        else:
            query = """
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
            """
            cur.execute(query, (author_id, days))
        rows = cur.fetchall()
        for r in rows:
            if r.get("due_date"):
                r["due_date"] = str(r["due_date"])
            if r.get("done_date"):
                r["done_date"] = str(r["done_date"])
            if r.get("notified_at"):
                r["notified_at"] = str(r["notified_at"])
            if r.get("created_at"):
                r["created_at"] = str(r["created_at"])
            r["is_overdue"] = bool(r.get("is_overdue"))

        return jsonify(
            success=True,
            data=rows,
            count=len(rows),
            disclaimer="Estimated dates - please confirm with your veterinarian."
        )
    finally:
        cur.close()
        con.close()


@app.route("/api/farmer/heat-stress", methods=["GET"])
@role_required("farmer")
def api_farmer_heat_stress():
    from datetime import date as dt_date
    uid, aid, err = get_tenant_and_farmer(request.args.get("user_id"), request.args.get("author_id"))
    if err:
        return err
    user_id = uid
    author_id = aid
    is_farmer = (session.get("role") in ("farmer", "user"))

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("SELECT latitude, longitude, milk_center_name FROM authors WHERE author_id = %s", (author_id,))
        author_row = cur.fetchone()
        if not author_row or author_row.get("latitude") is None or author_row.get("longitude") is None:
            return jsonify(
                success=True,
                level="none",
                no_coordinates=True,
                message="Center coordinates not configured. Add location in center settings to activate weather alerts.",
                stale=False,
                tips=[]
            )

        lat = float(author_row["latitude"])
        lng = float(author_row["longitude"])

        buffalo_shift = False
        if user_id:
            cur.execute("""
                SELECT species, COUNT(*) as cnt
                FROM animals
                WHERE author_id = %s AND user_id = %s AND status IN ('MILKING', 'DRY', 'PREGNANT')
                GROUP BY species
            """, (author_id, user_id))
            sp_counts = {r["species"].upper(): r["cnt"] for r in cur.fetchall()}
            if sp_counts.get("BUFFALO", 0) > sp_counts.get("COW", 0):
                buffalo_shift = True

        # Check weather cache (refresh only if older than 4 hours)
        cur.execute("""
            SELECT fetched_at, payload,
                   (fetched_at < DATE_SUB(NOW(), INTERVAL 4 HOUR)) AS is_expired
            FROM weather_cache
            WHERE author_id = %s
        """, (author_id,))
        cache_row = cur.fetchone()

        weather_data = None
        is_stale = False
        need_fetch = (not cache_row) or bool(cache_row.get("is_expired"))

        if need_fetch:
            try:
                import requests
                url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lng}&hourly=temperature_2m,relative_humidity_2m&forecast_days=2&timezone=auto"
                resp = requests.get(url, timeout=5)
                if resp.status_code == 200:
                    weather_data = resp.json()
                    import json
                    cur.execute("""
                        INSERT INTO weather_cache (author_id, fetched_at, payload)
                        VALUES (%s, NOW(), %s)
                        ON DUPLICATE KEY UPDATE fetched_at = NOW(), payload = VALUES(payload)
                    """, (author_id, json.dumps(weather_data)))
                    con.commit()
                else:
                    raise Exception(f"Open-Meteo returned status {resp.status_code}")
            except Exception as net_err:
                print(f"[WEATHER FETCH NOTICE] {net_err}")
                if cache_row and cache_row.get("payload"):
                    import json
                    weather_data = json.loads(cache_row["payload"]) if isinstance(cache_row["payload"], str) else cache_row["payload"]
                    is_stale = True
                else:
                    return jsonify(
                        success=True,
                        level="none",
                        peak_thi=None,
                        window=None,
                        date=str(dt_date.today()),
                        tips=[],
                        stale=True,
                        message="Forecast currently unavailable"
                    )
        else:
            import json
            weather_data = json.loads(cache_row["payload"]) if isinstance(cache_row["payload"], str) else cache_row["payload"]

        result = compute_heat_stress_window(weather_data, buffalo_shift=buffalo_shift)
        result["stale"] = is_stale
        result["buffalo_shift"] = buffalo_shift
        return jsonify(result)

    except Exception as e:
        app.logger.warning("Heat stress notice: %s", e)
        return jsonify(
            success=True,
            level="none",
            peak_thi=None,
            window=None,
            date=str(dt_date.today()),
            tips=[],
            stale=True,
            error="Forecast unavailable"
        )
    finally:
        cur.close()
        con.close()


# ============================================================
# MILK ANALYZER INTEGRATION API (ADMIN ONLY, SCOPED BY author_id)
# ============================================================

@app.route("/api/admin/analyzer/config", methods=["GET"])
@role_required("admin")
def get_analyzer_config():
    return jsonify(
        success=True,
        ttl_seconds=ANALYZER_READING_TTL_SECONDS,
        simulator_enabled=ANALYZER_SIMULATOR
    )


@app.route("/api/admin/analyzer/profiles", methods=["GET"])
@role_required("admin")
def get_analyzer_profiles():
    author_id = session.get("author_id")
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT id, author_id, name, baud_rate, data_bits, parity, stop_bits, flow_control, line_ending, line_pattern, is_active, created_at
            FROM analyzer_profiles
            WHERE author_id = %s
            ORDER BY id DESC
        """, (author_id,))
        profiles = cur.fetchall()
        for p in profiles:
            if p.get("created_at"):
                p["created_at"] = p["created_at"].strftime("%Y-%m-%d %H:%M:%S")
        return jsonify(success=True, profiles=profiles)
    finally:
        cur.close()
        con.close()


@app.route("/api/admin/analyzer/profiles", methods=["POST"])
@role_required("admin")
def create_analyzer_profile():
    author_id = session.get("author_id")
    data = request.json or {}

    name = clean_str(data.get("name"))
    if not name or len(name) > 80:
        return jsonify(success=False, error="Profile name must be between 1 and 80 characters"), 400

    baud_rate = data.get("baud_rate", 9600)
    try:
        baud_rate = int(baud_rate)
    except (ValueError, TypeError):
        return jsonify(success=False, error="Invalid baud rate value"), 400
    if baud_rate not in ALLOWED_BAUD_RATES:
        return jsonify(success=False, error=f"Baud rate must be one of: {sorted(ALLOWED_BAUD_RATES)}"), 400

    data_bits = data.get("data_bits", 8)
    try:
        data_bits = int(data_bits)
    except (ValueError, TypeError):
        return jsonify(success=False, error="Invalid data bits value"), 400
    if data_bits not in ALLOWED_DATA_BITS:
        return jsonify(success=False, error="Data bits must be 7 or 8"), 400

    parity = str(data.get("parity", "none")).lower()
    if parity not in ALLOWED_PARITIES:
        return jsonify(success=False, error="Parity must be 'none', 'even', or 'odd'"), 400

    stop_bits = data.get("stop_bits", 1)
    try:
        stop_bits = int(stop_bits)
    except (ValueError, TypeError):
        return jsonify(success=False, error="Invalid stop bits value"), 400
    if stop_bits not in ALLOWED_STOP_BITS:
        return jsonify(success=False, error="Stop bits must be 1 or 2"), 400

    flow_control = str(data.get("flow_control", "none")).lower()
    if flow_control not in ALLOWED_FLOW_CONTROLS:
        return jsonify(success=False, error="Flow control must be 'none' or 'hardware'"), 400

    line_ending = str(data.get("line_ending", "LF")).upper()
    if line_ending not in ALLOWED_LINE_ENDINGS:
        return jsonify(success=False, error="Line ending must be 'LF', 'CRLF', or 'CR'"), 400

    line_pattern = str(data.get("line_pattern", "")).strip()
    valid, err_msg, _ = validate_analyzer_pattern(line_pattern)
    if not valid:
        return jsonify(success=False, error=err_msg), 400

    is_active = 1 if data.get("is_active") else 0

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        if is_active:
            cur.execute("UPDATE analyzer_profiles SET is_active = 0 WHERE author_id = %s", (author_id,))

        cur.execute("""
            INSERT INTO analyzer_profiles
            (author_id, name, baud_rate, data_bits, parity, stop_bits, flow_control, line_ending, line_pattern, is_active)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (author_id, name, baud_rate, data_bits, parity, stop_bits, flow_control, line_ending, line_pattern, is_active))
        new_id = cur.lastrowid
        con.commit()
        return jsonify(success=True, message="Profile created successfully", profile_id=new_id), 201
    except Exception as e:
        con.rollback()
        app.logger.error("Failed to create profile: %s", e)
        return jsonify(success=False, error="Database error while saving profile"), 500
    finally:
        cur.close()
        con.close()


@app.route("/api/admin/analyzer/profiles/<int:profile_id>", methods=["PUT"])
@role_required("admin")
def update_analyzer_profile(profile_id):
    author_id = session.get("author_id")
    data = request.json or {}

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("SELECT id FROM analyzer_profiles WHERE id = %s AND author_id = %s", (profile_id, author_id))
        existing = cur.fetchone()
        if not existing:
            return jsonify(success=False, error="Analyzer profile not found"), 404

        name = clean_str(data.get("name"))
        if not name or len(name) > 80:
            return jsonify(success=False, error="Profile name must be between 1 and 80 characters"), 400

        baud_rate = data.get("baud_rate", 9600)
        try:
            baud_rate = int(baud_rate)
        except (ValueError, TypeError):
            return jsonify(success=False, error="Invalid baud rate value"), 400
        if baud_rate not in ALLOWED_BAUD_RATES:
            return jsonify(success=False, error=f"Baud rate must be one of: {sorted(ALLOWED_BAUD_RATES)}"), 400

        data_bits = data.get("data_bits", 8)
        try:
            data_bits = int(data_bits)
        except (ValueError, TypeError):
            return jsonify(success=False, error="Invalid data bits value"), 400
        if data_bits not in ALLOWED_DATA_BITS:
            return jsonify(success=False, error="Data bits must be 7 or 8"), 400

        parity = str(data.get("parity", "none")).lower()
        if parity not in ALLOWED_PARITIES:
            return jsonify(success=False, error="Parity must be 'none', 'even', or 'odd'"), 400

        stop_bits = data.get("stop_bits", 1)
        try:
            stop_bits = int(stop_bits)
        except (ValueError, TypeError):
            return jsonify(success=False, error="Invalid stop bits value"), 400
        if stop_bits not in ALLOWED_STOP_BITS:
            return jsonify(success=False, error="Stop bits must be 1 or 2"), 400

        flow_control = str(data.get("flow_control", "none")).lower()
        if flow_control not in ALLOWED_FLOW_CONTROLS:
            return jsonify(success=False, error="Flow control must be 'none' or 'hardware'"), 400

        line_ending = str(data.get("line_ending", "LF")).upper()
        if line_ending not in ALLOWED_LINE_ENDINGS:
            return jsonify(success=False, error="Line ending must be 'LF', 'CRLF', or 'CR'"), 400

        line_pattern = str(data.get("line_pattern", "")).strip()
        valid, err_msg, _ = validate_analyzer_pattern(line_pattern)
        if not valid:
            return jsonify(success=False, error=err_msg), 400

        is_active = 1 if data.get("is_active") else 0
        if is_active:
            cur.execute("UPDATE analyzer_profiles SET is_active = 0 WHERE author_id = %s", (author_id,))

        cur.execute("""
            UPDATE analyzer_profiles
            SET name=%s, baud_rate=%s, data_bits=%s, parity=%s, stop_bits=%s, flow_control=%s, line_ending=%s, line_pattern=%s, is_active=%s
            WHERE id=%s AND author_id=%s
        """, (name, baud_rate, data_bits, parity, stop_bits, flow_control, line_ending, line_pattern, is_active, profile_id, author_id))
        con.commit()
        return jsonify(success=True, message="Profile updated successfully")
    except Exception as e:
        con.rollback()
        app.logger.error("Failed to update profile: %s", e)
        return jsonify(success=False, error="Database error updating profile"), 500
    finally:
        cur.close()
        con.close()


@app.route("/api/admin/analyzer/profiles/<int:profile_id>/activate", methods=["POST"])
@role_required("admin")
def activate_analyzer_profile(profile_id):
    author_id = session.get("author_id")
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("SELECT id FROM analyzer_profiles WHERE id = %s AND author_id = %s", (profile_id, author_id))
        if not cur.fetchone():
            return jsonify(success=False, error="Analyzer profile not found"), 404

        cur.execute("UPDATE analyzer_profiles SET is_active = 0 WHERE author_id = %s", (author_id,))
        cur.execute("UPDATE analyzer_profiles SET is_active = 1 WHERE id = %s AND author_id = %s", (profile_id, author_id))
        con.commit()
        return jsonify(success=True, message="Profile activated successfully")
    finally:
        cur.close()
        con.close()


@app.route("/api/admin/analyzer/test-parse", methods=["POST"])
@role_required("admin")
def test_parse_analyzer():
    data = request.json or {}
    pattern = str(data.get("pattern", "")).strip()
    valid, err_msg, regex = validate_analyzer_pattern(pattern)
    if not valid:
        return jsonify(success=False, error=err_msg), 400

    lines = data.get("lines", [])
    if not isinstance(lines, list):
        return jsonify(success=False, error="Lines must be a list"), 400
    if len(lines) > 50:
        return jsonify(success=False, error="Maximum 50 lines allowed for test-parse"), 400

    for idx, l in enumerate(lines):
        if not isinstance(l, str) or len(l) > 256:
            return jsonify(success=False, error=f"Line {idx+1} exceeds maximum length of 256 characters or is not a string"), 400

    results = []
    matched_count = 0
    unmatched_count = 0
    for l in lines:
        clean = l.strip("\r\n")
        m = safe_regex_search(regex, clean, timeout=0.05)
        if m:
            raw_dict = m.groupdict()
            parsed = {}
            for k, v in raw_dict.items():
                if v is not None:
                    try:
                        parsed[k] = float(v)
                    except (ValueError, TypeError):
                        parsed[k] = v
            results.append({"line": clean, "matched": True, "parsed": parsed})
            matched_count += 1
        else:
            results.append({"line": clean, "matched": False, "parsed": None})
            unmatched_count += 1

    return jsonify(
        success=True,
        results=results,
        matched_count=matched_count,
        unmatched_count=unmatched_count
    )


@app.route("/api/admin/analyzer/ingest", methods=["POST"])
@role_required("admin")
@limiter.limit("120 per minute", key_func=lambda: session.get("author_id") or get_remote_address())
def ingest_analyzer():
    author_id = session.get("author_id")
    data = request.json or {}
    lines = data.get("lines", [])
    if not isinstance(lines, list):
        return jsonify(success=False, error="Lines must be a list"), 400
    if not lines:
        return jsonify(success=False, error="Lines cannot be empty"), 400
    if len(lines) > 20:
        return jsonify(success=False, error="Maximum 20 lines allowed per ingest request"), 400

    for idx, l in enumerate(lines):
        if not isinstance(l, str) or len(l) > 256:
            return jsonify(success=False, error=f"Line {idx+1} exceeds maximum length of 256 characters or is not a string"), 400

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("SELECT * FROM analyzer_profiles WHERE author_id = %s AND is_active = 1 LIMIT 1", (author_id,))
        active_profile = cur.fetchone()
        if not active_profile:
            # Auto-seed a standard active profile so analyzer ingestion works out-of-the-box
            default_pattern = r"(?:FAT|F)[:=\s]*(?P<fat>\d+\.?\d*).*?(?:SNF|S)[:=\s]*(?P<snf>\d+\.?\d*).*?(?:CLR|C)[:=\s]*(?P<clr>\d+\.?\d*)"
            cur.execute("""
                INSERT INTO analyzer_profiles 
                (author_id, name, baud_rate, data_bits, parity, stop_bits, flow_control, line_ending, line_pattern, is_active)
                VALUES (%s, 'Standard Milk Analyzer (Auto)', 9600, 8, 'none', 1, 'none', 'LF', %s, 1)
            """, (author_id, default_pattern))
            con.commit()
            cur.execute("SELECT * FROM analyzer_profiles WHERE author_id = %s AND is_active = 1 LIMIT 1", (author_id,))
            active_profile = cur.fetchone()

        try:
            compiled_regex = compile_analyzer_regex(active_profile["line_pattern"])
        except Exception as e:
            return jsonify(success=False, error=f"Corrupt active profile regex: {str(e)}"), 400

        cur.execute("""
            SELECT received_at, raw_line FROM analyzer_readings
            WHERE author_id = %s
            ORDER BY received_at DESC, id DESC
            LIMIT 1
        """, (author_id,))
        last_row = cur.fetchone()
        last_time = last_row["received_at"] if last_row else None
        last_raw = last_row["raw_line"] if last_row else None

        stored_readings = []
        now = datetime.now()

        for line_item in lines:
            clean_line = line_item.strip("\r\n")
            m = compiled_regex.search(clean_line)
            if not m:
                # Skip lines that do not match
                continue

            raw_dict = m.groupdict()
            parsed = {}
            out_of_range_reasons = []

            for k, v in raw_dict.items():
                if v is not None:
                    try:
                        fval = float(v)
                        parsed[k] = fval
                        if k in ANALYZER_VALUE_RANGES:
                            min_val, max_val = ANALYZER_VALUE_RANGES[k]
                            if not (min_val <= fval <= max_val):
                                out_of_range_reasons.append(f"{k} value {fval} out of range ({min_val}-{max_val})")
                    except (ValueError, TypeError):
                        parsed[k] = v
                        out_of_range_reasons.append(f"{k} value '{v}' is not numeric")

            if out_of_range_reasons:
                reject_reason = "; ".join(out_of_range_reasons)[:120]
                cur.execute("""
                    INSERT INTO analyzer_readings
                    (author_id, profile_id, received_at, raw_line, parsed, status, reject_reason)
                    VALUES (%s, %s, %s, %s, %s, 'REJECTED', %s)
                """, (author_id, active_profile["id"], now, clean_line, json.dumps(parsed), reject_reason))
                new_id = cur.lastrowid
                stored_readings.append({
                    "id": new_id,
                    "status": "REJECTED",
                    "reject_reason": reject_reason,
                    "raw_line": clean_line,
                    "parsed": parsed
                })
                last_time = now
                last_raw = clean_line
            else:
                # Check duplicate within 3 seconds
                if last_raw == clean_line and last_time is not None:
                    diff_sec = (now - last_time).total_seconds()
                    if 0 <= diff_sec < 3.0:
                        # Ignore duplicate line within 3 seconds!
                        continue

                cur.execute("""
                    INSERT INTO analyzer_readings
                    (author_id, profile_id, received_at, raw_line, parsed, status)
                    VALUES (%s, %s, %s, %s, %s, 'PENDING')
                """, (author_id, active_profile["id"], now, clean_line, json.dumps(parsed)))
                new_id = cur.lastrowid
                stored_readings.append({
                    "id": new_id,
                    "status": "PENDING",
                    "raw_line": clean_line,
                    "parsed": parsed
                })
                last_time = now
                last_raw = clean_line

        con.commit()
        return jsonify(success=True, readings=stored_readings)
    except Exception as e:
        con.rollback()
        app.logger.error("Error during analyzer ingest: %s", e)
        return jsonify(success=False, error="Internal server error during ingest"), 500
    finally:
        cur.close()
        con.close()


@app.route("/api/admin/analyzer/latest", methods=["GET"])
@role_required("admin")
def get_latest_analyzer_reading():
    author_id = session.get("author_id")
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        now = datetime.now()
        cutoff = now - timedelta(seconds=ANALYZER_READING_TTL_SECONDS)

        # Mark older PENDING rows EXPIRED lazily
        cur.execute("""
            UPDATE analyzer_readings
            SET status = 'EXPIRED'
            WHERE author_id = %s AND status = 'PENDING' AND received_at < %s
        """, (author_id, cutoff))
        con.commit()

        # Query newest PENDING reading received within TTL
        cur.execute("""
            SELECT id, profile_id, received_at, raw_line, parsed, status
            FROM analyzer_readings
            WHERE author_id = %s AND status = 'PENDING' AND received_at >= %s
            ORDER BY received_at DESC, id DESC
            LIMIT 1
        """, (author_id, cutoff))
        reading = cur.fetchone()

        if not reading:
            cur.execute("SELECT id, name, baud_rate, is_active FROM analyzer_profiles WHERE author_id = %s AND is_active = 1 LIMIT 1", (author_id,))
            active_prof = cur.fetchone()
            return jsonify(success=True, reading=None, active_profile=active_prof)

        sec_ago = round((now - reading["received_at"]).total_seconds(), 1)
        parsed_data = json.loads(reading["parsed"]) if isinstance(reading["parsed"], str) else (reading["parsed"] or {})

        cur.execute("SELECT id, name, baud_rate FROM analyzer_profiles WHERE id = %s", (reading["profile_id"],))
        prof_info = cur.fetchone()

        return jsonify(
            success=True,
            reading={
                "id": reading["id"],
                "profile_id": reading["profile_id"],
                "profile_name": prof_info["name"] if prof_info else "Milk Analyzer",
                "received_at": reading["received_at"].strftime("%Y-%m-%d %H:%M:%S.%f")[:-3],
                "raw_line": reading["raw_line"],
                "parsed": parsed_data,
                "seconds_ago": sec_ago,
                "ttl": ANALYZER_READING_TTL_SECONDS
            },
            active_profile=prof_info
        )
    finally:
        cur.close()
        con.close()


@app.route("/api/admin/analyzer/simulate", methods=["POST"])
@role_required("admin")
def simulate_analyzer_reading():
    author_id = session.get("author_id")
    data = request.json or {}
    fat = clean_float(data.get("fat", 4.2))
    snf = clean_float(data.get("snf", 8.5))
    clr = clean_float(data.get("clr", 28.0))
    water = clean_float(data.get("added_water", 0.0))
    
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("SELECT id, name FROM analyzer_profiles WHERE author_id = %s AND is_active = 1 LIMIT 1", (author_id,))
        profile = cur.fetchone()
        if not profile:
            default_pattern = r"(?:FAT|F)[:=\s]*(?P<fat>\d+\.?\d*).*?(?:SNF|S)[:=\s]*(?P<snf>\d+\.?\d*).*?(?:CLR|C)[:=\s]*(?P<clr>\d+\.?\d*)"
            cur.execute("""
                INSERT INTO analyzer_profiles 
                (author_id, name, baud_rate, data_bits, parity, stop_bits, flow_control, line_ending, line_pattern, is_active)
                VALUES (%s, 'Standard Milk Analyzer (Auto)', 9600, 8, 'none', 1, 'none', 'LF', %s, 1)
            """, (author_id, default_pattern))
            con.commit()
            profile_id = cur.lastrowid
            profile_name = "Standard Milk Analyzer (Auto)"
        else:
            profile_id = profile["id"]
            profile_name = profile["name"]
        
        parsed = {
            "fat": fat,
            "snf": snf,
            "clr": clr,
            "added_water": water
        }
        raw_line = f"FAT:{fat:.2f} SNF:{snf:.2f} CLR:{clr:.1f} WATER:{water:.1f}%"
        now = datetime.now()
        cur.execute("""
            INSERT INTO analyzer_readings
            (author_id, profile_id, received_at, raw_line, parsed, status)
            VALUES (%s, %s, %s, %s, %s, 'PENDING')
        """, (author_id, profile_id, now, raw_line, json.dumps(parsed)))
        new_id = cur.lastrowid
        con.commit()
        return jsonify(
            success=True, 
            message="Hardware simulation reading captured",
            reading_id=new_id,
            reading={
                "id": new_id,
                "profile_id": profile_id,
                "profile_name": profile_name,
                "received_at": now.strftime("%Y-%m-%d %H:%M:%S"),
                "raw_line": raw_line,
                "parsed": parsed,
                "seconds_ago": 0,
                "ttl": ANALYZER_READING_TTL_SECONDS
            }
        )
    finally:
        cur.close()
        con.close()


@app.route("/api/admin/analyzer/settings", methods=["GET", "POST"])
@role_required("admin")
def analyzer_settings():
    author_id = session.get("author_id")
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        if request.method == "POST":
            req_setting = bool((request.json or {}).get("analyzer_required", False))
            cur.execute("UPDATE authors SET analyzer_required = %s WHERE author_id = %s", (1 if req_setting else 0, author_id))
            con.commit()
            return jsonify(success=True, analyzer_required=req_setting)
        else:
            cur.execute("SELECT analyzer_required FROM authors WHERE author_id = %s", (author_id,))
            row = cur.fetchone()
            val = bool(row["analyzer_required"]) if row and row.get("analyzer_required") else False
            return jsonify(success=True, analyzer_required=val)
    finally:
        cur.close()
        con.close()


@app.route("/api/admin/analyzer/profiles/<int:profile_id>", methods=["DELETE"])
@role_required("admin")
def delete_analyzer_profile(profile_id):
    author_id = session.get("author_id")
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("SELECT id, is_active FROM analyzer_profiles WHERE id = %s AND author_id = %s", (profile_id, author_id))
        prof = cur.fetchone()
        if not prof:
            return jsonify(success=False, error="Analyzer profile not found"), 404
        cur.execute("DELETE FROM analyzer_profiles WHERE id = %s AND author_id = %s", (profile_id, author_id))
        con.commit()
        return jsonify(success=True, message="Profile deleted successfully")
    finally:
        cur.close()
        con.close()


@app.route("/api/admin/analyzer/seed-profile", methods=["POST"])
@role_required("admin")
def seed_analyzer_profile():
    author_id = session.get("author_id")
    data = request.json or {}
    preset_key = str(data.get("preset", "universal")).lower()
    
    presets = {
        "universal": {
            "name": "Standard Universal Milk Analyzer (8N1)",
            "baud_rate": 9600,
            "data_bits": 8,
            "parity": "none",
            "stop_bits": 1,
            "flow_control": "none",
            "line_ending": "LF",
            "line_pattern": r"(?:FAT|F)[:=\s]*(?P<fat>\d+\.?\d*).*?(?:SNF|S)[:=\s]*(?P<snf>\d+\.?\d*).*?(?:CLR|C)[:=\s]*(?P<clr>\d+\.?\d*)"
        },
        "lactoscan": {
            "name": "Lactoscan MCC / SA Series",
            "baud_rate": 9600,
            "data_bits": 8,
            "parity": "none",
            "stop_bits": 1,
            "flow_control": "none",
            "line_ending": "LF",
            "line_pattern": r"FAT:\s*(?P<fat>\d+\.\d+)\s+SNF:\s*(?P<snf>\d+\.\d+)\s+CLR:\s*(?P<clr>\d+\.\d+)"
        },
        "ekomilk": {
            "name": "Ekomilk / Ekomilk Ultra",
            "baud_rate": 9600,
            "data_bits": 8,
            "parity": "none",
            "stop_bits": 1,
            "flow_control": "none",
            "line_ending": "LF",
            "line_pattern": r"(?:F|FAT)[:=\s]*(?P<fat>\d+\.?\d*)\s+(?:S|SNF)[:=\s]*(?P<snf>\d+\.?\d*)\s+(?:C|CLR)[:=\s]*(?P<clr>\d+\.?\d*)"
        },
        "essae": {
            "name": "Essae Teraoka Milk Analyzer",
            "baud_rate": 9600,
            "data_bits": 8,
            "parity": "none",
            "stop_bits": 1,
            "flow_control": "none",
            "line_ending": "CRLF",
            "line_pattern": r"F=(?P<fat>\d+\.?\d*)\s+S=(?P<snf>\d+\.?\d*)\s+C=(?P<clr>\d+\.?\d*)"
        },
        "milkotester": {
            "name": "Milkotester Master Series",
            "baud_rate": 9600,
            "data_bits": 8,
            "parity": "none",
            "stop_bits": 1,
            "flow_control": "none",
            "line_ending": "LF",
            "line_pattern": r"(?P<fat>\d+\.\d+)\s+(?P<snf>\d+\.\d+)\s+(?P<clr>\d+\.\d+)"
        }
    }
    
    selected = presets.get(preset_key, presets["universal"])
    
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("UPDATE analyzer_profiles SET is_active = 0 WHERE author_id = %s", (author_id,))
        cur.execute("""
            INSERT INTO analyzer_profiles
            (author_id, name, baud_rate, data_bits, parity, stop_bits, flow_control, line_ending, line_pattern, is_active)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 1)
        """, (
            author_id,
            selected["name"],
            selected["baud_rate"],
            selected["data_bits"],
            selected["parity"],
            selected["stop_bits"],
            selected["flow_control"],
            selected["line_ending"],
            selected["line_pattern"]
        ))
        new_id = cur.lastrowid
        con.commit()
        return jsonify(
            success=True,
            message=f"Initialized and activated profile: {selected['name']}",
            profile_id=new_id,
            profile={**selected, "id": new_id, "is_active": 1}
        ), 201
    finally:
        cur.close()
        con.close()


@app.route("/api/admin/hardware/status", methods=["GET"])
@role_required("admin")
def get_hardware_status():
    author_id = session.get("author_id")
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        now = datetime.now()
        
        # 1. Author and Center Information
        cur.execute("SELECT author_name, milk_center_name, analyzer_required, phone FROM authors WHERE author_id=%s", (author_id,))
        author_row = cur.fetchone() or {}
        analyzer_required = bool(author_row.get("analyzer_required", 0))
        
        # 2. Analyzer profiles
        cur.execute("""
            SELECT id, name, baud_rate, data_bits, parity, stop_bits, flow_control, line_ending, line_pattern, is_active, created_at
            FROM analyzer_profiles
            WHERE author_id = %s
            ORDER BY is_active DESC, id DESC
        """, (author_id,))
        profiles = cur.fetchall()
        for p in profiles:
            if p.get("created_at"):
                p["created_at"] = p["created_at"].strftime("%Y-%m-%d %H:%M:%S")
                
        active_profile = next((p for p in profiles if p["is_active"] == 1), None)
        
        # 3. Latest Telemetry Reading
        cur.execute("""
            SELECT id, profile_id, received_at, raw_line, parsed, status, reject_reason
            FROM analyzer_readings
            WHERE author_id = %s
            ORDER BY received_at DESC, id DESC
            LIMIT 1
        """, (author_id,))
        latest_reading_row = cur.fetchone()
        
        latest_reading = None
        seconds_ago = None
        is_fresh = False
        if latest_reading_row:
            sec = round((now - latest_reading_row["received_at"]).total_seconds(), 1)
            seconds_ago = sec
            is_fresh = (sec <= ANALYZER_READING_TTL_SECONDS)
            parsed_data = json.loads(latest_reading_row["parsed"]) if isinstance(latest_reading_row["parsed"], str) else (latest_reading_row["parsed"] or {})
            latest_reading = {
                "id": latest_reading_row["id"],
                "received_at": latest_reading_row["received_at"].strftime("%Y-%m-%d %H:%M:%S"),
                "seconds_ago": seconds_ago,
                "is_fresh": is_fresh,
                "status": latest_reading_row["status"],
                "reject_reason": latest_reading_row["reject_reason"],
                "raw_line": latest_reading_row["raw_line"],
                "parsed": parsed_data
            }
            
        # Today reading statistics
        cur.execute("""
            SELECT 
                COUNT(*) as total_today,
                SUM(CASE WHEN status = 'PENDING' THEN 1 ELSE 0 END) as pending_today,
                SUM(CASE WHEN status = 'USED' THEN 1 ELSE 0 END) as used_today,
                SUM(CASE WHEN status = 'REJECTED' THEN 1 ELSE 0 END) as rejected_today
            FROM analyzer_readings
            WHERE author_id = %s AND DATE(received_at) = CURDATE()
        """, (author_id,))
        readings_stats = cur.fetchone() or {"total_today": 0, "pending_today": 0, "used_today": 0, "rejected_today": 0}
        for k in readings_stats:
            readings_stats[k] = int(readings_stats[k] or 0)
            
        # 4. RFID Member mapping metrics
        cur.execute("""
            SELECT 
                COUNT(*) as total_farmers,
                SUM(CASE WHEN rfid_tag IS NOT NULL AND TRIM(rfid_tag) != '' THEN 1 ELSE 0 END) as rfid_mapped
            FROM users
            WHERE author_id = %s
        """, (author_id,))
        rfid_stats = cur.fetchone() or {"total_farmers": 0, "rfid_mapped": 0}
        rfid_stats["total_farmers"] = int(rfid_stats["total_farmers"] or 0)
        rfid_stats["rfid_mapped"] = int(rfid_stats["rfid_mapped"] or 0)
        
        # 5. Diagnostic Engine — pinpoint exact problems and actionable solutions
        diagnostics = []
        
        # Analyzer Profile Diagnostic
        if not active_profile:
            diagnostics.append({
                "device": "analyzer",
                "device_name": "Ultrasonic Milk Analyzer",
                "component": "Active Machine Profile",
                "severity": "error",
                "title": "No Active Analyzer Profile Configured",
                "problem": "Milk Hub has no active profile configured to parse incoming RS-232 telemetry.",
                "root_cause": "No profile has been created or marked active for your milk collection centre.",
                "resolution": "Select your machine model below (Lactoscan, Ekomilk, Essae, or Universal) and click 'Activate Preset', or create a custom profile matching your manual.",
                "quick_action": "seed_profile"
            })
        else:
            valid, err_msg, regex = validate_analyzer_pattern(active_profile["line_pattern"])
            if not valid:
                diagnostics.append({
                    "device": "analyzer",
                    "device_name": "Ultrasonic Milk Analyzer",
                    "component": "Regex Parser",
                    "severity": "error",
                    "title": "Active Profile Regex Invalid",
                    "problem": f"Profile regex syntax error: {err_msg}",
                    "root_cause": "The line pattern regular expression cannot compile or is corrupted.",
                    "resolution": "Edit the profile and ensure it uses valid Python regular expression syntax.",
                    "quick_action": "edit_profile"
                })
            else:
                groups = set(regex.groupindex.keys()) if regex else set()
                missing = {"fat", "snf"} - groups
                if missing:
                    diagnostics.append({
                        "device": "analyzer",
                        "device_name": "Ultrasonic Milk Analyzer",
                        "component": "Regex Capture Groups",
                        "severity": "warning",
                        "title": f"Missing Recommended Capture Groups: {', '.join(missing)}",
                        "problem": f"Profile regex does not extract: {', '.join(missing)}.",
                        "root_cause": "The regex is missing named groups like (?P<fat>...) or (?P<snf>...).",
                        "resolution": "Add (?P<fat>...) and (?P<snf>...) named groups to parse fat and snf automatically.",
                        "quick_action": "edit_profile"
                    })
                    
        # Analyzer Serial Telemetry Stream Diagnostic
        if latest_reading is None:
            diagnostics.append({
                "device": "analyzer",
                "device_name": "Ultrasonic Milk Analyzer",
                "component": "Serial Stream Telemetry",
                "severity": "warning",
                "title": "No Analyzer Telemetry Received Yet",
                "problem": "Milk Hub has not received any serial data packets at /api/admin/analyzer/ingest.",
                "root_cause": "The USB-to-RS232 adapter is unplugged, the COM port is not connected in the browser, or the local Python bridge script is not running.",
                "resolution": "In Chrome/Edge click 'Connect COM Port' to connect via Web Serial API, OR run 'python scripts/serial_bridge.py --port COM3'.",
                "quick_action": "connect_serial"
            })
        elif not latest_reading["is_fresh"]:
            if seconds_ago > 3600:
                time_desc = f"{round(seconds_ago / 3600, 1)} hours ago"
            elif seconds_ago > 60:
                time_desc = f"{round(seconds_ago / 60, 1)} minutes ago"
            else:
                time_desc = f"{seconds_ago}s ago"
            diagnostics.append({
                "device": "analyzer",
                "device_name": "Ultrasonic Milk Analyzer",
                "component": "Serial Stream Telemetry",
                "severity": "info",
                "title": "Analyzer Idle / Waiting for Next Milk Sample",
                "problem": f"Last test reading was received {time_desc} (readings stay fresh for {ANALYZER_READING_TTL_SECONDS}s).",
                "root_cause": "Machine is idle between test runs or collection session has not started.",
                "resolution": "Run a test on the analyzer to stream fresh reading, or click 'Simulate Test Reading' to verify auto-fill.",
                "quick_action": "simulate_reading"
            })
            
        # RFID Can Tag Coverage Diagnostic
        if rfid_stats["total_farmers"] > 0 and rfid_stats["rfid_mapped"] == 0:
            diagnostics.append({
                "device": "rfid",
                "device_name": "RFID Can Tag Scanner",
                "component": "Database Mapping",
                "severity": "info",
                "title": "No Farmers Have RFID Can Tags Registered",
                "problem": f"You have {rfid_stats['total_farmers']} farmers registered, but none have an RFID tag mapped.",
                "root_cause": "RFID card numbers have not been entered into farmer profiles yet.",
                "resolution": "Use the RFID scanner test tool below to read can tag IDs, then link them in Member Directory.",
                "quick_action": "test_rfid"
            })
            
        # Health Counters
        error_count = sum(1 for d in diagnostics if d["severity"] == "error")
        warning_count = sum(1 for d in diagnostics if d["severity"] == "warning")
        info_count = sum(1 for d in diagnostics if d["severity"] == "info")
        
        overall_health = "Action Required" if error_count > 0 else "Warnings" if warning_count > 0 else "Operational"
        
        return jsonify(
            success=True,
            server_time=now.strftime("%Y-%m-%d %H:%M:%S"),
            analyzer={
                "active_profile": active_profile,
                "profiles_count": len(profiles),
                "profiles": profiles,
                "latest_reading": latest_reading,
                "readings_stats": readings_stats,
                "ttl_seconds": ANALYZER_READING_TTL_SECONDS,
                "analyzer_required": analyzer_required
            },
            scale={
                "status": "Ready",
                "mode": "RS-232 / USB Serial (F2 Auto-Capture)",
                "supported_bauds": [9600, 2400, 4800, 1200],
                "protocols": ["Continuous ASCII", "Toledo", "Essae", "Avery Weight-on-Demand"]
            },
            printer={
                "status": "Ready",
                "paper_size": "3-inch (80mm) / 58mm Thermal POS",
                "endpoint": "/download_receipt/<record_id>",
                "test_endpoint": "/download_receipt/test"
            },
            rfid={
                "status": "Ready",
                "mode": "USB HID Keyboard Wedge (Plug & Play)",
                "lookup_endpoint": "/get_user_by_rfid",
                "stats": rfid_stats
            },
            scanner={
                "status": "Ready",
                "mode": "USB Barcode Scanner (HID) / HTML5 Webcam",
                "camera_support": True
            },
            diagnostics=diagnostics,
            health_summary={
                "status": overall_health,
                "error_count": error_count,
                "warning_count": warning_count,
                "info_count": info_count,
                "total_devices": 5,
                "ready_devices": 5 if error_count == 0 else (4 if error_count == 1 else 3)
            }
        )
    finally:
        cur.close()
        con.close()


BLOCKED_STATIC_EXTENSIONS = {
    ".py", ".sql", ".db", ".env", ".bak", ".log", ".sh",
    ".yml", ".yaml", ".ini", ".conf", ".sqlite", ".sqlite3"
}

@app.route("/<path:filename>")
def serve_frontend_file(filename):
    base = os.path.basename(filename)
    _, ext = os.path.splitext(filename)
    if (
        ".." in filename
        or base.startswith(".")
        or ext.lower() in BLOCKED_STATIC_EXTENSIONS
        or (ext.lower() == ".txt" and "schema" in base.lower())
        or "schema" in base.lower()
    ):
        return jsonify(error="Forbidden"), 403

    for f_dir in [
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend")),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "frontend")),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "static"))
    ]:
        file_path = os.path.join(f_dir, filename)
        if os.path.exists(file_path) and os.path.isfile(file_path):
            resp = send_from_directory(f_dir, filename)
            if ext.lower() in ['.js', '.css', '.html']:
                resp.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
                resp.headers['Pragma'] = 'no-cache'
                resp.headers['Expires'] = '0'
            return resp
    return jsonify(error="Resource not found", path=filename), 404


# ============================================================
# DPDP ACT 2023 PRIVACY ENDPOINTS (CONSENT, EXPORT, ERASURE)
# ============================================================
def _ensure_dpdp_tables(cur):
    cur.execute("""
        CREATE TABLE IF NOT EXISTS dpdp_consents (
            id INT AUTO_INCREMENT PRIMARY KEY,
            role VARCHAR(20) NOT NULL,
            author_id VARCHAR(64) NOT NULL,
            user_id VARCHAR(64) NULL,
            notice_version VARCHAR(32) NOT NULL,
            consented TINYINT(1) NOT NULL DEFAULT 1,
            ip VARCHAR(64) NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS dpdp_erasure_requests (
            id INT AUTO_INCREMENT PRIMARY KEY,
            role VARCHAR(20) NOT NULL,
            author_id VARCHAR(64) NOT NULL,
            user_id VARCHAR(64) NULL,
            reason VARCHAR(255) NULL,
            status VARCHAR(32) NOT NULL DEFAULT 'PENDING',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

@app.route("/api/privacy/consent", methods=["GET", "POST"])
@login_required
def api_privacy_consent():
    role = str(session.get("role") or "").lower()
    author_id = session.get("author_id")
    user_id = session.get("user_id")

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        _ensure_dpdp_tables(cur)
        if request.method == "GET":
            if role in ("admin", "author"):
                cur.execute(
                    "SELECT notice_version, consented, created_at FROM dpdp_consents WHERE role='admin' AND author_id=%s ORDER BY id DESC LIMIT 1",
                    (author_id,)
                )
            else:
                cur.execute(
                    "SELECT notice_version, consented, created_at FROM dpdp_consents WHERE role='farmer' AND author_id=%s AND user_id=%s ORDER BY id DESC LIMIT 1",
                    (author_id, user_id)
                )
            row = cur.fetchone()
            return jsonify(success=True, consent=row)

        data = request.get_json(silent=True) or {}
        notice_version = clean_str(data.get("notice_version") or "v1.0")[:32]
        consented = 1 if data.get("consented", True) else 0
        norm_role = "admin" if role in ("admin", "author") else "farmer"
        ip = get_remote_address()

        cur.execute("""
            INSERT INTO dpdp_consents (role, author_id, user_id, notice_version, consented, ip)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (norm_role, author_id, None if norm_role == "admin" else user_id, notice_version, consented, ip))
        con.commit()
        security_event("dpdp_consent_recorded", role=norm_role, author_id=author_id, user_id=user_id, notice_version=notice_version, consented=bool(consented))
        return jsonify(success=True, message="Privacy consent preference recorded", notice_version=notice_version, consented=bool(consented))
    finally:
        cur.close()
        con.close()

@app.route("/api/privacy/export", methods=["GET"])
@login_required
def api_privacy_export():
    role = str(session.get("role") or "").lower()
    author_id = session.get("author_id")
    user_id = session.get("user_id")

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        _ensure_dpdp_tables(cur)
        export_payload = {"exported_at": datetime.utcnow().isoformat() + "Z", "role": role}
        if role in ("admin", "author"):
            cur.execute("SELECT author_id, author_name, milk_center_name, email, phone FROM authors WHERE author_id=%s", (author_id,))
            export_payload["profile"] = cur.fetchone()
            cur.execute("SELECT notice_version, consented, created_at FROM dpdp_consents WHERE role='admin' AND author_id=%s ORDER BY id DESC", (author_id,))
            export_payload["consents"] = cur.fetchall()
        else:
            cur.execute("SELECT user_id, user_name, phone, aadhar_last4, bank_name, ifsc_code FROM users WHERE author_id=%s AND user_id=%s", (author_id, user_id))
            export_payload["profile"] = cur.fetchone()
            cur.execute("SELECT notice_version, consented, created_at FROM dpdp_consents WHERE role='farmer' AND author_id=%s AND user_id=%s ORDER BY id DESC", (author_id, user_id))
            export_payload["consents"] = cur.fetchall()

        security_event("dpdp_data_exported", role=role, author_id=author_id, user_id=user_id)
        return jsonify(success=True, data=export_payload)
    finally:
        cur.close()
        con.close()

@app.route("/api/privacy/erasure-request", methods=["POST"])
@login_required
@limiter.limit("3 per hour")
def api_privacy_erasure_request():
    role = str(session.get("role") or "").lower()
    author_id = session.get("author_id")
    user_id = session.get("user_id")
    data = request.get_json(silent=True) or {}
    reason = clean_str(data.get("reason") or "")[:255]
    norm_role = "admin" if role in ("admin", "author") else "farmer"

    con = get_db()
    cur = con.cursor()
    try:
        _ensure_dpdp_tables(cur)
        cur.execute("""
            INSERT INTO dpdp_erasure_requests (role, author_id, user_id, reason, status)
            VALUES (%s, %s, %s, %s, 'PENDING')
        """, (norm_role, author_id, None if norm_role == "admin" else user_id, reason or None))
        con.commit()
        req_id = cur.lastrowid
        security_event("dpdp_erasure_requested", role=norm_role, author_id=author_id, user_id=user_id, request_id=req_id)
        return jsonify(
            success=True,
            request_id=req_id,
            status="PENDING",
            message="Your data erasure request has been recorded. Non-statutory PII will be anonymized; legally required financial records are retained per applicable law."
        ), 202
    finally:
        cur.close()
        con.close()


# ============================================================
# OPERATIONAL SHIFT OVERVIEW & SHIFT CLOSE FOR HOME & AMCU
# ============================================================
@app.route("/api/admin/shift_overview", methods=["GET"])
@login_required
def api_admin_shift_overview():
    aid, err = get_admin_tenant_id()
    if err:
        return err
    author_id = aid

    req_date = request.args.get("date")
    req_shift = request.args.get("shift")

    import datetime as dtm
    now = dtm.datetime.now()
    if not req_date:
        req_date = now.strftime("%Y-%m-%d")
    if not req_shift:
        req_shift = "PM" if now.hour >= 13 else "AM"
    req_shift = req_shift.upper()
    if req_shift not in ("AM", "PM"):
        req_shift = "PM" if now.hour >= 13 else "AM"

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        # Real total registered farmers (zero if empty — never fabricated)
        cur.execute("SELECT COUNT(*) AS total_farmers FROM users WHERE author_id=%s", (author_id,))
        total_registered = int((cur.fetchone() or {}).get("total_farmers") or 0)

        # Helper for querying real shift metrics
        def fetch_shift_stats(date_str, shift_code):
            cur.execute("""
                SELECT
                    COUNT(*) AS entry_count,
                    COUNT(DISTINCT user_id) AS unique_members,
                    COALESCE(SUM(quantity), 0) AS total_qty,
                    COALESCE(SUM(total_amount), 0) AS total_amt,
                    COALESCE(AVG(fat), 0) AS avg_fat,
                    COALESCE(AVG(snf), 0) AS avg_snf,
                    COALESCE(AVG(clr), 0) AS avg_clr
                FROM milk_records
                WHERE author_id=%s AND DATE(date)=%s AND UPPER(shift)=%s
            """, (author_id, date_str, shift_code))
            row = cur.fetchone() or {}
            qty = float(Decimal(str(row.get("total_qty") or "0.00")))
            amt = float(Decimal(str(row.get("total_amt") or "0.00")))
            entries = int(row.get("entry_count") or 0)
            uniq = int(row.get("unique_members") or 0)
            return {
                "shift": shift_code,
                "label": "Morning Shift" if shift_code == "AM" else "Evening Shift",
                "entry_count": entries,
                "unique_members": uniq,
                "total_quantity": round(qty, 2),
                "total_amount": round(amt, 2),
                "avg_fat": round(float(Decimal(str(row.get("avg_fat") or "0.00"))), 2) if entries > 0 else 0.0,
                "avg_snf": round(float(Decimal(str(row.get("avg_snf") or "0.00"))), 2) if entries > 0 else 0.0,
                "avg_clr": round(float(Decimal(str(row.get("avg_clr") or "0.00"))), 1) if entries > 0 else 0.0,
                "avg_rate": round(amt / qty, 2) if qty > 0 else 0.0,
            }

        morning_summary = fetch_shift_stats(req_date, "AM")
        evening_summary = fetch_shift_stats(req_date, "PM")
        stat = morning_summary if req_shift == "AM" else evening_summary

        # Combined today metrics with DISTINCT member count across AM & PM
        cur.execute("""
            SELECT
                COUNT(*) AS entry_count,
                COUNT(DISTINCT user_id) AS unique_members,
                COALESCE(SUM(quantity), 0) AS total_qty,
                COALESCE(SUM(total_amount), 0) AS total_amt
            FROM milk_records
            WHERE author_id=%s AND DATE(date)=%s
        """, (author_id, req_date))
        today_row = cur.fetchone() or {}
        today_qty = round(float(Decimal(str(today_row.get("total_qty") or "0.00"))), 2)
        today_amt = round(float(Decimal(str(today_row.get("total_amt") or "0.00"))), 2)
        today_entries = int(today_row.get("entry_count") or 0)
        unique_members_today = int(today_row.get("unique_members") or 0)

        # Real 7-day trend (zero-filled for empty days, never mocked)
        try:
            anchor_date = dtm.datetime.strptime(req_date, "%Y-%m-%d").date()
        except ValueError:
            anchor_date = now.date()
        start_trend = anchor_date - dtm.timedelta(days=6)
        cur.execute("""
            SELECT
                DATE(date) AS rec_date,
                COALESCE(SUM(quantity), 0) AS total_qty,
                COALESCE(SUM(total_amount), 0) AS total_amt,
                COUNT(*) AS entry_count,
                COUNT(DISTINCT user_id) AS unique_members
            FROM milk_records
            WHERE author_id=%s AND DATE(date) BETWEEN %s AND %s
            GROUP BY DATE(date)
            ORDER BY DATE(date) ASC
        """, (author_id, start_trend.isoformat(), anchor_date.isoformat()))
        trend_map = {}
        for r in cur.fetchall():
            k = r["rec_date"].isoformat() if hasattr(r["rec_date"], "isoformat") else str(r["rec_date"])
            trend_map[k] = r
        daily_trend = []
        for i in range(7):
            d = start_trend + dtm.timedelta(days=i)
            key = d.isoformat()
            r = trend_map.get(key)
            daily_trend.append({
                "date": key,
                "label": d.strftime("%d %b"),
                "day": d.strftime("%a"),
                "total_quantity": round(float(Decimal(str(r["total_qty"]))), 2) if r else 0.0,
                "total_amount": round(float(Decimal(str(r["total_amt"]))), 2) if r else 0.0,
                "entry_count": int(r["entry_count"]) if r else 0,
                "unique_members": int(r["unique_members"]) if r else 0,
            })

        # Real recent entries (last 8)
        cur.execute("""
            SELECT id, user_id, user_name, date, shift, milk_type, quantity, fat, snf, per_litre, total_amount, payment_status
            FROM milk_records
            WHERE author_id=%s
            ORDER BY date DESC, id DESC
            LIMIT 8
        """, (author_id,))
        recent_entries = []
        for r in cur.fetchall():
            recent_entries.append({
                "id": r.get("id"),
                "user_id": r.get("user_id") or "",
                "user_name": r.get("user_name") or r.get("user_id") or "",
                "date": r["date"].isoformat() if hasattr(r.get("date"), "isoformat") else str(r.get("date") or ""),
                "shift": (r.get("shift") or "").upper(),
                "milk_type": r.get("milk_type") or "Cow",
                "quantity": round(float(Decimal(str(r.get("quantity") or "0"))), 2),
                "fat": round(float(Decimal(str(r.get("fat") or "0"))), 2),
                "snf": round(float(Decimal(str(r.get("snf") or "0"))), 2),
                "per_litre": round(float(Decimal(str(r.get("per_litre") or "0"))), 2),
                "total_amount": round(float(Decimal(str(r.get("total_amount") or "0"))), 2),
                "payment_status": r.get("payment_status") or "Unpaid",
            })

        # Pending feed orders count (real)
        pending_feed_orders = 0
        try:
            cur.execute("SELECT COUNT(*) AS cnt FROM farmer_requests WHERE author_id=%s AND status='PENDING'", (author_id,))
            pending_feed_orders = int((cur.fetchone() or {}).get("cnt") or 0)
        except Exception:
            pending_feed_orders = 0

        # Open disputes count (real)
        open_disputes = 0
        try:
            cur.execute("SELECT COUNT(*) AS cnt FROM disputes WHERE author_id=%s AND LOWER(status) IN ('open','pending')", (author_id,))
            open_disputes = int((cur.fetchone() or {}).get("cnt") or 0)
        except Exception:
            open_disputes = 0

        # Center metadata (real)
        cur.execute("SELECT author_name, milk_center_name FROM authors WHERE author_id=%s", (author_id,))
        author_info = cur.fetchone() or {}
        center_title = author_info.get("milk_center_name") or author_info.get("author_name") or "Milk Centre"

        # Yesterday comparison (only when real yesterday data exists)
        y_date = (anchor_date - dtm.timedelta(days=1)).isoformat()
        y_shift = fetch_shift_stats(y_date, req_shift)
        trend_vs_yesterday = ""
        if y_shift["total_quantity"] > 0 and stat["total_quantity"] > 0:
            pct = ((stat["total_quantity"] - y_shift["total_quantity"]) / y_shift["total_quantity"]) * 100
            sign = "+" if pct >= 0 else ""
            trend_vs_yesterday = f"{sign}{pct:.1f}% vs yesterday {req_shift.lower()}"

        density_grade = ""
        if stat["entry_count"] > 0:
            density_grade = "Good Grade" if stat["avg_clr"] >= 26 else "Standard Grade"

        return jsonify(
            success=True,
            date=req_date,
            shift=req_shift,
            shift_label=stat["label"],
            center_title=center_title,
            author_name=author_info.get("author_name") or "",
            total_quantity=stat["total_quantity"],
            estimated_amount=stat["total_amount"],
            avg_rate=stat["avg_rate"],
            entry_count=stat["entry_count"],
            pouring_farmers=stat["unique_members"],
            unique_members_today=unique_members_today,
            today_total_quantity=today_qty,
            today_total_amount=today_amt,
            today_entry_count=today_entries,
            total_registered_farmers=total_registered,
            avg_fat=stat["avg_fat"],
            avg_snf=stat["avg_snf"],
            avg_clr=stat["avg_clr"],
            density_grade=density_grade,
            trend_vs_yesterday=trend_vs_yesterday,
            morning_summary=morning_summary,
            evening_summary=evening_summary,
            daily_trend=daily_trend,
            recent_entries=recent_entries,
            pending_feed_orders=pending_feed_orders,
            open_disputes=open_disputes,
            has_data=(today_entries > 0 or len(recent_entries) > 0),
        )
    finally:
        cur.close()
        con.close()


@app.route("/api/admin/close_shift", methods=["POST"])
@login_required
def api_admin_close_shift():
    aid, err = get_admin_tenant_id()
    if err:
        return err
    return jsonify(
        success=False,
        supported=False,
        error="Shift closing is not yet enabled on the backend. Collection entries remain editable until persistent shift locking is configured."
    ), 501

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug_mode = os.environ.get("FLASK_DEBUG", "False").lower() in ["true", "1", "yes"]
    app.run(host="0.0.0.0", port=port, debug=debug_mode)

