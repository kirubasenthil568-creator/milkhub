import re
import os

app_path = os.path.join(os.path.dirname(__file__), "..", "backend", "app.py")
with open(app_path, "r", encoding="utf-8") as f:
    lines = f.readlines()

vulns = []
for i, line in enumerate(lines, 1):
    # check for cur.execute with f-string, format, %, or +
    if re.search(r'cur\.execute\s*\(\s*f["\']', line):
        vulns.append((i, "f-string", line.strip()))
    elif re.search(r'cur\.execute\s*\([^,]+(?:\.format|%|\+)', line):
        # avoid false positives where %s is used as tuple param outside string
        # check if .format is used
        if ".format" in line:
            vulns.append((i, ".format", line.strip()))
        elif "+" in line and not line.strip().endswith("+"):
            vulns.append((i, "concatenation", line.strip()))
        elif "%" in line and not re.search(r',\s*\(', line):
            vulns.append((i, "% formatting", line.strip()))

print(f"Total potential SQL interpolation lines found: {len(vulns)}")
for v in vulns:
    print(f"Line {v[0]} ({v[1]}): {v[2][:120]}")
