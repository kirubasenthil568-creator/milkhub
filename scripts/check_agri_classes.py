import re

with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text = f.read()

matches = set(re.findall(r'class="[^"]*agri-[^"]*"', text))
for m in sorted(matches):
    print(m)
