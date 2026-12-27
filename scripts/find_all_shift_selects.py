with open('frontend/author.html', encoding='utf-8') as f:
    text = f.read()

import re
for m in re.finditer(r'<select[^>]*shift[^>]*>[\s\S]*?</select>', text, re.I):
    print(m.group(0))
