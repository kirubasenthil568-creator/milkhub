import os

for root, dirs, files in os.walk('.'):
    if '.git' in root or '.venv' in root:
        continue
    for fname in files:
        if fname.endswith(('.js', '.html', '.py')):
            p = os.path.join(root, fname)
            try:
                with open(p, 'r', encoding='utf-8', errors='ignore') as fp:
                    for idx, line in enumerate(fp, 1):
                        if any(phrase in line.lower() for phrase in ['errors shown', 'fix the error', 'before saving', 'please fix']):
                            print(f"{p}:{idx}: {line.strip()}", flush=True)
            except Exception:
                pass

