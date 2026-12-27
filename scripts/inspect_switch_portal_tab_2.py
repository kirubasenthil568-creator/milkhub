with open('frontend/script.js', 'r', encoding='utf-8') as f:
    text = f.read()

pos = text.find('function switchPortalTab(')
if pos != -1:
    print(text[pos+1500:pos+3000].encode('ascii', errors='replace').decode('ascii'))
