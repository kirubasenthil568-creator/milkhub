# scripts/find_bounds.py
with open('frontend/author.html', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    for s in ['id="feed"', 'id="disputesSection"', 'id="authorAiInsightsSection"', 'id="authorProfilesSection"', 'id="authorSettings"']:
        if s in l:
            print(f"{s}: line {i+1}")
