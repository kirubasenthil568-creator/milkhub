with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text = f.read()

start = text.find('<div id="reportSection"')
end = text.find('<div id="authorPassbookSection"')
rep = text[start:end]
print("Report section length:", len(rep))
print(rep[:1500].encode('ascii', errors='replace').decode('ascii'))
