with open('frontend/author.html', encoding='utf-8') as f:
    text = f.read()

for cls in ['auto-style-fad61f', 'auto-style-181462', 'auto-style-e930ac', 'auto-style-37e43d']:
    idx = text.find('.' + cls)
    if idx != -1:
        print(text[idx:idx+200])
