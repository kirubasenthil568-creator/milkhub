import re
import os

app_path = os.path.join(os.path.dirname(__file__), "..", "backend", "app.py")
with open(app_path, "r", encoding="utf-8") as f:
    content = f.read()

route_pattern = re.compile(r'(@app\.route\([^\)]+\)\s+def\s+([a-zA-Z0-9_]+)\s*\([^\)]*\):)', re.MULTILINE)
matches = list(route_pattern.finditer(content))
print(f"Total routes found: {len(matches)}")

routes_info = []
all_routes = []
upload_routes = []

for i in range(len(matches)):
    start = matches[i].start()
    end = matches[i+1].start() if i+1 < len(matches) else len(content)
    chunk = content[start:end]
    header = matches[i].group(1)
    fn_name = matches[i].group(2)
    route_match = re.search(r'@app\.route\(([^,\)]+)(?:,\s*methods=\[([^\]]+)\])?', header)
    path = route_match.group(1).strip('"\' ') if route_match else 'unknown'
    methods = route_match.group(2).replace('"', '').replace("'", "").strip() if (route_match and route_match.group(2)) else "GET"
    
    all_routes.append((path, methods, fn_name))
    
    if "request.files" in chunk:
        upload_routes.append((path, methods, fn_name))

    has_aadhar = bool(re.search(r'aadhar', chunk, re.I))
    has_bank = bool(re.search(r'bank_account|account_no', chunk, re.I))
    has_ifsc = bool(re.search(r'ifsc', chunk, re.I))
    has_pwd = bool(re.search(r'password', chunk, re.I))
    
    if has_aadhar or has_bank or has_ifsc or has_pwd:
        routes_info.append({
            "path": path,
            "methods": methods,
            "fn_name": fn_name,
            "aadhar": has_aadhar,
            "bank_account": has_bank,
            "ifsc": has_ifsc,
            "password": has_pwd
        })

print("\n--- SENSITIVE FIELD ROUTES ---")
for r in routes_info:
    tags = []
    if r["aadhar"]: tags.append("aadhar")
    if r["bank_account"]: tags.append("bank_account")
    if r["ifsc"]: tags.append("ifsc")
    if r["password"]: tags.append("password")
    print(f"{r['methods']:<15} {r['path']:<45} {r['fn_name']:<35} {', '.join(tags)}")

print("\n--- FILE UPLOAD ROUTES ---")
for u in upload_routes:
    print(f"{u[1]:<15} {u[0]:<45} {u[2]}")
