import os

for root, _, files in os.walk('frontend'):
    for f in files:
        p = os.path.join(root, f)
        try:
            t = open(p, encoding='utf-8').read()
            if 'PRODUCTION_FALLBACK_URL' in t:
                print(f"File {p}: occurrences={t.count('PRODUCTION_FALLBACK_URL')}")
        except Exception:
            pass
