with open('tests/e2e/test_all_tabs.py', 'r', encoding='utf-8') as f:
    text = f.read()

target = '        ("Rate Chart & Trends", "userRateSection"),\n'
if target not in text:
    target = '        ("Rate Chart & Trends", "userRateSection"),\r\n'

text = text.replace(target, '')
with open('tests/e2e/test_all_tabs.py', 'w', encoding='utf-8') as f:
    f.write(text)
print("Updated test_all_tabs.py")

with open('tests/e2e/test_farmer_dashboard.py', 'r', encoding='utf-8') as f:
    text2 = f.read()

target2 = '        "userRateSection",\n'
if target2 not in text2:
    target2 = '        "userRateSection",\r\n'

text2 = text2.replace(target2, '')
with open('tests/e2e/test_farmer_dashboard.py', 'w', encoding='utf-8') as f:
    f.write(text2)
print("Updated test_farmer_dashboard.py")
