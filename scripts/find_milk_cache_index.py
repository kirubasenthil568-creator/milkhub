with open('frontend/index.html', 'r', encoding='utf-8') as f:
    text = f.read()

for i, line in enumerate(text.splitlines()):
    if 'milkCache' in line:
        print(f"index.html Line {i+1}: {line.strip()}")
