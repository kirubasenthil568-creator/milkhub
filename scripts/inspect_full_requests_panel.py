with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text = f.read()

start = text.find('id="profilesRequestsPanel"')
end = text.find('</div>\n          </div>\n\n          <div id="authorSettings"')
if end == -1:
    end = text.find('id="authorSettings"')
print(text[start:end].encode('ascii', errors='replace').decode('ascii'))
