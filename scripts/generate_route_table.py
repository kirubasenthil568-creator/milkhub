import os
import re

app_path = os.path.join(os.path.dirname(__file__), "..", "backend", "app.py")
with open(app_path, "r", encoding="utf-8") as f:
    content = f.read()

# Find all @app.route occurrences and the function right after them
# Note: some functions have multiple @app.route decorators stacked
lines = content.splitlines()

routes = []
curr_routes = []

for i, line in enumerate(lines):
    line_s = line.strip()
    if line_s.startswith("@app.route"):
        m = re.search(r'@app\.route\(([^,\)]+)(?:,\s*methods=\[([^\]]+)\])?', line_s)
        if m:
            path = m.group(1).strip('"\' ')
            methods = m.group(2).replace('"', '').replace("'", "").strip() if m.group(2) else "GET"
            curr_routes.append((path, methods, i + 1))
    elif line_s.startswith("def ") and curr_routes:
        fn_name = line_s.split("(")[0].replace("def ", "").strip()
        for path, methods, lineno in curr_routes:
            routes.append((methods, path, fn_name, lineno))
        curr_routes = []

print(f"Total mapped endpoints: {len(routes)}")

table_rows = []
for methods, path, fn, lineno in routes:
    # Categorize
    if path in ["/", "/favicon.ico", "/health", "/<path:filename>", "/user_login", "/login", "/author_login", "/author_signup", "/logout", "/download_milk_template", "/download_feed_template", "/verify/<cert_code>"]:
        auth_req = "No"
        role = "Public / Auth"
        scoping = "None (Public or login entrypoint)"
    elif path.startswith("/api/farmer/") or path in ["/request_update"]:
        auth_req = "Yes"
        role = "farmer"
        scoping = "session['user_id'] & session['author_id']"
    elif path in ["/get_user_profile/<user_id>", "/get_milk_records/<user_id>", "/get-milk_records/<user_id>", "/get_feed_records/<user_id>", "/get_user_summary/<user_id>", "/upload_user_photo", "/api/change_password"]:
        auth_req = "Yes"
        role = "admin | farmer"
        scoping = "Farmer: self (session['user_id']); Admin: session['author_id']"
    else:
        auth_req = "Yes"
        role = "admin"
        scoping = "session['author_id']"
    table_rows.append((methods, path, auth_req, role, scoping, fn))

# Sort by path
table_rows.sort(key=lambda x: x[1])

print("| Method | Path | Auth Required | Role | Scoping / Ownership Enforcement | Handler |")
print("|---|---|:---:|---|---|---|")
for r in table_rows:
    print(f"| `{r[0]}` | `{r[1]}` | {r[2]} | `{r[3]}` | {r[4]} | `{r[5]}()` |")
