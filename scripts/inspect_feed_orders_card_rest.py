with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text = f.read()

import re
m = re.search(r'<div id="feedOrdersCard"[\s\S]*?(?=<div id="feedExcelCard")', text)
if m:
    print(m.group(0)[1000:].encode('ascii', errors='replace').decode('ascii'))
