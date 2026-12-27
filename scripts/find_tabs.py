import sys
sys.stdout.reconfigure(encoding='utf-8')
with open('frontend/author.html', encoding='utf-8') as f:
    lines = f.readlines()
for i, l in enumerate(lines):
    if 'portalTab' in l or 'switchPortalTab' in l:
        print(f"{i+1}: {l.strip()}")
