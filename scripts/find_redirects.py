import sys
sys.stdout.reconfigure(encoding='utf-8')
with open('frontend/author.html', encoding='utf-8') as f:
    text = f.read()

for kw in ['location.href', 'location.replace', 'window.location']:
    for idx in range(len(text)):
        if text.startswith(kw, idx):
            print("author.html redirect:", text[idx:idx+100])
