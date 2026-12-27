files = ['frontend/author.html', 'frontend/author_signup.html', 'frontend/index.html', 'frontend/user.html']
for p in files:
    with open(p, 'rb') as f:
        data = f.read()
    data = data.replace(b'src="script.js"', b'src="script.js?v=20261030_01"')
    with open(p, 'wb') as f:
        f.write(data)
    print('Updated', p)
