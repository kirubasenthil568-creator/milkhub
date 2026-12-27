import re

with open("frontend/user.html", "r", encoding="utf-8") as f:
    text = f.read()

matches = re.finditer(r'<div id="([^"]+Section)"', text)
for m in matches:
    print(m.group(1), "at character", m.start())

pos = text.find('id="milkSection"')
if pos != -1:
    print("\n--- milkSection snippet ---")
    print(text[pos:pos+1500])
