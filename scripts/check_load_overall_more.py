import sys
sys.stdout.reconfigure(encoding='utf-8')
with open('frontend/script.js', encoding='utf-8') as f:
    text = f.read()

idx = text.find('function loadAuthorOverallReport')
print(text[idx+1400:idx+2400])
