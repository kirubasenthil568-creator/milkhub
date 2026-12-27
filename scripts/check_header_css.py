with open('frontend/style.css', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = re.findall(r'(\.[a-zA-Z0-9_-]*(?:top-nav|brand|operator|sync-status)[a-zA-Z0-9_-]*\s*\{[^}]*\})', text)
for m in matches[:10]:
    print(m)
    print('---')
