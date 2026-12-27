import sys
sys.stdout.reconfigure(encoding='utf-8')

for path in ['tests/e2e/test_all_tabs.py', 'tests/e2e/test_farmer_dashboard.py']:
    with open(path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    print(f"--- {path} ---")
    for i, l in enumerate(lines):
        if 'userRateSection' in l or 'Rate Chart' in l:
            print(f"  Line {i+1}: {l.strip()}")
