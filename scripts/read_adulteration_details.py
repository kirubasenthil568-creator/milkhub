with open('frontend/author.html', encoding='utf-8') as f:
    text = f.read()

idx = text.find('Adulteration Tests:')
print(text[idx-200:idx+1600])
