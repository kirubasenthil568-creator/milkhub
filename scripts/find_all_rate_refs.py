with open('frontend/user.html', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = list(re.finditer(r'loadUserRateChart|rate|trend', text, re.I))
print("Found matches in user.html:", len(matches))
for m in matches:
    snippet = text[max(0, m.start()-40):min(len(text), m.end()+60)].replace('\n', ' ')
    if any(k in snippet.lower() for k in ['chart', 'trend', 'rate']):
        print(m.start(), snippet)
