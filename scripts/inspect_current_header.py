with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text = f.read()

start = text.find('<header class="enterprise-top-nav">')
end = text.find('</header>') + 9
print(text[start:end])
