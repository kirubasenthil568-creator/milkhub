with open('frontend/script.js', encoding='utf-8') as f:
    text = f.read()

idx = text.find('_currentMemberSettled = false')
idx2 = text.find('_currentMemberSettled = false', idx+1)
print("first:", repr(text[idx-30:idx+50]))
print("second:", repr(text[idx2-30:idx2+50]))
