with open('frontend/author.html', encoding='utf-8') as f:
    text = f.read()

for query in ['Adulteration Tests', 'Added Water', 'amcuWater', 'amcuUrea', 'amcuStarch']:
    idx = text.find(query)
    print(query, "found at", idx)
    if idx != -1:
        print(text[max(0, idx-50):min(len(text), idx+250)])
