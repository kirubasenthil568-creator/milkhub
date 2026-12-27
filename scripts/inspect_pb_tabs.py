with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text = f.read()

start = text.find('<div id="authorPassbookSection"')
end = text.find('<div id="disputesSection"')
pb = text[start:end]
import re
print("Tabs found:")
for btn in re.findall(r'<button[^>]*class="[^"]*portal-tab[^"]*"[^>]*>[\s\S]*?</button>', pb):
    print(" - ", re.sub(r'\s+', ' ', btn))
