with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text = f.read()

start = text.find('<div id="authorPassbookSection"')
end = text.find('<div id="disputesSection"')
pb = text[start:end]

import re
divs = re.findall(r'<div id="([^"]+)"', pb)
print("Passbook divs with id:", divs)
