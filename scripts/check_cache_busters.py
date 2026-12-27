with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text = f.read()

import re
print("CSS link tags in author.html:")
for m in re.finditer(r'<link[^>]*href="[^"]*style\.css[^"]*"[^>]*>', text):
    print(m.group(0))

print("Script tags in author.html:")
for m in re.finditer(r'<script[^>]*src="[^"]*script\.js[^"]*"[^>]*>', text):
    print(m.group(0))
