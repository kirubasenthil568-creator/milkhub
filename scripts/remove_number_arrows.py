import re

print("=== REMOVING NUMBER INPUT ARROWS ACROSS OVERALL APPLICATION ===")

# 1. Update frontend/style.css
with open("frontend/style.css", "r", encoding="utf-8") as f:
    css = f.read()

rule = """
/* ============================================================
   GLOBAL: REMOVE NUMBER INPUT SPINNER ARROWS (OVERALL APPLICATION)
   ============================================================ */
input[type="number"]::-webkit-outer-spin-button,
input[type="number"]::-webkit-inner-spin-button,
input::-webkit-outer-spin-button,
input::-webkit-inner-spin-button {
  -webkit-appearance: none !important;
  margin: 0 !important;
  display: none !important;
}

input[type="number"] {
  -moz-appearance: textfield !important;
  appearance: textfield !important;
}
"""

# Place it in base inputs section after input::placeholder
placeholder_target = "input::placeholder { color: #9CA3AF; }"
if placeholder_target in css:
    css = css.replace(placeholder_target, placeholder_target + "\n" + rule, 1)
    print("Added spinner removal rule to base inputs section in style.css")
else:
    print("Placeholder target not found, will append to end")

# Also append to the very end of style.css to guarantee top cascading precedence
if "/* GLOBAL: REMOVE NUMBER INPUT SPINNER ARROWS (OVERALL APPLICATION) */" not in css:
    css += "\n" + rule

with open("frontend/style.css", "w", encoding="utf-8") as f:
    f.write(css)
print("Updated frontend/style.css successfully!")

# 2. Update cache busters in all HTML files
html_files = [
    "frontend/author.html",
    "frontend/user.html",
    "frontend/index.html",
    "frontend/author_signup.html"
]

for hf in html_files:
    with open(hf, "r", encoding="utf-8") as f:
        html = f.read()
    
    html = re.sub(r'style\.css(?:\?v=\w+)?', 'style.css?v=20261102_07', html)
    html = re.sub(r'script\.js(?:\?v=\w+)?', 'script.js?v=20261102_07', html)
    
    with open(hf, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Updated cache busters in {hf}")

print("=== SCRIPT COMPLETED SUCCESSFULLY ===")
