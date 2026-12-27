with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text = f.read()

start = text.find('<div id="feed"')
end = text.find('<div id="reportSection"')
print(f"feed length: {end - start}")
print(text[start:start+1200])
