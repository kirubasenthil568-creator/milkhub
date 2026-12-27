import sys
sys.stdout.reconfigure(encoding='utf-8')
with open('frontend/script.js', encoding='utf-8') as f:
    text = f.read()

idx = text.find('payoutSettlementBarOption')
idx2 = text.find('payoutSettlementBarOption', idx+1)
print(text[idx2-50:idx2+600])
