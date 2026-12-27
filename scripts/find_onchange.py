import sys
sys.stdout.reconfigure(encoding='utf-8')
with open('frontend/script.js', encoding='utf-8') as f:
    text = f.read()

idx = text.find('function onPassbookMemberChange')
print("onPassbookMemberChange index:", idx)
if idx != -1:
    print(text[idx:idx+400])
