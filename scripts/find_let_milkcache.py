with open('frontend/script.js', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = list(re.finditer(r'(var|let|const)\s+milkCache\b', text))
print("matches:", len(matches))
for m in matches:
    print(m.start(), m.group(0))
