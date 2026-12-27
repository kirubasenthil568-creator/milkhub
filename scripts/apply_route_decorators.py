import os
import re
import py_compile

app_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend", "app.py"))
with open(app_path, "r", encoding="utf-8") as f:
    lines = f.readlines()

farmer_fns = {
    "request_update",
    "api_farmer_profile",
    "api_farmer_milk_records",
    "api_farmer_feed_details",
    "api_farmer_summary",
    "api_farmer_rate_chart",
    "api_farmer_peer_averages",
    "api_farmer_insights",
    "api_farmer_request_update",
    "api_farmer_requests",
    "api_farmer_cancel_request",
    "api_farmer_get_disputes",
    "api_farmer_create_dispute",
    "api_farmer_notifications",
    "api_farmer_notifications_read",
    "api_farmer_slab_gap",
    "api_farmer_passbook",
    "api_farmer_passbook_pdf",
    "api_farmer_statement",
    "api_farmer_create_certificate",
    "api_farmer_certificate_pdf",
    "api_farmer_animals",
    "api_farmer_animal_detail",
    "api_farmer_animal_events_route",
    "api_farmer_event_detail",
    "api_farmer_heat_stress"
}

shared_fns = {
    "get_milk_records",
    "get_feed_details",
    "api_farmer_upcoming_events",
    "upload_user_photo",
    "get_user_profile",
    "change_password"
}

public_fns = {
    "home", "favicon", "health", "serve_frontend_file",
    "user_login", "unified_login", "author_login", "author_signup", "app_logout",
    "download_milk_template", "download_feed_template", "public_verify_certificate"
}

out_lines = []
added_count = 0

for i, line in enumerate(lines):
    # Only match top-level function definitions
    if line.startswith("def "):
        fn_name = line.split("(")[0].replace("def ", "").strip()
        # Check if preceding lines had @app.route
        has_app_route = False
        has_auth_dec = False
        back = len(out_lines) - 1
        while back >= 0 and out_lines[back].strip().startswith("@"):
            dec_text = out_lines[back].strip()
            if "@app.route" in dec_text:
                has_app_route = True
            if "role_required" in dec_text or "login_required" in dec_text:
                has_auth_dec = True
            back -= 1
        
        if has_app_route and not has_auth_dec and fn_name not in public_fns:
            if fn_name in farmer_fns:
                out_lines.append('@role_required("farmer")\n')
                added_count += 1
            elif fn_name in shared_fns:
                out_lines.append('@login_required\n')
                added_count += 1
            else:
                out_lines.append('@role_required("admin")\n')
                added_count += 1

    out_lines.append(line)

print(f"Added {added_count} decorators to app.py.")

new_content = "".join(out_lines)
with open(app_path, "w", encoding="utf-8") as f:
    f.write(new_content)

py_compile.compile(app_path, doraise=True)
print("✔ Compilation verified: app.py compiled cleanly with all decorators applied!")
