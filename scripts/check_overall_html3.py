import sys
sys.stdout.reconfigure(encoding='utf-8')
with open('frontend/author.html', encoding='utf-8') as f:
    text = f.read()

idx = text.find('id="portalTabOverallReport"')
print(text[idx+2600:idx+3800])
