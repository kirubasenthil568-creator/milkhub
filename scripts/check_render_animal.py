with open('frontend/script.js', 'r', encoding='utf-8') as f:
    text = f.read()

pos = text.find('function renderAnimalCardHtml(')
if pos != -1:
    print(text[pos:pos+2000].encode('ascii', errors='replace').decode('ascii'))
else:
    print('renderAnimalCardHtml NOT FOUND!')
