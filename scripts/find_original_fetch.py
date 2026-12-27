import os

for root, _, files in os.walk('.'):
    if '.git' in root or '.venv' in root: continue
    for f in files:
        if f.endswith('.html') or f.endswith('.js'):
            p = os.path.join(root, f)
            t = open(p, encoding='utf-8').read()
            if '_originalFetch' in t:
                print(f"File {p}: count={t.count('_originalFetch')}")
