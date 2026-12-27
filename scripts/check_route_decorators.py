import os
import re

app_path = os.path.join(os.path.dirname(__file__), "..", "backend", "app.py")
with open(app_path, "r", encoding="utf-8") as f:
    lines = f.readlines()

routes = []
curr_decorators = []

for i, line in enumerate(lines):
    line_s = line.strip()
    if line_s.startswith("@"):
        curr_decorators.append(line_s)
    elif line_s.startswith("def ") and curr_decorators:
        fn_name = line_s.split("(")[0].replace("def ", "").strip()
        routes.append((fn_name, curr_decorators, i + 1))
        curr_decorators = []
    elif not line_s.startswith("@") and not line_s.startswith("#") and line_s:
        curr_decorators = []

print(f"Total decorated functions: {len(routes)}")

public_endpoints = {
    "home", "favicon", "health", "serve_frontend_file",
    "user_login", "unified_login", "author_login", "author_signup", "app_logout",
    "download_milk_template", "download_feed_template", "public_verify_certificate"
}

unprotected = []
for fn_name, decs, lineno in routes:
    if fn_name in public_endpoints:
        continue
    has_auth = any("login_required" in d or "role_required" in d for d in decs)
    if not has_auth:
        unprotected.append((fn_name, decs, lineno))

print(f"\nUnprotected endpoints found: {len(unprotected)}")
for fn, decs, l in unprotected:
    route_decs = [d for d in decs if "@app.route" in d]
    print(f"Line {l}: {fn} -> {route_decs}")
