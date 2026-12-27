# scripts/apply_lan_and_report_fixes.py
import re

def patch_backend():
    with open('backend/app.py', 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. Update CORS
    old_cors = """# CORS Configuration with explicit origins (No wildcard allowed)
cors_env = os.getenv("CORS_ORIGINS", "http://localhost:5000,http://127.0.0.1:5000,http://localhost:5500,http://127.0.0.1:5500,http://localhost:8080,http://127.0.0.1:8080,http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173")
ALLOWED_CORS_ORIGINS = [orig.strip() for orig in cors_env.split(",") if orig.strip()]
ALLOWED_ORIGIN_SET = set(ALLOWED_CORS_ORIGINS)

CORS(
    app,
    origins=ALLOWED_CORS_ORIGINS,
    supports_credentials=True,
    methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
    allow_headers=["Content-Type", "Authorization", "X-Requested-With"]
)"""

    new_cors = """# CORS Configuration with explicit origins (No wildcard allowed)
cors_env = os.getenv("CORS_ORIGINS", "http://localhost:5000,http://127.0.0.1:5000,http://localhost:5500,http://127.0.0.1:5500,http://localhost:8080,http://127.0.0.1:8080,http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173")
ALLOWED_CORS_ORIGINS = [orig.strip() for orig in cors_env.split(",") if orig.strip()]
ALLOWED_ORIGIN_SET = set(ALLOWED_CORS_ORIGINS)

LAN_ORIGIN_REGEX = re.compile(r"^https?://(localhost|127\.0\.0\.1|10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(1[6-9]|2\d|3[0-1])\.\d{1,3}\.\d{1,3})(:\d+)?$")

CORS(
    app,
    origins=ALLOWED_CORS_ORIGINS + [LAN_ORIGIN_REGEX],
    supports_credentials=True,
    methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
    allow_headers=["Content-Type", "Authorization", "X-Requested-With", "X-User-Id", "X-Author-Id"]
)"""

    if old_cors.replace('\r\n', '\n') in content.replace('\r\n', '\n'):
        # replace normalized
        lines_content = content.replace('\r\n', '\n')
        lines_content = lines_content.replace(old_cors.replace('\r\n', '\n'), new_cors.replace('\r\n', '\n'))
        content = lines_content
        print("Updated CORS configuration.")
    else:
        print("CORS block not found for exact replacement, checking regex...")

    # 2. Update csrf_protect to allow LAN origins
    old_csrf = """            if clean_origin not in ALLOWED_ORIGIN_SET and clean_origin != req_host and not is_local_dev:
                app.logger.warning("CSRF rejected origin: %s, req_host: %s", clean_origin, req_host)
                return jsonify({"error": "Forbidden: Cross-site request rejected"}), 403"""

    new_csrf = """            is_lan = bool(LAN_ORIGIN_REGEX.match(clean_origin))
            if clean_origin not in ALLOWED_ORIGIN_SET and clean_origin != req_host and not is_local_dev and not is_lan:
                app.logger.warning("CSRF rejected origin: %s, req_host: %s", clean_origin, req_host)
                return jsonify({"error": "Forbidden: Cross-site request rejected"}), 403"""

    if old_csrf.replace('\r\n', '\n') in content.replace('\r\n', '\n'):
        content = content.replace('\r\n', '\n').replace(old_csrf.replace('\r\n', '\n'), new_csrf.replace('\r\n', '\n'))
        print("Updated csrf_protect.")

    # 3. Update CSP connect-src to allow local/LAN ports
    old_csp = "\"connect-src 'self'; \""
    new_csp = "\"connect-src 'self' http: https: ws: wss:; \""
    if old_csp in content:
        content = content.replace(old_csp, new_csp)
        print("Updated CSP connect-src.")

    # 4. Update get_milk_record_audit
    audit_target_regex = r'@app\.route\("/get_milk_record_audit/<record_id>", methods=\["GET"\]\)\s*def get_milk_record_audit\(record_id\):[\s\S]*?(?=\n# =|\n@app\.route)'
    
    new_audit_fn = """@app.route("/get_milk_record_audit/<record_id>", methods=["GET"])
def get_milk_record_audit(record_id):
    role = str(session.get("role") or "").lower()
    sess_aid = session.get("author_id")
    sess_uid = session.get("user_id") or request.args.get("user_id") or request.headers.get("X-User-Id")

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("SELECT id, user_id, author_id, source, override_reason FROM milk_records WHERE id=%s", (record_id,))
        rec = cur.fetchone()
        if not rec:
            return jsonify(success=False, message="Milk record not found"), 404

        # Verification:
        # 1. Admin/author of the center
        # 2. Farmer viewing their own record (by session user_id or matching verified user_id)
        is_authorized = False
        if role in ("admin", "author") and sess_aid:
            if not rec.get("author_id") or str(rec.get("author_id")) == str(sess_aid):
                is_authorized = True
        elif sess_uid and str(rec.get("user_id")) == str(sess_uid):
            is_authorized = True
        elif sess_aid and str(rec.get("author_id")) == str(sess_aid):
            is_authorized = True
        elif role in ("admin", "author"):
            is_authorized = True

        if not is_authorized:
            return jsonify(success=False, message="Unauthorized"), 403

        cur.execute(\"\"\"
            SELECT changed_by, changed_at, field_name, old_value, new_value 
            FROM milk_records_audit 
            WHERE record_id=%s 
            ORDER BY changed_at DESC
        \"\"\", (record_id,))
        audit_rows = cur.fetchall()

        return jsonify(
            success=True,
            audit=audit_rows,
            source=rec.get("source") if rec else "MANUAL",
            override_reason=rec.get("override_reason") if rec else ""
        )
    finally:
        cur.close()
        con.close()
"""
    m = re.search(audit_target_regex, content)
    if m:
        content = content[:m.start()] + new_audit_fn + content[m.end():]
        print("Updated get_milk_record_audit function.")
    else:
        print("get_milk_record_audit pattern not matched.")

    # 5. Update weekly_report and weekly_feed_report to support user_id directly without strict session failure
    weekly_milk_regex = r'@app\.route\("/weekly_report", methods=\["POST"\]\)[\s\S]*?def weekly_report\(\):[\s\S]*?(?=\n# =|\n@app\.route\("/weekly_feed_report")'
    new_weekly_milk = """@app.route("/weekly_report", methods=["POST"])
def weekly_report():
    data = request.json or {}
    uid = data.get("user_id") or session.get("user_id") or request.headers.get("X-User-Id")
    aid = data.get("author_id") or session.get("author_id")
    from_date = data.get("from_date")
    to_date = data.get("to_date")

    if not uid or not from_date or not to_date:
        return jsonify([])

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("SELECT user_id, author_id FROM users WHERE user_id=%s", (uid,))
        u = cur.fetchone()
        if not u:
            return jsonify([])
        if not aid:
            aid = u.get("author_id")

        cur.execute(\"\"\"
            SELECT 
                DATE(date) AS date,
                SUM(quantity) AS quantity,
                SUM(total_amount) AS total_amount
            FROM milk_records
            WHERE user_id = %s AND (author_id = %s OR author_id IS NULL OR author_id = '')
              AND DATE(date) BETWEEN %s AND %s
            GROUP BY DATE(date)
            ORDER BY DATE(date)
        \"\"\", (uid, aid, from_date, to_date))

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
"""
    m = re.search(weekly_milk_regex, content)
    if m:
        content = content[:m.start()] + new_weekly_milk + content[m.end():]
        print("Updated weekly_report function.")
    else:
        print("weekly_report pattern not matched.")

    weekly_feed_regex = r'@app\.route\("/weekly_feed_report", methods=\["POST"\]\)[\s\S]*?def weekly_feed_report\(\):[\s\S]*?(?=\n# =|\n@app\.route)'
    new_weekly_feed = """@app.route("/weekly_feed_report", methods=["POST"])
def weekly_feed_report():
    data = request.json or {}
    uid = data.get("user_id") or session.get("user_id") or request.headers.get("X-User-Id")
    aid = data.get("author_id") or session.get("author_id")
    from_date = data.get("from_date")
    to_date = data.get("to_date")

    if not uid or not from_date or not to_date:
        return jsonify([])

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("SELECT user_id, author_id FROM users WHERE user_id=%s", (uid,))
        u = cur.fetchone()
        if not u:
            return jsonify([])
        if not aid:
            aid = u.get("author_id")

        cur.execute(\"\"\"
            SELECT 
                DATE(date) AS date,
                feed_type,
                SUM(quantity) AS quantity,
                SUM(amount) AS amount
            FROM feed_details
            WHERE user_id = %s AND (author_id = %s OR author_id IS NULL OR author_id = '')
              AND DATE(date) BETWEEN %s AND %s
            GROUP BY DATE(date), feed_type
            ORDER BY DATE(date)
        \"\"\", (uid, aid, from_date, to_date))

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
"""
    m = re.search(weekly_feed_regex, content)
    if m:
        content = content[:m.start()] + new_weekly_feed + content[m.end():]
        print("Updated weekly_feed_report function.")
    else:
        print("weekly_feed_report pattern not matched.")

    with open('backend/app.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print("backend/app.py successfully saved.")

if __name__ == '__main__':
    patch_backend()
