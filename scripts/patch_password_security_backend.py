with open("backend/app.py", "r", encoding="utf-8") as f:
    code = f.read()

# 1. Add validate_password_security helper
val_target = """def validate_bank_account(val):
    s = str(val).strip()
    return bool(re.match(r"^\\d{9,18}$", s))"""

val_replacement = val_target + """

COMMON_WEAK_PASSWORDS = {
    "password", "password123", "12345678", "123456789", "1234567890",
    "qwertyui", "adminadmin", "milkhub123", "welcome1", "pass1234"
}

def validate_password_security(password):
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

if val_target in code and "def validate_password_security(" not in code:
    code = code.replace(val_target, val_replacement, 1)
    print("Added validate_password_security")

# 2. Update author_signup password validation
signup_target = """    if not all([author_name, email, phone, password]):
        return jsonify(success=False, message="All fields required"), 400

    if len(password) < 8:
        return jsonify(success=False, message="Password must be at least 8 characters"), 400"""

signup_replacement = """    if not all([author_name, email, phone, password]):
        return jsonify(success=False, message="All fields required"), 400

    is_valid, msg = validate_password_security(password)
    if not is_valid:
        return jsonify(success=False, message=msg), 400"""

if signup_target in code:
    code = code.replace(signup_target, signup_replacement, 1)
    print("Updated author_signup password validation")

# 3. Update change_password validation
change_target = """    if not current_password or not new_password:
        return jsonify(success=False, message="Current and new password are required"), 400

    if len(new_password) < 8:
        return jsonify(success=False, message="New password must be at least 8 characters"), 400"""

change_replacement = """    if not current_password or not new_password:
        return jsonify(success=False, message="Current and new password are required"), 400

    is_valid, msg = validate_password_security(new_password)
    if not is_valid:
        return jsonify(success=False, message=msg), 400

    if current_password == new_password:
        return jsonify(success=False, message="New password must be different from current password"), 400"""

if change_target in code:
    code = code.replace(change_target, change_replacement, 1)
    print("Updated change_password validation")

# 4. Update add_user validation
add_user_target = """    if not all([user_id, name, phone, password]):
        return jsonify(success=False, message="All fields required"), 400

    if len(password) < 8:
        return jsonify(success=False, message="Password must be at least 8 characters"), 400"""

add_user_replacement = """    if not all([user_id, name, phone, password]):
        return jsonify(success=False, message="All fields required"), 400

    is_valid, msg = validate_password_security(password)
    if not is_valid:
        return jsonify(success=False, message=msg), 400"""

if add_user_target in code:
    code = code.replace(add_user_target, add_user_replacement, 1)
    print("Updated add_user password validation")

# 5. Add api_check_password_strength endpoint right after change_password
api_pwd_target = """@app.route("/api/admin/farmers/<user_id>/reset-password", methods=["POST"])"""
api_pwd_replacement = """@app.route("/api/check_password_strength", methods=["POST"])
@limiter.limit("30 per minute")
def api_check_password_strength():
    data = request.json or {}
    password = data.get("password") or ""
    is_valid, msg = validate_password_security(password)
    return jsonify(valid=is_valid, message=msg)


@app.route("/api/admin/farmers/<user_id>/reset-password", methods=["POST"])"""

if api_pwd_target in code and "/api/check_password_strength" not in code:
    code = code.replace(api_pwd_target, api_pwd_replacement, 1)
    print("Added /api/check_password_strength endpoint")

# 6. Update update_user to allow password update securely if provided
update_user_target = """        if bank_name:
            updates.append("bank_name=%s")
            params.append(bank_name)"""

update_user_replacement = """        if bank_name:
            updates.append("bank_name=%s")
            params.append(bank_name)

        if "password" in data and data["password"]:
            is_valid, msg = validate_password_security(data["password"])
            if not is_valid:
                return jsonify(success=False, message=msg), 400
            updates.append("password=%s")
            params.append(generate_password_hash(data["password"]))"""

if update_user_target in code and 'if "password" in data and data["password"]:' not in code:
    code = code.replace(update_user_target, update_user_replacement, 1)
    print("Updated update_user password validation")

with open("backend/app.py", "w", encoding="utf-8") as f:
    f.write(code)

print("backend/app.py updated successfully!")
