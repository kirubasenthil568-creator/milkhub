with open('frontend/script.js', 'r', encoding='utf-8') as f:
    text = f.read()

idx = text.find('function setMemberSettlementStatus')
# search backwards for function
lines = text[:idx].splitlines()
for j in range(len(lines)-60, len(lines)):
    print(f"{j+1}: {lines[j]}")
