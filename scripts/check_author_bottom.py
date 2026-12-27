with open('frontend/author.html', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for j in range(3090, min(len(lines), 3105)):
    print(f"{j+1}: {lines[j]}", end="")
