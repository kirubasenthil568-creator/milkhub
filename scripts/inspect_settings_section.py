with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text = f.read()

start = text.find('<div id="authorSettings"')
end = text.find('<div id="payment"')
if end == -1:
    end = text.find('</main>') or text.find('<!-- MODALS')
st = text[start:end]
print("Settings length:", len(st))
print(st[:1000].encode('ascii', errors='replace').decode('ascii'))
