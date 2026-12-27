with open('frontend/script.js', 'r', encoding='utf-8') as f:
    text = f.read()

for i, line in enumerate(text.splitlines()):
    if 'milkCache' in line:
        print(f"script.js Line {i+1}: {line.strip()}")

with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text2 = f.read()

for i, line in enumerate(text2.splitlines()):
    if 'milkCache' in line:
        print(f"author.html Line {i+1}: {line.strip()}")
