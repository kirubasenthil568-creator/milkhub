with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text = f.read()

target = '<div id="authorAnimalsGrid"'
replacement = '<div id="cattleMemberFilterNotice" style="display:none; margin: 10px 0 14px 0;"></div>\n\n                <div id="authorAnimalsGrid"'

if target in text:
    text = text.replace(target, replacement, 1)
    with open('frontend/author.html', 'w', encoding='utf-8') as f:
        f.write(text)
    print("Added cattleMemberFilterNotice to author.html successfully!")
else:
    print("Target not found in author.html!")
