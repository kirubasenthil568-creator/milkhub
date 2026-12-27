# scripts/remove_toolbar_settings_btn.py
import re

with open("frontend/author.html", "r", encoding="utf-8") as f:
    content = f.read()

target = """                  <button type="button" class="toolbar-btn" onclick="openAmcuSettings()" title="AMCU & Hardware Settings" style="background: #0f766e; color: white;">
                    <i class="fa-solid fa-gear"></i> Settings
                  </button>
"""

if target not in content:
    target = target.replace("\n", "\r\n")

if target in content:
    content = content.replace(target, "", 1)
    print("Removed green Settings button directly from author.html")
else:
    print("Trying regex...")
    pattern = r'\s*<button[^>]*onclick="openAmcuSettings\(\)"[^>]*title="AMCU & Hardware Settings"[^>]*>[\s\S]*?</button>'
    content = re.sub(pattern, "", content, count=1)
    print("Removed via regex!")

with open("frontend/author.html", "w", encoding="utf-8") as f:
    f.write(content)
print("Updated frontend/author.html")
