with open('frontend/script.js', encoding='utf-8') as f:
    text = f.read()

idx = text.find('function loadRecentAmcu')
print(text[idx+1400:idx+2300])
