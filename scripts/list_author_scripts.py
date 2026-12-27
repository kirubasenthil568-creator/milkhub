import sys, re
sys.stdout.reconfigure(encoding='utf-8')
with open('frontend/author.html', encoding='utf-8') as f:
    text = f.read()

for m in re.finditer(r'<script[\s\S]*?</script>', text):
    s = m.group(0)
    print("--- SCRIPT BLOCK (len %d) ---" % len(s))
    print(s[:300])
    if len(s) > 300:
        print("...")
        print(s[-200:])
