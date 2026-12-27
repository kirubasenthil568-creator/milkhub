# 1. Update frontend/style.css with .pwd-toggle-inline and polished password toggle rules
with open("frontend/style.css", "r", encoding="utf-8") as f:
    css = f.read()

toggle_css = """
/* Robust inline & absolute password eye toggle styling */
.pwd-toggle-inline {
  position: static !important;
  transform: none !important;
  width: 38px !important;
  min-width: 38px !important;
  height: 38px !important;
  display: inline-flex !important;
  align-items: center !important;
  justify-content: center !important;
  background: transparent !important;
  border: none !important;
  color: #64748b !important;
  font-size: 1rem !important;
  cursor: pointer !important;
  flex-shrink: 0 !important;
  padding: 0 !important;
  transition: color 0.15s ease, background-color 0.15s ease !important;
}
.pwd-toggle-inline:hover {
  color: #1F4EAA !important;
  background: #f1f5f9 !important;
}
.pwd-toggle-inline:active {
  color: #0f172a !important;
}

.password-toggle-btn {
  width: 32px;
  height: 32px;
  min-width: 32px;
  min-height: 32px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
}
.password-toggle-btn:hover {
  color: #1F4EAA !important;
}
"""

if "pwd-toggle-inline" not in css:
    css += "\n" + toggle_css
    with open("frontend/style.css", "w", encoding="utf-8") as f:
        f.write(css)
    print("Added .pwd-toggle-inline to style.css")
else:
    print(".pwd-toggle-inline already exists in style.css")


# 2. Update frontend/author.html line 1380
with open("frontend/author.html", "r", encoding="utf-8") as f:
    author_html = f.read()

target_btn = '<button type="button" class="password-toggle-btn" onclick="togglePasswordVisibility(\'nav_pwd\', this)" title="Show/Hide Password" style="position:static; transform:none; padding:6px 8px;"><i class="fa-solid fa-eye"></i></button>'
replacement_btn = '<button type="button" class="pwd-toggle-inline password-toggle-btn" onclick="togglePasswordVisibility(\'nav_pwd\', this)" title="Show/Hide Password" aria-label="Toggle password visibility"><i class="fa-solid fa-eye"></i></button>'

if target_btn in author_html:
    author_html = author_html.replace(target_btn, replacement_btn)
    print("Replaced button in author.html")
else:
    print("target_btn not found directly, checking regex...")
    import re
    p = r'<button type="button" class="password-toggle-btn"[^>]*onclick="togglePasswordVisibility\(\'nav_pwd\', this\)"[^>]*>.*?</button>'
    author_html, c = re.subn(p, replacement_btn, author_html, count=1)
    print(f"Replaced via regex (count: {c})")

# Bump cache buster in author.html
author_html = author_html.replace("style.css?v=20261102_14", "style.css?v=20261102_15")
author_html = author_html.replace("script.js?v=20261102_14", "script.js?v=20261102_15")

with open("frontend/author.html", "w", encoding="utf-8") as f:
    f.write(author_html)


# 3. Update frontend/script.js togglePasswordVisibility
with open("frontend/script.js", "r", encoding="utf-8") as f:
    js = f.read()

old_func = """function togglePasswordVisibility(inputId, btn) {
  const input = document.getElementById(inputId);
  if (!input) return;
  const isPass = input.type === "password";
  input.type = isPass ? "text" : "password";
  const icon = btn ? btn.querySelector("i") : null;
  if (icon) {
    icon.className = isPass ? "fa-solid fa-eye-slash" : "fa-solid fa-eye";
  }
}"""

new_func = """function togglePasswordVisibility(inputId, btn) {
  const input = document.getElementById(inputId);
  if (!input) return;
  const isPass = input.type === "password";
  input.type = isPass ? "text" : "password";
  if (btn) {
    const icon = btn.querySelector("i");
    if (icon) {
      if (isPass) {
        icon.classList.remove("fa-eye");
        icon.classList.add("fa-eye-slash");
      } else {
        icon.classList.remove("fa-eye-slash");
        icon.classList.add("fa-eye");
      }
    }
    const titleText = isPass ? "Hide Password" : "Show Password";
    btn.setAttribute("title", titleText);
    btn.setAttribute("aria-label", titleText);
  }
}"""

if old_func in js:
    js = js.replace(old_func, new_func)
    print("Updated togglePasswordVisibility in script.js (exact)")
elif old_func.replace("\n", "\r\n") in js:
    js = js.replace(old_func.replace("\n", "\r\n"), new_func.replace("\n", "\r\n"))
    print("Updated togglePasswordVisibility in script.js (CRLF)")
else:
    import re
    p_fn = r'function togglePasswordVisibility\(inputId, btn\) \{.*?\n\}'
    js, count_fn = re.subn(p_fn, new_func, js, count=1, flags=re.DOTALL)
    print(f"Updated togglePasswordVisibility in script.js via regex (count: {count_fn})")

with open("frontend/script.js", "w", encoding="utf-8") as f:
    f.write(js)


# 4. Update index.html and user.html cache busters
for fn in ["frontend/user.html", "frontend/index.html"]:
    with open(fn, "r", encoding="utf-8") as f:
        c = f.read()
    c = c.replace("style.css?v=20261102_14", "style.css?v=20261102_15")
    c = c.replace("script.js?v=20261102_14", "script.js?v=20261102_15")
    with open(fn, "w", encoding="utf-8") as f:
        f.write(c)

print("All eye option patches applied cleanly!")
