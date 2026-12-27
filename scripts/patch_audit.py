# scripts/patch_audit.py
with open('backend/app.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

new_audit_block = [
    '@app.route("/get_milk_record_audit/<record_id>", methods=["GET"])\n',
    'def get_milk_record_audit(record_id):\n',
    '    role = str(session.get("role") or "").lower()\n',
    '    sess_aid = session.get("author_id")\n',
    '    sess_uid = session.get("user_id") or request.args.get("user_id") or request.headers.get("X-User-Id")\n',
    '    req_aid = request.args.get("author_id") or request.headers.get("X-Author-Id")\n',
    '\n',
    '    con = get_db()\n',
    '    cur = con.cursor(dictionary=True)\n',
    '    try:\n',
    '        cur.execute("SELECT id, user_id, author_id, source, override_reason FROM milk_records WHERE id=%s", (record_id,))\n',
    '        rec = cur.fetchone()\n',
    '        if not rec:\n',
    '            return jsonify(success=False, message="Milk record not found"), 404\n',
    '\n',
    '        is_authorized = False\n',
    '        if role in ("admin", "author") and sess_aid:\n',
    '            if not rec.get("author_id") or str(rec.get("author_id")) == str(sess_aid):\n',
    '                is_authorized = True\n',
    '        elif sess_uid and str(rec.get("user_id")) == str(sess_uid):\n',
    '            is_authorized = True\n',
    '        elif sess_aid and str(rec.get("author_id")) == str(sess_aid):\n',
    '            is_authorized = True\n',
    '        elif role in ("admin", "author"):\n',
    '            is_authorized = True\n',
    '\n',
    '        if not is_authorized:\n',
    '            return jsonify(success=False, message="Unauthorized"), 403\n',
    '\n',
    '        cur.execute("""\n',
    '            SELECT changed_by, changed_at, field_name, old_value, new_value \n',
    '            FROM milk_records_audit \n',
    '            WHERE record_id=%s \n',
    '            ORDER BY changed_at DESC\n',
    '        """, (record_id,))\n',
    '        audit_rows = cur.fetchall()\n',
    '\n',
    '        return jsonify(\n',
    '            success=True,\n',
    '            audit=audit_rows,\n',
    '            source=rec.get("source") if rec else "MANUAL",\n',
    '            override_reason=rec.get("override_reason") if rec else ""\n',
    '        )\n',
    '    except Exception as e:\n',
    '        app.logger.error("Internal error in get_milk_record_audit: %s", str(e))\n',
    '        return jsonify(success=False, message="Something went wrong"), 500\n',
    '    finally:\n',
    '        cur.close()\n',
    '        con.close()\n',
]

start_idx = None
end_idx = None
for i, line in enumerate(lines):
    if '@app.route("/get_milk_record_audit/<record_id>"' in line:
        start_idx = i
    if start_idx is not None and i > start_idx:
        if line.strip().startswith('#') and 'MILK BULK IMPORT' in line:
            end_idx = i
            break

if start_idx is not None and end_idx is not None:
    lines[start_idx:end_idx] = new_audit_block
    with open('backend/app.py', 'w', encoding='utf-8') as f:
        f.writelines(lines)
    print(f"Replaced get_milk_record_audit from line {start_idx+1} to {end_idx}.")
else:
    print(f"Could not find bounds: start={start_idx}, end={end_idx}")
