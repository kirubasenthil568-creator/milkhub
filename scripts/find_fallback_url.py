import sys
sys.stdout.reconfigure(encoding='utf-8')
with open('frontend/script.js', encoding='utf-8') as f:
    text = f.read()

count = text.count('PRODUCTION_FALLBACK_URL')
print("script.js occurrences of PRODUCTION_FALLBACK_URL:", count)
for idx in range(len(text)):
    if text.startswith('PRODUCTION_FALLBACK_URL', idx):
        print("  found at index", idx, repr(text[max(0, idx-40):idx+50]))

with open('frontend/author.html', encoding='utf-8') as f:
    text2 = f.read()
count2 = text2.count('PRODUCTION_FALLBACK_URL')
print("author.html occurrences of PRODUCTION_FALLBACK_URL:", count2)
for idx in range(len(text2)):
    if text2.startswith('PRODUCTION_FALLBACK_URL', idx):
        print("  found at index", idx, repr(text2[max(0, idx-40):idx+50]))
