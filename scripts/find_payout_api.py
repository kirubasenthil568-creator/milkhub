import sys
sys.stdout.reconfigure(encoding='utf-8')

with open('backend/app.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

print(''.join(lines[8170:8215]))
