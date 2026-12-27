with open('frontend/style.css', encoding='utf-8') as f:
    text = f.read()

for query in ['input', 'cell-input', 'select']:
    idx = 0
    while True:
        idx = text.find(query, idx)
        if idx == -1: break
        print(f"found {query} at {idx}:", repr(text[idx:idx+80]))
        idx += len(query)
        if idx > 2000: break
