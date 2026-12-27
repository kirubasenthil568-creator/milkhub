with open('frontend/author.html', encoding='utf-8') as f:
    text = f.read()

import re
for m in re.finditer(r'<input[^>]*type=[\'"]number[\'"][^>]*>', text):
    print(m.group(0))
