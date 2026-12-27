with open('frontend/script.js', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = list(re.finditer(r'Error loading report', text, re.I))
print("Found in script.js:", len(matches))
for m in matches:
    print(m.start(), text[max(0, m.start()-100):min(len(text), m.end()+150)])

with open('frontend/user.html', 'r', encoding='utf-8') as f:
    text2 = f.read()
matches2 = list(re.finditer(r'Error loading report', text2, re.I))
print("Found in user.html:", len(matches2))
for m in matches2:
    print(m.start(), text2[max(0, m.start()-100):min(len(text2), m.end()+150)])
