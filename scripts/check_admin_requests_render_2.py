with open('frontend/script.js', 'r', encoding='utf-8') as f:
    text = f.read()

pos = text.find('function loadAdminRequests(')
print(text[pos+3000:pos+5000].encode('ascii', errors='replace').decode('ascii'))
