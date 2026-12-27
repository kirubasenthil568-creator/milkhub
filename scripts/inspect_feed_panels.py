with open('frontend/author.html', 'r', encoding='utf-8') as f:
    text = f.read()

start = text.find('<div id="feed"')
end = text.find('<div id="reportSection"')
feed_content = text[start:end]

import re
panels = re.findall(r'<div id="(feed[^"]*)"', feed_content)
print("Feed panels:", panels)
