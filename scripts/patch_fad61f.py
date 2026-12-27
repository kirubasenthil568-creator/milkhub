with open('frontend/style.css', encoding='utf-8') as f:
    text = f.read()

target = ".auto-style-fad61f { width: 90px; height: 26px; padding: 2px 6px; }"
replacement = ".auto-style-fad61f { width: 96px; min-width: 96px; height: 26px; padding: 2px 6px; }"

if target in text:
    text = text.replace(target, replacement, 1)
    with open('frontend/style.css', 'w', encoding='utf-8') as f:
        f.write(text)
    print("Updated auto-style-fad61f in style.css!")
else:
    print("Target auto-style-fad61f not found in style.css")
