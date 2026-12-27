with open('frontend/index.html', 'r', encoding='utf-8') as f:
    text = f.read()

import re
for m in re.finditer(r'<script[\s\S]*?</script>', text):
    s = m.group(0)
    print("--- SCRIPT in index.html ---")
    print(s[:100])
