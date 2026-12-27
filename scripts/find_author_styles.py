with open('frontend/author.html', encoding='utf-8') as f:
    text = f.read()

import re
styles = list(re.finditer(r'<style[\s\S]*?</style>', text))
print("author.html style blocks count:", len(styles))
for i, m in enumerate(styles):
    print(f"Style block {i+1} len: {len(m.group(0))}")
