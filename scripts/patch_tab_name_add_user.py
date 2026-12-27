with open("frontend/author.html", "r", encoding="utf-8") as f:
    text = f.read()

target = """<button id="btnProfilesMembers" type="button" onclick="switchProfilesTab('members')" class="profile-tab-btn-active">
                  <i class="fa-solid fa-users"></i> Member Directory &amp; Add User
                </button>"""

replacement = """<button id="btnProfilesMembers" type="button" onclick="switchProfilesTab('members')" class="profile-tab-btn-active">
                  <i class="fa-solid fa-user-plus"></i> Add User
                </button>"""

if target in text:
    text = text.replace(target, replacement)
    print("Replaced LF version")
elif target.replace("\n", "\r\n") in text:
    text = text.replace(target.replace("\n", "\r\n"), replacement.replace("\n", "\r\n"))
    print("Replaced CRLF version")
else:
    import re
    p = r'<button id="btnProfilesMembers"[^>]*>.*?Member Directory &amp; Add User.*?</button>'
    m = re.search(p, text, re.DOTALL)
    if m:
        text = text[:m.start()] + replacement + text[m.end():]
        print("Replaced regex version")
    else:
        print("Could not find target in author.html")

# Bump cache buster
text = text.replace("style.css?v=20261102_12", "style.css?v=20261102_13")
text = text.replace("script.js?v=20261102_12", "script.js?v=20261102_13")

with open("frontend/author.html", "w", encoding="utf-8") as f:
    f.write(text)

for fn in ["frontend/user.html", "frontend/index.html"]:
    with open(fn, "r", encoding="utf-8") as f:
        c = f.read()
    c = c.replace("style.css?v=20261102_12", "style.css?v=20261102_13")
    c = c.replace("script.js?v=20261102_12", "script.js?v=20261102_13")
    with open(fn, "r+", encoding="utf-8") as f:
        f.seek(0)
        f.write(c)
        f.truncate()

print("Successfully updated tab to 'Add User' and bumped cache busters!")
