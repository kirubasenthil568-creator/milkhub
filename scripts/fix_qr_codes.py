import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

def update_backend():
    with open("backend/app.py", "r", encoding="utf-8") as f:
        code = f.read()

    qr_route = """# ============================================================
# LOCAL HIGH-PERFORMANCE QR CODE GENERATOR (Offline / Self-Hosted)
# ============================================================
@app.route("/api/qr/<path:data>", methods=["GET"])
def get_qr_code(data):
    \"\"\"
    GET /api/qr/<data>
    Generates and returns an instant PNG QR code image for any user ID or payload.
    Self-hosted and works 100% offline without any third-party external services.
    \"\"\"
    import io
    import qrcode

    clean_data = str(data).strip()
    if not clean_data:
        return jsonify(error="Empty QR payload"), 400

    size_param = request.args.get("size", "80")
    try:
        size_int = int(size_param)
        box_size = max(2, min(10, int(size_int / 20)))
    except (ValueError, TypeError):
        box_size = 3

    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=1,
    )
    qr.add_data(clean_data)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)

    resp = send_file(buf, mimetype="image/png")
    resp.headers["Cache-Control"] = "public, max-age=86400"
    return resp

"""
    if 'def get_qr_code(' not in code:
        target = '# ============================================================\n# VERIFIABLE SUPPLY CERTIFICATES'
        target_crlf = '# ============================================================\r\n# VERIFIABLE SUPPLY CERTIFICATES'
        if target in code:
            code = code.replace(target, qr_route + "\n" + target, 1)
        elif target_crlf in code:
            code = code.replace(target_crlf, qr_route.replace("\n", "\r\n") + "\r\n" + target_crlf, 1)
        else:
            code += "\n\n" + qr_route
        with open("backend/app.py", "w", encoding="utf-8") as f:
            f.write(code)
        print("Added /api/qr/<path:data> to backend/app.py.")
    else:
        print("backend/app.py already has get_qr_code route.")
    return True

def update_frontend():
    with open("frontend/script.js", "r", encoding="utf-8") as f:
        js = f.read()

    fallback_fn = """
function getQrFallbackDataUrl(text) {
  const safeId = (text || "").toString().replace(/[^a-zA-Z0-9_-]/g, "");
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="60" height="60" viewBox="0 0 60 60">
    <rect width="60" height="60" rx="4" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.5"/>
    <rect x="6" y="6" width="16" height="16" fill="none" stroke="#0f172a" stroke-width="3"/>
    <rect x="11" y="11" width="6" height="6" fill="#0f172a"/>
    <rect x="38" y="6" width="16" height="16" fill="none" stroke="#0f172a" stroke-width="3"/>
    <rect x="43" y="11" width="6" height="6" fill="#0f172a"/>
    <rect x="6" y="38" width="16" height="16" fill="none" stroke="#0f172a" stroke-width="3"/>
    <rect x="11" y="43" width="6" height="6" fill="#0f172a"/>
    <rect x="26" y="8" width="4" height="4" fill="#0f172a"/>
    <rect x="26" y="16" width="4" height="4" fill="#0f172a"/>
    <rect x="8" y="26" width="4" height="4" fill="#0f172a"/>
    <rect x="16" y="26" width="4" height="4" fill="#0f172a"/>
    <rect x="25" y="25" width="10" height="10" fill="#047857"/>
    <rect x="38" y="26" width="4" height="4" fill="#0f172a"/>
    <rect x="48" y="26" width="4" height="4" fill="#0f172a"/>
    <rect x="26" y="38" width="4" height="4" fill="#0f172a"/>
    <rect x="38" y="38" width="4" height="4" fill="#0f172a"/>
    <rect x="46" y="42" width="6" height="6" fill="#0f172a"/>
    <rect x="38" y="48" width="6" height="6" fill="#0f172a"/>
  </svg>`;
  return "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
}
"""

    if "getQrFallbackDataUrl" not in js:
        js = fallback_fn + "\n" + js
        print("Added getQrFallbackDataUrl to frontend/script.js.")

    # Replace qrserver.com URLs
    # 1. In renderNavUsersTable:
    old_qr_nav = 'src="https://api.qrserver.com/v1/create-qr-code/?size=50x50&data=${encodeURIComponent(u.user_id)}" class="member-table-avatar-qr" alt="QR"'
    new_qr_nav = 'src="${API}/api/qr/${encodeURIComponent(u.user_id)}?size=60" class="member-table-avatar-qr" alt="QR #${safeText(u.user_id)}" onerror="this.onerror=null; this.src=getQrFallbackDataUrl(this.getAttribute(\'data-id\'));" data-id="${escapeHtml(u.user_id)}"'
    if old_qr_nav in js:
        js = js.replace(old_qr_nav, new_qr_nav)
        print("Replaced QR in renderNavUsersTable.")

    # 2. In userTable (older table if called):
    old_qr_user = 'src="https://api.qrserver.com/v1/create-qr-code/?size=50x50&data=${encodeURIComponent(u.user_id)}" style="width:40px; height:40px; border-radius: 4px; vertical-align: middle; border: 1px solid var(--border);" alt="QR"'
    new_qr_user = 'src="${API}/api/qr/${encodeURIComponent(u.user_id)}?size=60" style="width:40px; height:40px; border-radius: 4px; vertical-align: middle; border: 1px solid var(--border);" alt="QR #${safeText(u.user_id)}" onerror="this.onerror=null; this.src=getQrFallbackDataUrl(this.getAttribute(\'data-id\'));" data-id="${escapeHtml(u.user_id)}"'
    if old_qr_user in js:
        js = js.replace(old_qr_user, new_qr_user)
        print("Replaced QR in userTable.")

    # 3. In printQrCard:
    old_print_qr = '`https://api.qrserver.com/v1/create-qr-code/?size=150x150&data=${encodeURIComponent(userId)}`'
    new_print_qr = '`${API}/api/qr/${encodeURIComponent(userId)}?size=180`'
    if old_print_qr in js:
        js = js.replace(old_print_qr, new_print_qr)
        print("Replaced QR in printQrCard.")

    with open("frontend/script.js", "w", encoding="utf-8") as f:
        f.write(js)
    print("Updated frontend/script.js successfully.")
    return True

if __name__ == "__main__":
    update_backend()
    update_frontend()
