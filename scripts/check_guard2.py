import sys
sys.stdout.reconfigure(encoding='utf-8')
with open('frontend/author.html', encoding='utf-8') as f:
    text = f.read()

idx = text.find('fetch(`${API}/get_author_profile/')
print(text[idx:idx+600])
