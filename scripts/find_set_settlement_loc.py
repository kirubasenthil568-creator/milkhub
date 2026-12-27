with open('frontend/script.js', 'r', encoding='utf-8') as f:
    text = f.read()

idx = text.find('function setMemberSettlementStatus')
print("setMemberSettlementStatus index:", idx)
if idx != -1:
    print(text[idx-50:idx+300])
