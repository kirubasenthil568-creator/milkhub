import re

for path in ['frontend/author.html', 'frontend/user.html', 'frontend/index.html']:
    with open(path, 'r', encoding='utf-8') as f:
        html = f.read()
    html = re.sub(r'script\.js\?v=[^\"]+', 'script.js?v=20261102_10', html)
    html = re.sub(r'style\.css\?v=[^\"]+', 'style.css?v=20261102_10', html)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(html)
print('Bumped cache busters to 20261102_10')
