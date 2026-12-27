with open('frontend/script.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for j in range(5040, 5100):
    print(f"{j+1}: {lines[j].strip()[:90]}")
