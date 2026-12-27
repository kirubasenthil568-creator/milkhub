import re
# find milk table in user.html
content = open('frontend/user.html', encoding='utf-8').read()
hits = re.findall(r'id="[^"]*[Mm]ilk[^"]*"', content)
print("Milk IDs in user.html:", hits[:15])
hits2 = re.findall(r'id="[^"]*[Tt]able[^"]*"', content)
print("Table IDs in user.html:", hits2[:15])
