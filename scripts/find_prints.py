import sys
import re

if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

with open('backend/app.py', encoding='utf-8') as f:
    lines = f.readlines()

print_lines = []
for i, line in enumerate(lines, 1):
    stripped = line.strip()
    if stripped.startswith('#'):
        continue
    if 'print(' in line:
        print_lines.append((i, stripped))

print(f"Total print lines found: {len(print_lines)}")
for idx, l in print_lines:
    # safe print without unicode error
    print(f"Line {idx}: {repr(l)}")
