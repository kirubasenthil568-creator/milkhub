with open('frontend/index.html', 'r', encoding='utf-8') as f:
    text = f.read()

target = """  </script>
<script src="script.js"></script>
</body>"""

replacement = """  </script>
</body>"""

if target in text:
    text = text.replace(target, replacement, 1)
    with open('frontend/index.html', 'w', encoding='utf-8') as f:
        f.write(text)
    print("Removed duplicate script.js from index.html (LF)!")
elif target.replace('\n', '\r\n') in text:
    text = text.replace(target.replace('\n', '\r\n'), replacement.replace('\n', '\r\n'), 1)
    with open('frontend/index.html', 'w', encoding='utf-8') as f:
        f.write(text)
    print("Removed duplicate script.js from index.html (CRLF)!")
else:
    print("Target not found in index.html!")
