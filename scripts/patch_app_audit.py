with open('backend/app.py', 'r', encoding='utf-8') as f:
    content = f.read()

target = """@app.route("/get_milk_record_audit/<record_id>", methods=["GET"])
@role_required("admin")
def get_milk_record_audit(record_id):
    aid, err = get_admin_tenant_id()
    if err:
        return err
    author_id = aid
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("SELECT id, source, override_reason FROM milk_records WHERE id=%s AND author_id=%s", (record_id, author_id))
        rec = cur.fetchone()
        if not rec:
            return jsonify(success=False, message="Milk record not found"), 404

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
            override_reason=rec.get("override_reason") if rec else None
        )
    except Exception as e:
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, message="Something went wrong"), 500"""

replacement = """@app.route("/get_milk_record_audit/<record_id>", methods=["GET"])
@login_required
def get_milk_record_audit(record_id):
    role = session.get("role")
    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        if role == "admin":
            aid, err = get_admin_tenant_id()
            if err:
                return err
            cur.execute("SELECT id, source, override_reason FROM milk_records WHERE id=%s AND author_id=%s", (record_id, aid))
        elif role == "user":
            user_id = session.get("user_id")
            author_id = session.get("author_id")
            cur.execute("SELECT id, source, override_reason FROM milk_records WHERE id=%s AND user_id=%s AND author_id=%s", (record_id, user_id, author_id))
        else:
            return jsonify(success=False, message="Unauthorized"), 403

        rec = cur.fetchone()
        if not rec:
            return jsonify(success=False, message="Milk record not found"), 404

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
            override_reason=rec.get("override_reason") if rec else None
        )
    except Exception as e:
        app.logger.error("Internal error: %s", str(e))
        return jsonify(success=False, message="Something went wrong"), 500"""

target_norm = target.replace('\r\n', '\n')
content_norm = content.replace('\r\n', '\n')
if target_norm in content_norm:
    new_content = content_norm.replace(target_norm, replacement.replace('\r\n', '\n'), 1)
    with open('backend/app.py', 'w', encoding='utf-8') as f:
        f.write(new_content)
    print('SUCCESS: Patched backend/app.py')
else:
    print('ERROR: Target not found')
