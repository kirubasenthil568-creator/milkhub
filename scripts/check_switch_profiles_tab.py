with open('frontend/script.js', 'r', encoding='utf-8') as f:
    text = f.read()

pos = text.find('function switchProfilesTab(')
print(text[pos:pos+1600].encode('ascii', errors='replace').decode('ascii'))
