import re

path = 'frontend/author.html'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

# Match from <!-- CARD 1: MEMBER REQUESTS to right before <!-- CARD 2: PROFILE KYC
pattern = r'(\s*<!-- CARD 1: MEMBER REQUESTS & KYC UPDATES matching profile setting\.png -->[\s\S]*?)(?=\s*<!-- CARD 2: PROFILE KYC)'

match = re.search(pattern, content)
if match:
    new_content = content[:match.start()] + '\n' + content[match.end():]
    new_content = new_content.replace('<!-- CARD 2: PROFILE KYC & ACCOUNT UPDATE REQUESTS matching profile setting.png -->', '<!-- PROFILE KYC & ACCOUNT UPDATE REQUESTS matching profile setting.png -->')
    new_content = new_content.replace('style.css?v=20261106_02', 'style.css?v=20261112_01')
    new_content = new_content.replace('script.js?v=20261106_02', 'script.js?v=20261112_01')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(new_content)
    print("SUCCESS: Removed member request card from author.html")
else:
    print("ERROR: Pattern not found in author.html")
