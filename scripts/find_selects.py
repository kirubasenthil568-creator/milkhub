import re
import os

app_path = os.path.join(os.path.dirname(__file__), "..", "backend", "app.py")
with open(app_path, "r", encoding="utf-8") as f:
    lines = f.readlines()

for i, line in enumerate(lines, 1):
    if "select" in line.lower() and ("users" in line.lower() or "authors" in line.lower()):
        print(f"Line {i}: {line.strip()[:100]}")
