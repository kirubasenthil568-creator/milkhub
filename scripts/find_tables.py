import os

html_path = os.path.join(os.path.dirname(__file__), "..", "frontend", "author.html")
with open(html_path, "r", encoding="utf-8") as f:
    lines = f.readlines()

for i, l in enumerate(lines, 1):
    if "usertable" in l.lower() or "navusers" in l.lower() or "password" in l.lower():
        print(f"{i}: {l.strip()}")
