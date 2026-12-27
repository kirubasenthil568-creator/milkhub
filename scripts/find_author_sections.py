import sys
sys.stdout.reconfigure(encoding='utf-8')
import re

with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text = f.read()

sections = re.findall(r'<div\s+id="([^"]+)"\s+class="[^"]*section[^"]*"', text)
print('Sections in author.html:', sections)
