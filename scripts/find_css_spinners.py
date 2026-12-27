import os

for root, _, files in os.walk('frontend'):
    for f in files:
        if f.endswith('.css') or f.endswith('.html'):
            p = os.path.join(root, f)
            t = open(p, encoding='utf-8').read()
            if 'spin-button' in t or 'appearance' in t:
                print(f"File {p}: has spin-button or appearance")
