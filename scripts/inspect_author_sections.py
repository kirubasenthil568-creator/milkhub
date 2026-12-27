import re

with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text = f.read()

sections = [m.group(1) for m in re.finditer(r'<div id="(.*?)" class="section', text)]
print("Sections found:", sections)
