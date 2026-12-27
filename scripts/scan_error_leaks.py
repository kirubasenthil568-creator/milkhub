import re

with open('backend/app.py', encoding='utf-8') as f:
    lines = f.readlines()

leaks = []
for i, line in enumerate(lines, 1):
    if any(pat in line for pat in ['str(e)', 'str(err)', 'str(exc)', 'error": str(e)', 'message": str(e)']):
        # Ignore comments or logging
        if not line.strip().startswith('#') and 'app.logger' not in line and 'logger' not in line:
            leaks.append((i, line.strip()))

print(f"Total potential exception message leaks: {len(leaks)}")
for line_no, content in leaks[:30]:
    print(f"Line {line_no}: {content}")
