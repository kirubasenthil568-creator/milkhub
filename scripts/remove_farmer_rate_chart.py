import re

with open("frontend/user.html", "r", encoding="utf-8") as f:
    html = f.read()

# 1. Remove sidebar nav item for Rate Chart & Trends
nav_target = """            <span class="sidebar-nav-item" onclick="showUserSection('userRateSection'); loadUserRateChart('Cow'); loadPeerMetrics();">
              <i class="fa-solid fa-table-list"></i> Rate Chart & Trends
            </span>"""

if nav_target in html:
    html = html.replace(nav_target + "\n", "")
    print("Removed nav item (exact LF)")
elif nav_target.replace("\n", "\r\n") in html:
    html = html.replace(nav_target.replace("\n", "\r\n") + "\r\n", "")
    print("Removed nav item (CRLF)")
else:
    pattern_nav = r'<span class="sidebar-nav-item"[^>]*showUserSection\(\'userRateSection\'\)[^>]*>.*?Rate Chart & Trends.*?</span>\s*'
    html, c1 = re.subn(pattern_nav, "", html, count=1, flags=re.DOTALL)
    print(f"Removed nav item via regex (count: {c1})")

# 2. Remove userRateSection content section
pattern_sec = r'<!-- RATE CHART & TRENDS SECTION -->\s*<div id="userRateSection" class="section">.*?</div>\s*</div>\s*(?=<!-- DISPUTES SECTION -->)'
html, c2 = re.subn(pattern_sec, "", html, count=1, flags=re.DOTALL)
print(f"Removed userRateSection via regex (count: {c2})")

# 3. Bump cache busters to ?v=20261102_16
html = html.replace("style.css?v=20261102_15", "style.css?v=20261102_16")
html = html.replace("script.js?v=20261102_15", "script.js?v=20261102_16")

with open("frontend/user.html", "w", encoding="utf-8") as f:
    f.write(html)

for fn in ["frontend/author.html", "frontend/index.html"]:
    with open(fn, "r", encoding="utf-8") as f:
        c = f.read()
    c = c.replace("style.css?v=20261102_15", "style.css?v=20261102_16")
    c = c.replace("script.js?v=20261102_15", "script.js?v=20261102_16")
    with open(fn, "w", encoding="utf-8") as f:
        f.write(c)

print("Successfully removed Rate Chart & Trends from farmer side and bumped cache busters!")
