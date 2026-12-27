with open('frontend/script.js', 'r', encoding='utf-8') as f:
    text = f.read()

target = "let _currentMemberSettled = false;\n"
if target not in text:
    target = "let _currentMemberSettled = false;\r\n"

if target in text:
    text = text.replace(target, "// _currentMemberSettled hoisted to top of passbook module\n", 1)
    with open('frontend/script.js', 'w', encoding='utf-8') as f:
        f.write(text)
    print("Replaced successfully!")
else:
    print("Target not found!")
