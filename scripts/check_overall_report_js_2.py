with open('frontend/script.js', 'r', encoding='utf-8') as f:
    text = f.read()

pos = text.find('function loadAuthorOverallReport(')
if pos != -1:
    print(text[pos+2000:pos+4000].encode('ascii', errors='replace').decode('ascii'))
