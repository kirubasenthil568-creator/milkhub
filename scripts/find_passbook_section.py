with open('frontend/author.html', encoding='utf-8') as f:
    lines = f.readlines()
for i, l in enumerate(lines):
    if 'authorPassbookSection' in l:
        print(f"Line {i+1}: {l}")
        for j in range(i, min(i+40, len(lines))):
            print(f"{j+1}: {lines[j]}", end="")
        break
