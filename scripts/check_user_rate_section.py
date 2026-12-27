import sys
sys.stdout.reconfigure(encoding='utf-8')

with open('frontend/user.html', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for j in range(510, min(570, len(lines))):
    print(f"{j+1}: {lines[j]}", end="")
