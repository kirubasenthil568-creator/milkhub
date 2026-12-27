import re

with open('frontend/user.html', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for idx, line in enumerate(lines, 1):
    m = re.search(r'<div\s+id="([^"]+)"', line)
    if m:
        print(f"{idx}: <div id=\"{m.group(1)}\">")
