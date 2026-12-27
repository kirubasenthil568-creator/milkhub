import re

files = ['frontend/author.html', 'frontend/user.html', 'frontend/index.html']
for fn in files:
    with open(fn, 'r', encoding='utf-8') as f:
        content = f.read()
    content = re.sub(r'style\.css\?v=[^"]+', 'style.css?v=20261105_03', content)
    content = re.sub(r'script\.js\?v=[^"]+', 'script.js?v=20261105_03', content)
    with open(fn, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"Bumped cache busters in {fn}")
