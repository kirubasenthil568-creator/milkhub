with open('frontend/script.js', encoding='utf-8') as f:
    text = f.read()

for query in ['amcuUrea', 'urea', 'starch', 'detergent', 'amcuShift']:
    idx = 0
    found = 0
    while True:
        idx = text.find(query, idx)
        if idx == -1 or found >= 5: break
        print(f"script.js {query} at {idx}:", repr(text[idx-20:idx+80]))
        idx += len(query)
        found += 1
