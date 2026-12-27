import os

for root, _, files in os.walk('tests'):
    for f in files:
        if f.endswith('.py'):
            p = os.path.join(root, f)
            t = open(p, encoding='utf-8').read()
            if 'userRateSection' in t or 'Rate Chart & Trends' in t:
                print(f"Test file {p}: references rate section")
