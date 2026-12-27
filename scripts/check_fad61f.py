with open('frontend/style.css', encoding='utf-8') as f:
    text = f.read()

idx = text.find('.auto-style-fad61f')
print(text[idx-20:idx+300])
