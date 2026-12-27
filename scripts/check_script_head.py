import sys
sys.stdout.reconfigure(encoding='utf-8')
with open('frontend/script.js', encoding='utf-8') as f:
    text = f.read()

lines = text.splitlines()
for i in range(0, min(50, len(lines))):
    print(f"{i+1}: {lines[i]}")
