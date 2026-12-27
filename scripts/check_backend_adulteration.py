with open('backend/app.py', encoding='utf-8') as f:
    text = f.read()

for q in ['adulteration_urea', 'adulteration_water', 'amcu_upload']:
    idx = text.find(q)
    print(q, "at", idx)
    if idx != -1:
        print(text[max(0, idx-50):min(len(text), idx+300)])
