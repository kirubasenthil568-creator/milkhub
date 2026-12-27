with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text = f.read()

start = text.find('<div id="authorPassbookSection"')
end = text.find('<div id="disputesSection"')
pb = text[start:end]
print("Passbook length:", len(pb))
print(pb[:1200].encode('ascii', errors='replace').decode('ascii'))
