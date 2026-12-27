with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text = f.read()

start = text.find('<div id="portalTabMemberPassbook"')
print(text[start:start+2500].encode('ascii', errors='replace').decode('ascii'))
