with open("backend/app.py", "r", encoding="utf-8") as f:
    code = f.read()

# 1. Update validate_password_security
old_fn = """def validate_password_security(password):
    if not password or not isinstance(password, str):
        return False, "Password is required."
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if len(password) > 128:
        return False, "Password cannot exceed 128 characters."
    if not re.search(r"[A-Za-z]", password):
        return False, "Password must contain at least one letter."
    if not re.search(r"\\d", password):
        return False, "Password must contain at least one number."
    if password.lower() in COMMON_WEAK_PASSWORDS:
        return False, "Password is too common or easily guessable. Please choose a stronger password."
    return True, \"\""""

new_fn = """def validate_password_security(password, is_admin=False):
    if not password or not isinstance(password, str):
        return False, "Password is required."
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if len(password) > 128:
        return False, "Password cannot exceed 128 characters."
    if not re.search(r"[A-Za-z]", password):
        return False, "Password must contain at least one letter."
    if not re.search(r"\\d", password):
        return False, "Password must contain at least one number."
    if password.lower() in COMMON_WEAK_PASSWORDS:
        return False, "Password is too common or easily guessable. Please choose a stronger password."

    if is_admin:
        missing = []
        if not re.search(r"[A-Z]", password):
            missing.append("uppercase letter (A-Z)")
        if not re.search(r"[a-z]", password):
            missing.append("lowercase letter (a-z)")
        if not re.search(r"\\d", password):
            missing.append("number (0-9)")
        if not re.search(r"[!@#$%^&*()_+\\-=\\[\\]{};':\"\\\\|,.<>/?`~]", password):
            missing.append("special character (!@#$%^&*)")
        if missing:
            return False, f"Admin password must be strongest: please include {' and '.join(missing)}."

    return True, \"\""""

if old_fn in code:
    code = code.replace(old_fn, new_fn, 1)
    print("Updated validate_password_security with is_admin support")
else:
    print("old_fn not found")

# 2. Update author_signup to pass is_admin=True
old_signup_check = """    is_valid, msg = validate_password_security(password)
    if not is_valid:
        return jsonify(success=False, message=msg), 400"""

new_signup_check = """    is_valid, msg = validate_password_security(password, is_admin=True)
    if not is_valid:
        return jsonify(success=False, message=msg), 400"""

# We only want to replace the one in author_signup
signup_marker = "@app.route(\"/author_signup\""
parts = code.split(signup_marker, 1)
if len(parts) == 2:
    parts[1] = parts[1].replace(old_signup_check, new_signup_check, 1)
    code = signup_marker.join(parts)
    print("Updated author_signup to require strongest password (is_admin=True)")

# 3. Update change_password
old_change_check = """    is_valid, msg = validate_password_security(new_password)
    if not is_valid:
        return jsonify(success=False, message=msg), 400"""

new_change_check = """    is_admin_user = (role in ("admin", "author"))
    is_valid, msg = validate_password_security(new_password, is_admin=is_admin_user)
    if not is_valid:
        return jsonify(success=False, message=msg), 400"""

# Replace in change_password
change_marker = "@app.route(\"/api/change_password\""
parts = code.split(change_marker, 1)
if len(parts) == 2:
    parts[1] = parts[1].replace(old_change_check, new_change_check, 1)
    code = change_marker.join(parts)
    print("Updated change_password to enforce strongest password for admins")

# 4. Update api_check_password_strength to accept is_admin parameter
old_strength_api = """@app.route("/api/check_password_strength", methods=["POST"])
@limiter.limit("30 per minute")
def api_check_password_strength():
    data = request.json or {}
    password = data.get("password") or ""
    is_valid, msg = validate_password_security(password)
    return jsonify(valid=is_valid, message=msg)"""

new_strength_api = """@app.route("/api/check_password_strength", methods=["POST"])
@limiter.limit("30 per minute")
def api_check_password_strength():
    data = request.json or {}
    password = data.get("password") or ""
    is_admin = bool(data.get("is_admin", False))
    is_valid, msg = validate_password_security(password, is_admin=is_admin)
    return jsonify(valid=is_valid, message=msg)"""

if old_strength_api in code:
    code = code.replace(old_strength_api, new_strength_api, 1)
    print("Updated api_check_password_strength with is_admin support")

with open("backend/app.py", "w", encoding="utf-8") as f:
    f.write(code)

print("Saved backend/app.py")
