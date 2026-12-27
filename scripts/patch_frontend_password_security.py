# Patch frontend/index.html with password toggle
with open("frontend/index.html", "r", encoding="utf-8") as f:
    html = f.read()

# Replace css
old_css = """    .login-input-group { position: relative; margin-bottom: 14px; }
    .login-input-group i { position: absolute; left: 14px; top: 50%; transform: translateY(-50%); color: var(--muted); font-size: 0.9rem; pointer-events: none; }
    .login-input-group input { padding-left: 40px; max-width: 100%; width: 100%; height: 46px; border-radius: 10px; }"""

new_css = """    .login-input-group { position: relative; margin-bottom: 14px; }
    .login-input-group i.input-icon { position: absolute; left: 14px; top: 50%; transform: translateY(-50%); color: var(--muted); font-size: 0.9rem; pointer-events: none; }
    .login-input-group input { padding-left: 40px; padding-right: 42px; max-width: 100%; width: 100%; height: 46px; border-radius: 10px; }
    .login-pwd-toggle { position: absolute; right: 10px; top: 50%; transform: translateY(-50%); background: transparent; border: none; color: var(--muted); cursor: pointer; padding: 8px; font-size: 0.95rem; display: flex; align-items: center; justify-content: center; z-index: 2; transition: color 0.15s; }
    .login-pwd-toggle:hover { color: var(--primary, #1e40af); }"""

html = html.replace(old_css.replace("\r\n", "\n"), new_css.replace("\r\n", "\n"))
html = html.replace(old_css, new_css)

# Replace inputs
old_inputs = """          <div class="login-input-group">
            <i class="fa-solid fa-mobile-screen-button"></i>
            <input id="login_credential" placeholder="Phone / Email" type="text" autocomplete="username"
              onkeydown="if(event.key==='Enter') document.getElementById('login_pass').focus()" />
          </div>

          <div class="login-input-group">
            <i class="fa-solid fa-lock"></i>
            <input id="login_pass" type="password" placeholder="Password" autocomplete="current-password" />
          </div>"""

new_inputs = """          <div class="login-input-group">
            <i class="fa-solid fa-mobile-screen-button input-icon"></i>
            <input id="login_credential" placeholder="Phone / Email" type="text" autocomplete="username"
              onkeydown="if(event.key==='Enter') document.getElementById('login_pass').focus()" />
          </div>

          <div class="login-input-group">
            <i class="fa-solid fa-lock input-icon"></i>
            <input id="login_pass" type="password" placeholder="Password" autocomplete="current-password" />
            <button type="button" class="login-pwd-toggle" onclick="togglePasswordVisibility('login_pass', this)" title="Show/Hide password" aria-label="Toggle password visibility">
              <i class="fa-solid fa-eye"></i>
            </button>
          </div>"""

html = html.replace(old_inputs.replace("\r\n", "\n"), new_inputs.replace("\r\n", "\n"))
html = html.replace(old_inputs, new_inputs)

if "function togglePasswordVisibility" not in html:
    toggle_fn = """
    function togglePasswordVisibility(inputId, btn) {
      const input = document.getElementById(inputId);
      if (!input) return;
      const isPass = input.type === "password";
      input.type = isPass ? "text" : "password";
      const icon = btn.querySelector("i");
      if (icon) {
        icon.className = isPass ? "fa-solid fa-eye-slash" : "fa-solid fa-eye";
      }
    }"""
    html = html.replace("function unifiedLogin() {", toggle_fn + "\n    function unifiedLogin() {")

with open("frontend/index.html", "w", encoding="utf-8") as f:
    f.write(html)
print("Updated frontend/index.html")
