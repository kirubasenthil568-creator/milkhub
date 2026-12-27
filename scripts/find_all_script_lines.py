import sys
sys.stdout.reconfigure(encoding='utf-8')
with open('frontend/author.html', encoding='utf-8') as f:
    text = f.read()

for i, line in enumerate(text.splitlines()):
    if '<script' in line:
        print(f"Line {i+1}: {line}")
