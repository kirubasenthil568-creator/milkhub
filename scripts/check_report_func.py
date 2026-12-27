import sys
sys.stdout.reconfigure(encoding='utf-8')

with open('frontend/script.js', 'r', encoding='utf-8') as f:
    text = f.read()

idx = text.find('Error loading report')
print(text[max(0, idx-1000):min(len(text), idx+300)])
