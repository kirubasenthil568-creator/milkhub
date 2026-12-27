with open('frontend/author.html', encoding='utf-8') as f:
    text = f.read()

idx = text.find('amcuShift')
if idx != -1:
    print(text[idx-100:idx+400])
else:
    print("amcuShift not found, searching shift in table...")
    for idx2 in range(len(text)):
        if text.startswith('shift', idx2) or text.startswith('Shift', idx2):
            print(text[idx2-30:idx2+70])
            if idx2 > 25000: break
