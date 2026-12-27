import sys
sys.stdout.reconfigure(encoding='utf-8')
with open('frontend/script.js', encoding='utf-8') as f:
    text = f.read()
idx = text.find('function showSection')
print("script.js showSection:", text[idx:idx+500])

with open('frontend/author.html', encoding='utf-8') as f:
    text2 = f.read()
idx2 = text2.find('function showSection')
print("author.html showSection:", text2[idx2:idx2+500])
