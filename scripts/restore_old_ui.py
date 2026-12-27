import subprocess
import os

print("=== RESTORING ORIGINAL ENTERPRISE UI/UX DESIGN ===")

# 1. Read current style.css to extract Universal Export Modal & Password Security CSS
with open("frontend/style.css", "r", encoding="utf-8") as f:
    cur_css = f.read()

export_start = cur_css.find("UNIVERSAL EXPORT FORMAT SELECTION MODAL")
while export_start > 0 and cur_css[export_start - 1] in "/* =\r\n":
    export_start -= 1

export_end = cur_css.find("FARMER MOBILE SMART CARD VIEW")
while export_end > 0 and cur_css[export_end - 1] in "/* =\r\n":
    export_end -= 1

export_css = cur_css[export_start:export_end].strip()

pwd_start = cur_css.find("PASSWORD SECURITY & TOGGLE UI")
while pwd_start > 0 and cur_css[pwd_start - 1] in "/* =\r\n":
    pwd_start -= 1

pwd_css = cur_css[pwd_start:].strip()

# 2. Get baseline style.css from commit 765c6f2
orig_css = subprocess.check_output(
    ["git", "show", "765c6f2:frontend/style.css"], text=True, encoding="utf-8"
)

# Combine original enterprise design CSS + functional export modal + password security CSS
restored_css = (
    orig_css.rstrip()
    + "\n\n/* ================================================\n   UNIVERSAL EXPORT FORMAT SELECTION MODAL\n   ================================================ */\n"
    + export_css
    + "\n\n/* ================================================\n   PASSWORD SECURITY & TOGGLE UI\n   ================================================ */\n"
    + pwd_css
    + "\n"
)

with open("frontend/style.css", "w", encoding="utf-8") as f:
    f.write(restored_css)
print(f"Restored frontend/style.css (Length: {len(restored_css.splitlines())} lines)!")

# 3. Restore frontend/user.html from commit 765c6f2
orig_user = subprocess.check_output(
    ["git", "show", "765c6f2:frontend/user.html"], text=True, encoding="utf-8"
)
# Ensure cache buster on script.js
orig_user = orig_user.replace(
    '<script src="script.js"></script>',
    '<script src="script.js?v=20261102_02"></script>',
)

with open("frontend/user.html", "w", encoding="utf-8") as f:
    f.write(orig_user)
print(f"Restored frontend/user.html (Length: {len(orig_user.splitlines())} lines)!")

# 4. Check frontend/index.html script cache buster
with open("frontend/index.html", "r", encoding="utf-8") as f:
    idx_html = f.read()
idx_html = idx_html.replace("script.js?v=20261102_01", "script.js?v=20261102_02")
with open("frontend/index.html", "w", encoding="utf-8") as f:
    f.write(idx_html)
print("Updated frontend/index.html cache buster to v=20261102_02!")

# 5. Check frontend/author_signup.html script cache buster
with open("frontend/author_signup.html", "r", encoding="utf-8") as f:
    signup_html = f.read()
signup_html = signup_html.replace("script.js?v=20261102_01", "script.js?v=20261102_02")
with open("frontend/author_signup.html", "w", encoding="utf-8") as f:
    f.write(signup_html)
print("Updated frontend/author_signup.html cache buster to v=20261102_02!")

print("=== RESTORATION COMPLETE ===")
