with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text = f.read()

start = text.find('<div id="authorPassbookSection"')
end = text.find('<div id="disputesSection"')
pb = text[start:end]

import re
panels = re.findall(r'<div id="(portalPanel_[^"]*)"', pb)
print("Passbook panels:", panels)
