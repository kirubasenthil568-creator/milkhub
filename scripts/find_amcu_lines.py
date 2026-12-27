with open('frontend/script.js', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if 'amcuUrea' in l or 'amcuStarch' in l or 'amcuDetergent' in l or 'amcuWater' in l:
        print(f"Line {i+1}: {l.strip()}")
