with open('frontend/script.js', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = list(re.finditer(r'createElement\([\'"]script[\'"]\)', text))
print("script.js createElement script:", len(matches))
for m in matches:
    print(text[m.start()-20:m.end()+60])

with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text2 = f.read()
matches2 = list(re.finditer(r'createElement\([\'"]script[\'"]\)', text2))
print("author.html createElement script:", len(matches2))
for m in matches2:
    print(text2[m.start()-20:m.end()+60])
