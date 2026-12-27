with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text = f.read()

start = text.find('id="profilesRequestsPanel"')
print(text[start+1000:start+2500].encode('ascii', errors='replace').decode('ascii'))
