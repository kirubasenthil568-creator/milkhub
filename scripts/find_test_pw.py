import os, re
for root, _, files in os.walk('tests'):
    for f in files:
        if f.endswith('.py'):
            p = os.path.join(root, f)
            t = open(p, encoding='utf-8').read()
            for m in re.finditer(r'author_login|password', t):
                print(f, t[max(0, m.start()-40):min(len(t), m.end()+40)])
