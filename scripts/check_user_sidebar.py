import sys
sys.stdout.reconfigure(encoding='utf-8')

with open('frontend/user.html', 'r', encoding='utf-8') as f:
    text = f.read()

idx = text.find('Rate Chart & Trends')
print("idx:", idx)
print(text[max(0, idx-200):min(len(text), idx+300)])
