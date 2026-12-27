with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text = f.read()

start = text.find('id="profilesRequestsPanel"')
print(text[start:start+1800].encode('ascii', errors='replace').decode('ascii'))
