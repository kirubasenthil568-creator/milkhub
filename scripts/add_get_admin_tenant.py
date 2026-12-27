with open("backend/app.py", "r", encoding="utf-8") as f:
    text = f.read()

target = """def role_required(required_role):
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
    return decorator"""

replacement = target + """

def get_admin_tenant_id(author_id=None):
    sess_aid = session.get("author_id")
    if not sess_aid:
        return None, (jsonify(success=False, error="Unauthorized: Active session required"), 401)
    if author_id is not None and str(author_id).strip() != "" and str(author_id).strip() != str(sess_aid):
        return None, (jsonify(success=False, error="Forbidden: Cross-tenant access not permitted"), 403)
    return sess_aid, None"""

if target in text:
    text = text.replace(target, replacement, 1)
    with open("backend/app.py", "w", encoding="utf-8") as f:
        f.write(text)
    print("Added get_admin_tenant_id successfully!")
else:
    print("Target not found in backend/app.py")
