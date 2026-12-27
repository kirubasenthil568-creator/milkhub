import sys
sys.stdout.reconfigure(encoding='utf-8')
with open('frontend/script.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for j in range(6360, min(len(lines), 6430)):
    print(f"{j+1}: {lines[j]}", end="")
