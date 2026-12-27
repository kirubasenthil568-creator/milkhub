with open('frontend/author.html', encoding='utf-8') as f:
    text = f.read()

idx = text.find('id="reportShift"')
if idx != -1:
    print(text[idx-50:idx+400])
