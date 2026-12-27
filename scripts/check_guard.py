import sys
sys.stdout.reconfigure(encoding='utf-8')
with open('frontend/author.html', encoding='utf-8') as f:
    text = f.read()

idx = text.find('window.location.replace("index.html")')
print(text[max(0, idx-400):min(len(text), idx+300)])
