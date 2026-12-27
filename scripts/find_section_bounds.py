import sys
sys.stdout.reconfigure(encoding='utf-8')

with open('frontend/user.html', 'r', encoding='utf-8') as f:
    lines = f.readlines()

in_section = False
start_l = 0
for i, l in enumerate(lines):
    if 'id="userRateSection"' in l:
        in_section = True
        start_l = i + 1
        print(f"Start Line {start_l}: {l.strip()}")
    elif in_section:
        if '<div id="' in l and 'class="section' in l:
            print(f"Next section at Line {i+1}: {l.strip()}")
            print(f"userRateSection ends at Line {i}")
            break
