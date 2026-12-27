import os
import re

for fn in ["frontend/author.html", "frontend/user.html", "frontend/index.html", "frontend/author_signup.html"]:
    if os.path.exists(fn):
        with open(fn, "r", encoding="utf-8") as f:
            c = f.read()
        matches = list(re.finditer(r"<input[^>]+type=[\"']password[\"'][^>]*>", c, re.IGNORECASE))
        print(f"=== {fn} ({len(matches)} password inputs) ===")
        for m in matches:
            line_no = c[:m.start()].count("\n") + 1
            print(f"  Line {line_no}: {m.group(0)}")
