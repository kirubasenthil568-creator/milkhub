import sys
sys.stdout.reconfigure(encoding='utf-8')

with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text = f.read()

idx = text.find('id="portalTabSettlement"')
print(text[idx+2500:idx+6500])
