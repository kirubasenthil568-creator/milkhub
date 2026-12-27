import re
import os

app_path = os.path.join(os.path.dirname(__file__), "..", "backend", "app.py")
with open(app_path, "r", encoding="utf-8") as f:
    text = f.read()

blocks = re.split(r'(?=@app\.route)', text)

routes_info = []
for b in blocks:
    if not b.startswith("@app.route"):
        continue
    routes = re.findall(r'@app\.route\(\s*["\']([^"\']+)["\'](?:,\s*methods=\[([^\]]+)\])?', b)
    func_m = re.search(r'def\s+(\w+)\s*\(', b)
    if not func_m:
        continue
    func_name = func_m.group(1)
    
    has_pass = bool(re.search(r'\bpassword\b', b, re.I))
    has_aadhar = bool(re.search(r'\baadhar\w*\b', b, re.I))
    has_bank = bool(re.search(r'\bbank_account_no\b', b, re.I))
    has_ifsc = bool(re.search(r'\bifsc_code\b', b, re.I))
    
    for path, methods in routes:
        m_str = methods.replace('"', '').replace("'", '').strip() if methods else "GET"
        routes_info.append({
            "path": path,
            "methods": m_str,
            "func": func_name,
            "password": has_pass,
            "aadhar": has_aadhar,
            "bank": has_bank,
            "ifsc": has_ifsc
        })

sensitive_routes = [r for r in routes_info if r["password"] or r["aadhar"] or r["bank"] or r["ifsc"]]
print(f"Total routes: {len(routes_info)}")
print(f"Sensitive routes count: {len(sensitive_routes)}")
for r in sensitive_routes:
    flags = []
    if r["password"]: flags.append("password")
    if r["aadhar"]: flags.append("aadhar_no")
    if r["bank"]: flags.append("bank_account_no")
    if r["ifsc"]: flags.append("ifsc_code")
    print(f"{r['methods']:<15} {r['path']:<38} {r['func']:<30} -> {', '.join(flags)}")
