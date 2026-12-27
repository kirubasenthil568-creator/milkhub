# scripts/close_feed_direct_card.py
with open("frontend/author.html", "r", encoding="utf-8") as f:
    content = f.read()

target = '              </div>\n\n\n            <!-- RECORD & COMPLIANCE EXPORT PANEL -->'
target_crlf = '              </div>\r\n\r\n\r\n            <!-- RECORD & COMPLIANCE EXPORT PANEL -->'

replacement = '              </div>\n            </div>\n\n            <!-- RECORD & COMPLIANCE EXPORT PANEL -->'

if target_crlf in content:
    content = content.replace(target_crlf, replacement.replace('\n', '\r\n'), 1)
    print("Closed feedDirectCard (CRLF)")
elif target in content:
    content = content.replace(target, replacement, 1)
    print("Closed feedDirectCard (LF)")
else:
    print("Target not found directly, checking regex...")
    pattern = r'(<tbody id="feedHistoryTable">[\s\S]*?</table>\s*</div>\s*</div>)(\s*<!-- RECORD & COMPLIANCE EXPORT PANEL -->)'
    m = re.search(pattern, content)
    if m:
        content = content[:m.end(1)] + "\n            </div>\n\n" + content[m.start(2):]
        print("Closed via regex!")

with open("frontend/author.html", "w", encoding="utf-8") as f:
    f.write(content)
print("Updated author.html")
