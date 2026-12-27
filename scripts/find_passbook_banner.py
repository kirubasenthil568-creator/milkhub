with open('frontend/author.html', encoding='utf-8') as f:
    lines = f.readlines()
for j in range(1060, min(1130, len(lines))):
    print(f"{j+1}: {lines[j]}", end="")
