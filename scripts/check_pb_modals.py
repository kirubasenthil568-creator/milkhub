with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text = f.read()

start = text.find('<div id="authorPassbookSection"')
end = text.find('<div id="disputesSection"')
pb = text[start:end]

import re
modals_inside = re.findall(r'<div id="([^"]*Modal[^"]*)"', pb)
print("Modals inside authorPassbookSection (if any):", modals_inside)
