with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text = f.read()

target = '<!-- ===== SIDEBAR ===== -->'
replacement = '<div class="dashboard">\n\n        <!-- ===== SIDEBAR ===== -->'

if target in text:
    if '<div class="dashboard">' not in text:
        text = text.replace(target, replacement, 1)
        with open('frontend/author.html', 'w', encoding='utf-8') as f:
            f.write(text)
        print('Inserted <div class="dashboard"> successfully!')
    else:
        print('Already present')
else:
    print('Target not found')
