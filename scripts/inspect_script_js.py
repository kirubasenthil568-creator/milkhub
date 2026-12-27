import sys
sys.stdout.reconfigure(encoding='utf-8')

with open('frontend/script.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if 'downloadAuthorPassbookPDF' in line:
        print(f"downloadAuthorPassbookPDF Line {i}:")
        print(''.join(lines[i:i+60]))
        print("="*40)
