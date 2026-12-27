with open('frontend/user.html', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = list(re.finditer(r'userRateSection', text))
print("Found userRateSection in user.html:", len(matches))
for m in matches:
    print(m.start(), text[max(0, m.start()-60):min(len(text), m.end()+120)])

with open('frontend/script.js', 'r', encoding='utf-8') as f:
    text2 = f.read()
matches2 = list(re.finditer(r'userRateSection', text2))
print("Found userRateSection in script.js:", len(matches2))
for m in matches2:
    print(m.start(), text2[max(0, m.start()-60):min(len(text2), m.end()+120)])
