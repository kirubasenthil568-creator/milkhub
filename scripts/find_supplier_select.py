import sys
sys.stdout.reconfigure(encoding='utf-8')
with open('frontend/script.js', encoding='utf-8') as f:
    text = f.read()

for i, line in enumerate(text.splitlines()):
    if 'authorPassbookSupplierSelect' in line:
        print(f"Line {i+1}: {line.strip()}")
