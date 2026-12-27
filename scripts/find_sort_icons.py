with open('frontend/author.html', encoding='utf-8') as f:
    text = f.read()

import re
matches = list(re.finditer(r'fa-sort[^\s"\'<]*', text))
print("fa-sort matches:", len(matches))
for m in matches:
    print(m.group(0))
