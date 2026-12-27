import sys
sys.stdout.reconfigure(encoding='utf-8')
with open('frontend/author.html', encoding='utf-8') as f:
    text = f.read()

lines = text.splitlines()
for i in range(2995, min(3040, len(lines))):
    print(f"{i+1}: {lines[i]}")
