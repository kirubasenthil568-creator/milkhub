with open('backend/app.py', encoding='utf-8') as f:
    text = f.read()

idx = text.find('def amcu_upload')
print(text[idx:idx+1500])
