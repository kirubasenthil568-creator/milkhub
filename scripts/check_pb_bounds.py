with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text = f.read()

start = text.find('<div id="authorPassbookSection"')
end = text.find('<div id="disputesSection"')
print(f"authorPassbookSection starts at {start}, ends at {end}, length: {end - start}")
