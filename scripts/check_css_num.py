with open('frontend/style.css', encoding='utf-8') as f:
    text = f.read()

idx = text.find('input[type="number"]')
print(text[idx-50:idx+250])
