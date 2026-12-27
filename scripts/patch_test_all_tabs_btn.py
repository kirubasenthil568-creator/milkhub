with open("tests/e2e/test_all_tabs.py", "r", encoding="utf-8") as f:
    text = f.read()

text = text.replace('button:has-text(\'Signup\')', '#btnSignup')

with open("tests/e2e/test_all_tabs.py", "w", encoding="utf-8") as f:
    f.write(text)

print("Updated test_all_tabs.py with #btnSignup")
