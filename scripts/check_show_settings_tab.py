with open('frontend/script.js', 'r', encoding='utf-8') as f:
    text = f.read()

pos = text.find('function showSettingsTab(')
print(text[pos:pos+1000].encode('ascii', errors='replace').decode('ascii'))
