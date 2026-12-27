import sys
sys.stdout.reconfigure(encoding='utf-8')

with open('frontend/author.html', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if 'id="authorPassbookSupplierSelect"' in line:
        print(f"Supplier Select Line {i}:")
        print(''.join(lines[max(0, i-5):min(len(lines), i+25)]))
        print("="*40)
    elif 'id="portalTabLedger"' in line:
        print(f"portalTabLedger Line {i}:")
        print(''.join(lines[i:i+20]))
        print("="*40)
    elif 'id="ovReportFilterSelect"' in line:
        print(f"ovReportFilterSelect Line {i}:")
        print(''.join(lines[max(0, i-5):min(len(lines), i+30)]))
        print("="*40)
