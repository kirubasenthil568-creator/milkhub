with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text = f.read()

start = text.find('<div id="reportSection"')
end = text.find('<div id="authorPassbookSection"')
print(text[start:end].encode('ascii', errors='replace').decode('ascii'))
