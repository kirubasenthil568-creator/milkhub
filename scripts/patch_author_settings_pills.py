with open("frontend/author.html", "r", encoding="utf-8") as f:
    author_html = f.read()

old_box = """                    <!-- Mini Strength Meter -->
                    <div id="settingsPwdSecurityBox" style="margin-bottom: 14px; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; padding: 10px;">
                      <div class="pwd-strength-meter" style="height: 5px; background: #e2e8f0; border-radius: 3px; overflow: hidden; margin-bottom: 6px;">
                        <div id="settingsPwdStrengthBar" style="height: 100%; width: 0%; background: #ef4444; transition: width 0.3s;"></div>
                      </div>
                      <div style="font-size: 11.5px; color: #64748b; display: flex; justify-content: space-between;">
                        <span>Strength: <strong id="settingsPwdStrengthText">Enter new password</strong></span>
                        <span>Criteria: 8+ chars, letters &amp; numbers</span>
                      </div>
                    </div>"""

new_box = """                    <!-- Mini Strength Meter with All 5 Criteria -->
                    <div id="settingsPwdSecurityBox" style="margin-bottom: 14px; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; padding: 10px;">
                      <div class="pwd-strength-meter" style="height: 5px; background: #e2e8f0; border-radius: 3px; overflow: hidden; margin-bottom: 6px;">
                        <div id="settingsPwdStrengthBar" style="height: 100%; width: 0%; background: #ef4444; transition: width 0.3s;"></div>
                      </div>
                      <div style="font-size: 11.5px; color: #64748b; display: flex; justify-content: space-between; margin-bottom: 6px;">
                        <span>Strength: <strong id="settingsPwdStrengthText">Enter new password</strong></span>
                        <span style="font-size: 11px; color: #64748b;">(All 5 criteria required)</span>
                      </div>
                      <div style="display: flex; flex-wrap: wrap; gap: 4px; font-size: 11px;">
                        <span id="setReqLength" class="pwd-req-item"><i class="fa-solid fa-circle-xmark"></i> 8+ chars</span>
                        <span id="setReqUpper" class="pwd-req-item"><i class="fa-solid fa-circle-xmark"></i> Uppercase (A-Z)</span>
                        <span id="setReqLower" class="pwd-req-item"><i class="fa-solid fa-circle-xmark"></i> Lowercase (a-z)</span>
                        <span id="setReqNumber" class="pwd-req-item"><i class="fa-solid fa-circle-xmark"></i> Number (0-9)</span>
                        <span id="setReqSpecial" class="pwd-req-item"><i class="fa-solid fa-circle-xmark"></i> Special (!@#$)</span>
                      </div>
                    </div>"""

if old_box in author_html:
    author_html = author_html.replace(old_box, new_box, 1)
    print("Updated settingsPwdSecurityBox in author.html")
elif old_box.replace("\r\n", "\n") in author_html.replace("\r\n", "\n"):
    author_html = author_html.replace(old_box.replace("\r\n", "\n"), new_box.replace("\r\n", "\n"), 1)
    print("Updated settingsPwdSecurityBox (normalized) in author.html")
else:
    print("old_box not found in author.html")

with open("frontend/author.html", "w", encoding="utf-8") as f:
    f.write(author_html)

# Now update handleSettingsPasswordInput in frontend/script.js to update the setReq* pills
with open("frontend/script.js", "r", encoding="utf-8") as f:
    script_text = f.read()

old_settings_input = """function handleSettingsPasswordInput(pwd) {
  const bar = document.getElementById("settingsPwdStrengthBar");
  const text = document.getElementById("settingsPwdStrengthText");
  if (!bar || !text) return;

  const lenMet = pwd.length >= 8;
  const upperMet = /[A-Z]/.test(pwd);
  const lowerMet = /[a-z]/.test(pwd);
  const numberMet = /[0-9]/.test(pwd);
  const specialMet = /[^a-zA-Z0-9\\s]/.test(pwd);

  let score = 0;
  if (lenMet) score++;
  if (upperMet) score++;
  if (lowerMet) score++;
  if (numberMet) score++;
  if (specialMet) score++;"""

new_settings_input = """function handleSettingsPasswordInput(pwd) {
  const bar = document.getElementById("settingsPwdStrengthBar");
  const text = document.getElementById("settingsPwdStrengthText");
  if (!bar || !text) return;

  const lenMet = pwd.length >= 8;
  const upperMet = /[A-Z]/.test(pwd);
  const lowerMet = /[a-z]/.test(pwd);
  const numberMet = /[0-9]/.test(pwd);
  const specialMet = /[^a-zA-Z0-9\\s]/.test(pwd);

  const updateSetReq = (id, met, label) => {
    const el = document.getElementById(id);
    if (!el) return;
    if (met) {
      el.className = "pwd-req-item met";
      el.innerHTML = '<i class="fa-solid fa-circle-check"></i> ' + label;
    } else {
      el.className = "pwd-req-item";
      el.innerHTML = '<i class="fa-solid fa-circle-xmark"></i> ' + label;
    }
  };

  updateSetReq("setReqLength", lenMet, "8+ chars");
  updateSetReq("setReqUpper", upperMet, "Uppercase (A-Z)");
  updateSetReq("setReqLower", lowerMet, "Lowercase (a-z)");
  updateSetReq("setReqNumber", numberMet, "Number (0-9)");
  updateSetReq("setReqSpecial", specialMet, "Special (!@#$)");

  let score = 0;
  if (lenMet) score++;
  if (upperMet) score++;
  if (lowerMet) score++;
  if (numberMet) score++;
  if (specialMet) score++;"""

if old_settings_input in script_text:
    script_text = script_text.replace(old_settings_input, new_settings_input, 1)
    print("Updated handleSettingsPasswordInput with pill updates in script.js")
else:
    print("old_settings_input not found in script.js")

with open("frontend/script.js", "w", encoding="utf-8") as f:
    f.write(script_text)

print("Finished updating author.html and script.js")
