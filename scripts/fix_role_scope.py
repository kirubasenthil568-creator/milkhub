with open("backend/app.py", "r", encoding="utf-8") as f:
    text = f.read()

target = """    if not current_password or not new_password:
        return jsonify(success=False, message="Current and new password are required"), 400

    is_admin_user = (role in ("admin", "author"))
    is_valid, msg = validate_password_security(new_password, is_admin=is_admin_user)
    if not is_valid:
        return jsonify(success=False, message=msg), 400

    if current_password == new_password:
        return jsonify(success=False, message="New password must be different from current password"), 400

    role = session.get("role")"""

replacement = """    if not current_password or not new_password:
        return jsonify(success=False, message="Current and new password are required"), 400

    role = session.get("role")
    is_admin_user = (role in ("admin", "author"))
    is_valid, msg = validate_password_security(new_password, is_admin=is_admin_user)
    if not is_valid:
        return jsonify(success=False, message=msg), 400

    if current_password == new_password:
        return jsonify(success=False, message="New password must be different from current password"), 400"""

text = text.replace(target, replacement, 1)
with open("backend/app.py", "w", encoding="utf-8") as f:
    f.write(text)

print("Moved role = session.get('role') before is_admin_user")
