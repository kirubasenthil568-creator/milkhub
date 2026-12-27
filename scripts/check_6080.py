import sys
sys.stdout.reconfigure(encoding='utf-8')
with open('frontend/script.js', encoding='utf-8') as f:
    text = f.read()

lines = text.splitlines()
for i in range(6075, 6086):
    print(f"{i+1}: {lines[i]}")
