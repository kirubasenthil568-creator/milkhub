with open('frontend/style.css', encoding='utf-8') as f:
    text = f.read()

idx = 9406
print(text[idx-100:idx+400])
