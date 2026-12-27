html = """<!DOCTYPE html>
<html lang="en">

<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Author Signup — Milk Hub ERP</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
  <link rel="stylesheet" href="style.css" />
  <style>
    .signup-card {
      width: 100%;
      max-width: 440px;
      margin: 40px auto;
      border-radius: 16px;
      box-shadow: 0 16px 48px rgba(31, 78, 170, 0.15);
      overflow: hidden;
      border: 1px solid var(--border);
      background: #fff;
    }
    .signup-header {
      background: var(--gradient, linear-gradient(135deg, #1f4eaa 0%, #173d8a 100%));
      padding: 28px 24px;
      text-align: center;
      color: #fff;
    }
    .signup-header h2 {
      margin: 0;
      font-size: 1.4rem;
      font-weight: 700;
    }
    .signup-header p {
      margin: 6px 0 0;
      font-size: 0.82rem;
      color: rgba(255, 255, 255, 0.8);
    }
    .signup-body {
      padding: 28px 32px;
    }
    .password-field-wrapper {
      position: relative;
      width: 100%;
    }
    .password-field-wrapper input {
      width: 100%;
      padding-right: 44px;
      box-sizing: border-box;
    }
    .password-toggle-btn {
      position: absolute;
      right: 12px;
      top: 50%;
      transform: translateY(-50%);
      background: transparent;
      border: none;
      color: #64748b;
      cursor: pointer;
      padding: 6px;
      font-size: 0.95rem;
      display: flex;
      align-items: center;
      justify-content: center;
      z-index: 2;
    }
    .password-toggle-btn:hover {
      color: #1e40af;
    }
    .password-security-box {
      margin-top: 6px;
      margin-bottom: 12px;
      background: #f8fafc;
      border: 1px solid #e2e8f0;
      border-radius: 8px;
      padding: 10px 12px;
    }
    .pwd-strength-meter {
      height: 6px;
      width: 100%;
      background: #e2e8f0;
      border-radius: 4px;
      overflow: hidden;
      margin-bottom: 6px;
    }
    .pwd-strength-bar {
      height: 100%;
      width: 0%;
      transition: width 0.3s ease, background-color 0.3s ease;
      background: #ef4444;
      border-radius: 4px;
    }
    .pwd-strength-label {
      font-size: 12px;
      color: #475569;
      display: flex;
      justify-content: space-between;
      margin-bottom: 6px;
    }
    .pwd-requirements {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }
    .pwd-req-item {
      font-size: 11px;
      padding: 2px 6px;
      border-radius: 4px;
      background: #fee2e2;
      color: #b91c1c;
      display: inline-flex;
      align-items: center;
      gap: 4px;
      transition: all 0.2s ease;
    }
    .pwd-req-item.met {
      background: #dcfce7;
      color: #15803d;
    }
    .signup-error-box {
      background: #fef2f2;
      border: 1px solid #fca5a5;
      color: #991b1b;
      border-radius: 8px;
      padding: 10px 12px;
      font-size: 13px;
      margin-bottom: 14px;
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .admin-policy-banner {
      background: #eff6ff;
      border: 1px solid #bfdbfe;
      border-radius: 8px;
      padding: 10px 12px;
      margin-bottom: 14px;
      font-size: 12px;
      color: #1e40af;
      display: flex;
      align-items: flex-start;
      gap: 10px;
    }
  </style>
</head>

<body>
  <div class="page">
    <div class="signup-card">
      <div class="signup-header">
        <i class="fa-solid fa-user-shield" style="font-size: 2.2rem; margin-bottom: 8px; color: #fbbf24;"></i>
        <h2>Collection Centre Admin Signup</h2>
        <p>Register your dairy milk collection centre</p>
      </div>

      <div class="signup-body">
        <div id="signupErrorBox" class="signup-error-box" style="display:none;"></div>

        <!-- Strong Password Policy Notice for Admins -->
        <div class="admin-policy-banner">
          <i class="fa-solid fa-shield-halved" style="font-size: 1.15rem; margin-top: 2px; color: #2563eb;"></i>
          <div>
            <strong>Admin Strong Password Policy:</strong>
            <div style="color: #1d4ed8; margin-top: 2px;">
              Please make the <strong>strongest password</strong> using <strong>uppercase</strong>, <strong>lowercase</strong>, <strong>numbers</strong>, and <strong>special characters</strong>.
            </div>
          </div>
        </div>

        <div class="form-block">
          <input id="author_name" type="text" placeholder="Full Name / Manager Name" />
          <input id="milk_center_name" type="text" placeholder="Milk Collection Centre Name" />
          <input id="email" type="email" placeholder="Email Address" />
          <input id="phone" type="text" placeholder="Mobile Number (10 digits)" maxlength="10" />
          
          <div class="password-field-wrapper">
            <input id="password" type="password" placeholder="Create Strongest Password" autocomplete="new-password" oninput="handleSignupPasswordInput(this.value)" />
            <button type="button" class="password-toggle-btn" onclick="togglePasswordVisibility('password', this)" title="Show/Hide Password" aria-label="Toggle password visibility">
              <i class="fa-solid fa-eye"></i>
            </button>
          </div>

          <!-- Password Security Visual Meter (5 Criteria) -->
          <div id="passwordSecurityBox" class="password-security-box">
            <div class="pwd-strength-meter">
              <div id="pwdStrengthBar" class="pwd-strength-bar"></div>
            </div>
            <div class="pwd-strength-label">
              <span>Security: <strong id="pwdStrengthText">Enter a password</strong></span>
              <span style="font-size: 11px; color: #64748b;">(All 5 required)</span>
            </div>
            <div class="pwd-requirements">
              <span id="reqLength" class="pwd-req-item"><i class="fa-solid fa-circle-xmark"></i> 8+ chars</span>
              <span id="reqUpper" class="pwd-req-item"><i class="fa-solid fa-circle-xmark"></i> Uppercase (A-Z)</span>
              <span id="reqLower" class="pwd-req-item"><i class="fa-solid fa-circle-xmark"></i> Lowercase (a-z)</span>
              <span id="reqNumber" class="pwd-req-item"><i class="fa-solid fa-circle-xmark"></i> Number (0-9)</span>
              <span id="reqSpecial" class="pwd-req-item"><i class="fa-solid fa-circle-xmark"></i> Special (!@#$)</span>
            </div>
          </div>

          <button id="btnSignup" class="btn-primary" onclick="authorSignup()" style="width:100%; height:44px; margin-top:4px;">
            <i class="fa-solid fa-user-plus"></i> Create Admin Account
          </button>
        </div>

        <p class="helper" style="margin-top: 18px;">
          Already have an account?
          <a href="index.html" style="font-weight: 600; color: var(--primary);"><i class="fa-solid fa-right-to-bracket"></i> Login</a>
        </p>
      </div>
    </div>
  </div>

  <script src="script.js?v=20261031_03"></script>
  <script>
    function handleSignupPasswordInput(pwd) {
      const lenMet = pwd.length >= 8;
      const upperMet = /[A-Z]/.test(pwd);
      const lowerMet = /[a-z]/.test(pwd);
      const numberMet = /[0-9]/.test(pwd);
      const specialMet = /[^a-zA-Z0-9\s]/.test(pwd);

      const updateReq = (id, met, label) => {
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

      updateReq("reqLength", lenMet, "8+ chars");
      updateReq("reqUpper", upperMet, "Uppercase (A-Z)");
      updateReq("reqLower", lowerMet, "Lowercase (a-z)");
      updateReq("reqNumber", numberMet, "Number (0-9)");
      updateReq("reqSpecial", specialMet, "Special (!@#$)");

      let score = 0;
      if (lenMet) score++;
      if (upperMet) score++;
      if (lowerMet) score++;
      if (numberMet) score++;
      if (specialMet) score++;

      const bar = document.getElementById("pwdStrengthBar");
      const text = document.getElementById("pwdStrengthText");
      if (!bar || !text) return;

      if (!pwd) {
        bar.style.width = "0%";
        bar.style.background = "#e2e8f0";
        text.innerText = "Enter a password";
        text.style.color = "#64748b";
      } else if (score <= 2) {
        bar.style.width = "25%";
        bar.style.background = "#ef4444";
        text.innerText = "Weak";
        text.style.color = "#dc2626";
      } else if (score === 3) {
        bar.style.width = "50%";
        bar.style.background = "#f59e0b";
        text.innerText = "Moderate";
        text.style.color = "#d97706";
      } else if (score === 4) {
        bar.style.width = "75%";
        bar.style.background = "#3b82f6";
        text.innerText = "Good (1 missing)";
        text.style.color = "#2563eb";
      } else {
        bar.style.width = "100%";
        bar.style.background = "#10b981";
        text.innerText = "Strongest (Fully Secure)";
        text.style.color = "#059669";
      }
    }
  </script>
</body>

</html>
"""

with open("frontend/author_signup.html", "w", encoding="utf-8") as f:
    f.write(html)
print("Updated frontend/author_signup.html with 5 strongest password criteria!")
