with open('frontend/author.html', encoding='utf-8') as f:
    text = f.read()

import re
for m in re.finditer(r'<link[^>]*rel=[\'"]stylesheet[\'"][^>]*>', text):
    print(m.group(0))
