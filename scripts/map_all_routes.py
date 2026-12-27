import re
import os

app_path = os.path.join(os.path.dirname(__file__), "..", "backend", "app.py")
with open(app_path, "r", encoding="utf-8") as f:
    content = f.read()

route_pattern = re.compile(r'(@app\.route\([^\)]+\)\s+def\s+([a-zA-Z0-9_]+)\s*\([^\)]*\):)', re.MULTILINE)
matches = list(route_pattern.finditer(content))

print(f"Total routes found: {len(matches)}\n")

routes = []
for i in range(len(matches)):
    start = matches[i].start()
    end = matches[i+1].start() if i+1 < len(matches) else len(content)
    chunk = content[start:end]
    header = matches[i].group(1)
    fn_name = matches[i].group(2)
    route_match = re.search(r'@app\.route\(([^,\)]+)(?:,\s*methods=\[([^\]]+)\])?', header)
    path = route_match.group(1).strip('"\' ') if route_match else 'unknown'
    methods = route_match.group(2).replace('"', '').replace("'", "").strip() if (route_match and route_match.group(2)) else "GET"
    
    # Analyze role and scoping
    # Public routes
    if path in ["/", "/favicon.ico", "/health", "/<path:filename>", "/user_login", "/login", "/author_login", "/author_signup", "/logout", "/download_milk_template", "/download_feed_template", "/download_rate_template"]:
        role = "public"
        scoping = "None (Public / Auth endpoint)"
    elif path.startswith("/api/farmer/") or path in ["/get_user_profile/<user_id>", "/user_dashboard/<user_id>", "/request_update"]:
        role = "farmer"
        scoping = "session['user_id'] & session['author_id']"
    else:
        role = "admin"
        scoping = "session['author_id']"
        
    routes.append((methods, path, fn_name, role, scoping))

for r in routes:
    print(f"{r[0]:<12} {r[1]:<45} {r[3]:<8} {r[4]}")
