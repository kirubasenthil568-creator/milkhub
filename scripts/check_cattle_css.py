with open('frontend/style.css', 'r', encoding='utf-8') as f:
    text = f.read()

for c in ['cattle-register-header-card', 'badge-head-count', 'cattle-cards-grid', 'cattle-select-filter', 'btn-register-animal-top']:
    print(c, 'in style.css:', c in text)
