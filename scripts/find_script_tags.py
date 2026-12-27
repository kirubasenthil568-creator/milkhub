import sys
sys.stdout.reconfigure(encoding='utf-8')
with open('frontend/author.html', encoding='utf-8') as f:
    text = f.read()

for idx in range(len(text)):
    if text.startswith('script.js', idx):
        print("  found at index", idx, repr(text[max(0, idx-30):idx+40]))
