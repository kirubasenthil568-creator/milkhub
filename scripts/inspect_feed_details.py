with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text = f.read()

import re
for pid in ['feedOrdersCard', 'feedRecordCard']:
    m = re.search(rf'<div id="{pid}"[\s\S]*?(?=<div id="feed|\Z)', text)
    if m:
        print(f"=== {pid} ===")
        print(m.group(0)[:600].encode('ascii', errors='replace').decode('ascii'))
