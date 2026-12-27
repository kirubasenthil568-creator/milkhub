import sys
sys.stdout.reconfigure(encoding='utf-8')
with open('frontend/author.html', encoding='utf-8') as f:
    text = f.read()

idx = text.find('function updateDashboardHome()')
idx2 = text.find('</script>', idx)
print(text[idx:idx2])
