with open('frontend/script.js', encoding='utf-8') as f:
    text = f.read()

idx = text.find('function loadRecentAmcu')
if idx != -1:
    print(text[idx:idx+800])
