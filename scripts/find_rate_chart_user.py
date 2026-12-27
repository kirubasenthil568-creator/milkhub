with open('frontend/user.html', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = list(re.finditer(r'Rate Chart[^\n<]*', text, re.I))
print("Found matches in user.html:", len(matches))
for m in matches:
    print(m.start(), text[max(0, m.start()-50):min(len(text), m.end()+150)])
