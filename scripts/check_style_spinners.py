with open('frontend/style.css', encoding='utf-8') as f:
    text = f.read()

lines = text.splitlines()
for i in range(len(lines)):
    if 'input[type="number"]' in lines[i]:
        for j in range(max(0, i-5), min(len(lines), i+20)):
            print(f"{j+1}: {lines[j]}")
        break
