with open("frontend/author.html", "r", encoding="utf-8") as f:
    html = f.read()

# 1. Update farmer registration password input
old_nav_pwd = '<input id="nav_pwd" type="password" placeholder="Password" class="auto-style-d72008" />'
new_nav_pwd = """<div class="pwd-input-wrap auto-style-d72008" style="padding:0; display:flex; align-items:center; background:#fff; border:1px solid #cbd5e1; border-radius:6px; overflow:hidden;">
                      <input id="nav_pwd" type="password" placeholder="Password (min 8 chars)" style="border:none; outline:none; flex:1; height:38px; padding:0 10px;" />
                      <button type="button" class="password-toggle-btn" onclick="togglePasswordVisibility('nav_pwd', this)" title="Show/Hide Password" style="position:static; transform:none; padding:6px 8px;"><i class="fa-solid fa-eye"></i></button>
                      <button type="button" class="btn-suggest-pwd-mini" onclick="generateSecurePassword('nav_pwd')" title="Suggest Secure Password"><i class="fa-solid fa-wand-magic-sparkles"></i> Suggest</button>
                    </div>"""

if old_nav_pwd in html:
    html = html.replace(old_nav_pwd, new_nav_pwd, 1)
    print("Updated nav_pwd input with toggle and suggest button")
else:
    print("old_nav_pwd not found")

# 2. Add Account Security & Change Password Card in #profileSettings
old_profile_end = """                      <button id="btnSaveCenterSettings" type="button" class="btn-success auto-style-5a8867" onclick="saveCenterSettings()">
                        <i class="fa-solid fa-floppy-disk"></i> Save Cap
                      </button>
                    </div>
                  </div>
                </div>
              </div>"""

new_profile_end = """                      <button id="btnSaveCenterSettings" type="button" class="btn-success auto-style-5a8867" onclick="saveCenterSettings()">
                        <i class="fa-solid fa-floppy-disk"></i> Save Cap
                      </button>
                    </div>
                  </div>

                  <!-- Security & Change Password Card -->
                  <div class="settings-card" style="margin-top: 20px; background: #fff; border: 1px solid var(--border); border-radius: 8px; padding: 18px;">
                    <h4 style="margin: 0 0 14px 0; font-size: 1rem; color: #1e293b; display: flex; align-items: center; gap: 8px;">
                      <i class="fa-solid fa-shield-halved" style="color: #2563eb;"></i> Account Security &amp; Password
                    </h4>
                    <div id="authorPwdChangeMsg" style="display:none; padding: 8px 12px; border-radius: 6px; font-size: 13px; margin-bottom: 12px;"></div>
                    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; margin-bottom: 14px;">
                      <div class="pwd-field-container">
                        <label style="font-size: 12px; font-weight: 600; color: #475569; display: block; margin-bottom: 4px;">Current Password</label>
                        <div style="position: relative;">
                          <input id="authorCurrentPassword" type="password" placeholder="Enter current password" style="width: 100%; height: 38px; padding-right: 36px;" />
                          <button type="button" class="password-toggle-btn" onclick="togglePasswordVisibility('authorCurrentPassword', this)"><i class="fa-solid fa-eye"></i></button>
                        </div>
                      </div>
                      <div class="pwd-field-container">
                        <label style="font-size: 12px; font-weight: 600; color: #475569; display: block; margin-bottom: 4px;">New Password</label>
                        <div style="position: relative;">
                          <input id="authorNewPassword" type="password" placeholder="Min 8 chars, letters & numbers" oninput="handleSettingsPasswordInput(this.value)" style="width: 100%; height: 38px; padding-right: 36px;" />
                          <button type="button" class="password-toggle-btn" onclick="togglePasswordVisibility('authorNewPassword', this)"><i class="fa-solid fa-eye"></i></button>
                        </div>
                      </div>
                      <div class="pwd-field-container">
                        <label style="font-size: 12px; font-weight: 600; color: #475569; display: block; margin-bottom: 4px;">Confirm New Password</label>
                        <div style="position: relative;">
                          <input id="authorConfirmPassword" type="password" placeholder="Re-enter new password" style="width: 100%; height: 38px; padding-right: 36px;" />
                          <button type="button" class="password-toggle-btn" onclick="togglePasswordVisibility('authorConfirmPassword', this)"><i class="fa-solid fa-eye"></i></button>
                        </div>
                      </div>
                    </div>

                    <!-- Mini Strength Meter -->
                    <div id="settingsPwdSecurityBox" style="margin-bottom: 14px; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; padding: 10px;">
                      <div class="pwd-strength-meter" style="height: 5px; background: #e2e8f0; border-radius: 3px; overflow: hidden; margin-bottom: 6px;">
                        <div id="settingsPwdStrengthBar" style="height: 100%; width: 0%; background: #ef4444; transition: width 0.3s;"></div>
                      </div>
                      <div style="font-size: 11.5px; color: #64748b; display: flex; justify-content: space-between;">
                        <span>Strength: <strong id="settingsPwdStrengthText">Enter new password</strong></span>
                        <span>Criteria: 8+ chars, letters &amp; numbers</span>
                      </div>
                    </div>

                    <button type="button" class="btn-primary" onclick="changeAuthorPassword()" style="height: 38px; padding: 0 18px; font-size: 13px;">
                      <i class="fa-solid fa-key"></i> Update Password
                    </button>
                  </div>
                </div>
              </div>"""

if old_profile_end in html:
    html = html.replace(old_profile_end, new_profile_end, 1)
    print("Added Account Security & Change Password card to authorSettings")
else:
    # Try normalized newlines
    old_norm = old_profile_end.replace("\r\n", "\n")
    html_norm = html.replace("\r\n", "\n")
    if old_norm in html_norm:
        html = html_norm.replace(old_norm, new_profile_end.replace("\r\n", "\n"), 1)
        print("Added Account Security & Change Password card to authorSettings (normalized)")
    else:
        print("old_profile_end not found")

with open("frontend/author.html", "w", encoding="utf-8") as f:
    f.write(html)
