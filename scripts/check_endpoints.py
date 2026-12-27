import os
import re
import sys

if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

def check_endpoints():
    with open('frontend/script.js', encoding='utf-8') as f:
        script_js = f.read()

    with open('backend/app.py', encoding='utf-8') as f:
        app_py = f.read()

    # Find routes in app.py
    backend_routes = re.findall(r'@app\.route\(\s*[\'\"]([^\'\"]+)[\'\"](?:.*?methods=\[([^\]]+)\])?', app_py, re.DOTALL)
    route_map = {}
    for r, m in backend_routes:
        methods = [x.strip(' \'"') for x in m.split(',')] if m else ['GET']
        route_map[r] = methods

    print(f"Backend routes in app.py: {len(route_map)}")

    # Extract fetch calls in script.js
    # pattern: fetch(`${API}/...` or fetch('/...`
    fetch_calls = re.findall(r'fetch\(\s*`\$\{API\}(/[^`\?\$]+)(?:\?|`|\$)', script_js)
    # Also direct string fetch
    fetch_calls += re.findall(r'fetch\(\s*[\'\"](/[^\"\'\?]+)', script_js)

    unique_fetches = sorted(list(set(fetch_calls)))
    print(f"Unique fetch paths extracted from script.js: {len(unique_fetches)}")

    missing = []
    for fp in unique_fetches:
        fp_clean = fp.rstrip('/')
        matched = False
        for route in route_map:
            # e.g. /get_author_profile/<author_id>
            # convert <param> to regex
            regex_route = re.sub(r'<[^>]+>', r'[^/]+', route).rstrip('/')
            regex_route = f"^{regex_route}$"
            if re.match(regex_route, fp_clean) or re.match(regex_route, fp):
                matched = True
                break
            # Also test if fp_clean is a prefix of a route with parameter e.g. fp_clean='/get_author_profile' and route='/get_author_profile/<author_id>'
            prefix_regex = r'^' + re.escape(fp_clean) + r'/<[^>]+>'
            if re.match(prefix_regex, route):
                matched = True
                break
        if not matched:
            missing.append(fp)


    print(f"\nEndpoints in script.js with NO direct match in backend/app.py ({len(missing)}):")
    for m in missing:
        print(f"  ❌ {m}")

if __name__ == '__main__':
    check_endpoints()
