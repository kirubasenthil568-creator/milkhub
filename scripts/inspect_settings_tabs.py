with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text = f.read()

import re
m1 = re.search(r'<div id="feedSettings"[\s\S]*?(?=<div id="hardwareSettings")', text)
if m1:
    print("=== feedSettings snippet ===")
    print(m1.group(0)[:600].encode('ascii', errors='replace').decode('ascii'))

m2 = re.search(r'<div id="hardwareSettings"[\s\S]*?(?=<div id="securitySettings"|<!-- End Settings|\Z)', text)
if m2:
    print("=== hardwareSettings snippet ===")
    print(m2.group(0)[:600].encode('ascii', errors='replace').decode('ascii'))
