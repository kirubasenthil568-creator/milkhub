with open('backend/app.py', 'r', encoding='utf-8') as f:
    text = f.read()

text = text.replace(
    'def weekly_report():\n    data = request.json or {}\n    uid = data.get("user_id") or session.get("user_id") or request.headers.get("X-User-Id")\n    aid = data.get("author_id") or session.get("author_id")\n    from_date = data.get("from_date")\n    to_date = data.get("to_date")\n\n    if not uid or not from_date or not to_date:\n        return jsonify([])\n\n    con = get_db()\n    cur = con.cursor(dictionary=True)',
    'def weekly_report():\n    data = request.json or {}\n    uid = data.get("user_id") or session.get("user_id") or request.headers.get("X-User-Id")\n    aid = data.get("author_id") or session.get("author_id")\n    from_date = data.get("from_date")\n    to_date = data.get("to_date")\n\n    if not uid or not from_date or not to_date:\n        return jsonify([])\n\n    con = get_db()\n    cur = con.cursor(dictionary=True, buffered=True)'
)

text = text.replace(
    'def weekly_feed_report():\n    data = request.json or {}\n    uid = data.get("user_id") or session.get("user_id") or request.headers.get("X-User-Id")\n    aid = data.get("author_id") or session.get("author_id")\n    from_date = data.get("from_date")\n    to_date = data.get("to_date")\n\n    if not uid or not from_date or not to_date:\n        return jsonify([])\n\n    con = get_db()\n    cur = con.cursor(dictionary=True)',
    'def weekly_feed_report():\n    data = request.json or {}\n    uid = data.get("user_id") or session.get("user_id") or request.headers.get("X-User-Id")\n    aid = data.get("author_id") or session.get("author_id")\n    from_date = data.get("from_date")\n    to_date = data.get("to_date")\n\n    if not uid or not from_date or not to_date:\n        return jsonify([])\n\n    con = get_db()\n    cur = con.cursor(dictionary=True, buffered=True)'
)

text = text.replace(
    'def get_milk_record_audit(record_id):\n    role = str(session.get("role") or "").lower()\n    sess_aid = session.get("author_id")\n    sess_uid = session.get("user_id") or request.args.get("user_id") or request.headers.get("X-User-Id")\n    req_aid = request.args.get("author_id") or request.headers.get("X-Author-Id")\n\n    con = get_db()\n    cur = con.cursor(dictionary=True)',
    'def get_milk_record_audit(record_id):\n    role = str(session.get("role") or "").lower()\n    sess_aid = session.get("author_id")\n    sess_uid = session.get("user_id") or request.args.get("user_id") or request.headers.get("X-User-Id")\n    req_aid = request.args.get("author_id") or request.headers.get("X-Author-Id")\n\n    con = get_db()\n    cur = con.cursor(dictionary=True, buffered=True)'
)

with open('backend/app.py', 'w', encoding='utf-8') as f:
    f.write(text)

print("Added buffered=True to cursors.")
