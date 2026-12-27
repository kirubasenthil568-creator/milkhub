import sys
sys.stdout.reconfigure(encoding='utf-8')

with open('tests/e2e/test_all_tabs.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for j in range(95, 115):
    if j < len(lines):
        print(f"{j+1}: {lines[j]}", end="")
