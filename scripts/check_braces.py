with open('frontend/script.js', 'r', encoding='utf-8') as f:
    text = f.read()

idx = text.find('function setMemberSettlementStatus')
# count braces before idx
open_b = text[:idx].count('{')
close_b = text[:idx].count('}')
print("Open braces before function:", open_b, "Close braces:", close_b, "Difference:", open_b - close_b)
