import sys
sys.stdout.reconfigure(encoding='utf-8')
with open('frontend/author.html', encoding='utf-8') as f:
    lines = f.readlines()
for i, l in enumerate(lines):
    if 'payoutStatusBanner' in l:
        print(f"Line {i+1}: {l.strip()}")
        for j in range(max(0, i-5), min(i+25, len(lines))):
            print(f"{j+1}: {lines[j]}", end="")
        break
