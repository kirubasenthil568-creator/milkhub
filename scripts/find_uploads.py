import os
import re

app_path = os.path.join(os.path.dirname(__file__), "..", "backend", "app.py")
with open(app_path, "r", encoding="utf-8") as f:
    lines = f.readlines()

for i, l in enumerate(lines, 1):
    if "upload" in l.lower() and ("def " in l or "@app.route" in l):
        print(f"{i}: {l.strip()}")
