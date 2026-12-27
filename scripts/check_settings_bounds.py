with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text = f.read()

start = text.find('<div id="authorSettings"')
end = text.find('<div id="payment"')
if end == -1:
    end = text.find('<!-- MODALS')

print(f"authorSettings from {start} to {end}, length: {end - start}")
print(text[start:start+1000].encode('ascii', errors='replace').decode('ascii'))
