import sys
sys.stdout.reconfigure(encoding='utf-8')

with open('frontend/user.html', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if 'userRateSection' in l or 'Rate Chart' in l or 'loadUserRateChart' in l:
        print(f"Line {i+1}: {l.strip()}")
