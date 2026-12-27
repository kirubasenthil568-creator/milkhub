with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text = f.read()

start = text.find('<div id="authorSettings"')
end = text.find('<div id="payment"')
settings_text = text[start:end]

import re
tabs = re.findall(r'<div id="([^"]+Settings)"', settings_text)
print("Settings tabs:", tabs)
