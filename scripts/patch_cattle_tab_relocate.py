import re

with open("frontend/author.html", "r", encoding="utf-8") as f:
    html = f.read()

# 1. Add Cattle Register tab to the left of Update Requests
target_tabs = """              <div class="profile-tabs-wrapper">
                <button id="btnProfilesMembers" type="button" onclick="switchProfilesTab('members')" class="profile-tab-btn-active">
                  <i class="fa-solid fa-user-plus"></i> Add User
                </button>
                <button id="btnProfilesRequests" type="button" onclick="switchProfilesTab('requests')" class="profile-tab-btn-inactive">
                  <i class="fa-solid fa-clock-rotate-left"></i> Update Requests
                </button>
              </div>"""

replacement_tabs = """              <div class="profile-tabs-wrapper">
                <button id="btnProfilesMembers" type="button" onclick="switchProfilesTab('members')" class="profile-tab-btn-active">
                  <i class="fa-solid fa-user-plus"></i> Add User
                </button>
                <button id="btnProfilesCattle" type="button" onclick="switchProfilesTab('cattle')" class="profile-tab-btn-inactive btn-cattle-tab">
                  <i class="fa-solid fa-cow"></i> Cattle Register
                </button>
                <button id="btnProfilesRequests" type="button" onclick="switchProfilesTab('requests')" class="profile-tab-btn-inactive">
                  <i class="fa-solid fa-clock-rotate-left"></i> Update Requests
                </button>
              </div>"""

if target_tabs in html:
    html = html.replace(target_tabs, replacement_tabs)
    print("Replaced tabs (exact LF match)")
elif target_tabs.replace("\n", "\r\n") in html:
    html = html.replace(target_tabs.replace("\n", "\r\n"), replacement_tabs.replace("\n", "\r\n"))
    print("Replaced tabs (CRLF match)")
else:
    # regex fallback
    pattern_tabs = r'<div class="profile-tabs-wrapper">.*?<button id="btnProfilesRequests".*?</div>'
    match = re.search(pattern_tabs, html, re.DOTALL)
    if match:
        html = html[:match.start()] + replacement_tabs + html[match.end():]
        print("Replaced tabs (regex match)")
    else:
        print("ERROR: could not find profile-tabs-wrapper in author.html")

# 2. Remove "Open in Cattle Register" button from Member Details Modal
old_btn_in_modal = """                  <button type="button" class="btn-outline" onclick="viewMemberInCattleRegister()" style="font-size:0.8rem; padding:6px 12px; border-color:#2563eb; color:#2563eb;" title="Open this member's cattle in the main Cattle Register table">
                    <i class="fa-solid fa-arrow-up-right-from-square"></i> Open in Cattle Register
                  </button>"""

if old_btn_in_modal in html:
    html = html.replace(old_btn_in_modal + "\n", "")
    print("Removed Open in Cattle Register button from modal (LF)")
elif old_btn_in_modal.replace("\n", "\r\n") in html:
    html = html.replace(old_btn_in_modal.replace("\n", "\r\n") + "\r\n", "")
    print("Removed Open in Cattle Register button from modal (CRLF)")
else:
    pattern_btn = r'<button type="button" class="btn-outline" onclick="viewMemberInCattleRegister\(\)"[^>]*>.*?Open in Cattle Register.*?</button>\s*'
    html, count = re.subn(pattern_btn, "", html, count=1, flags=re.DOTALL)
    print(f"Removed Open in Cattle Register button from modal via regex (count: {count})")

# 3. Bump cache busters to ?v=20261102_14
html = html.replace("style.css?v=20261102_13", "style.css?v=20261102_14")
html = html.replace("script.js?v=20261102_13", "script.js?v=20261102_14")

with open("frontend/author.html", "w", encoding="utf-8") as f:
    f.write(html)

for fn in ["frontend/user.html", "frontend/index.html"]:
    with open(fn, "r", encoding="utf-8") as f:
        c = f.read()
    c = c.replace("style.css?v=20261102_13", "style.css?v=20261102_14")
    c = c.replace("script.js?v=20261102_13", "script.js?v=20261102_14")
    with open(fn, "w", encoding="utf-8") as f:
        f.write(c)

print("Successfully applied Cattle tab relocation and bumped cache busters!")
