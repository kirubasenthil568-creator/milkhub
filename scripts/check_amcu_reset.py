with open('frontend/script.js', encoding='utf-8') as f:
    text = f.read()

lines = text.splitlines()
for i in range(22015, 22055):
    if i < len(lines):
        print(f"{i+1}: {lines[i]}")
