with open("frontend/script.js", "r", encoding="utf-8") as f:
    text = f.read()

# 1. Update authorSignup validation in frontend/script.js
old_author_check = """  if (password.length < 8 || !/[a-zA-Z]/.test(password) || !/[0-9]/.test(password)) {
    if (errBox) {
      errBox.style.display = "flex";
      errBox.innerHTML = '<i class="fa-solid fa-triangle-exclamation"></i> Password must be at least 8 characters and contain both letters and numbers.';
    } else {
      alert("Password must be at least 8 characters and contain both letters and numbers.");
    }
    return;
  }"""

new_author_check = """  const missing = [];
  if (password.length < 8) missing.push("8+ characters");
  if (!/[A-Z]/.test(password)) missing.push("uppercase letter (A-Z)");
  if (!/[a-z]/.test(password)) missing.push("lowercase letter (a-z)");
  if (!/[0-9]/.test(password)) missing.push("number (0-9)");
  if (!/[^a-zA-Z0-9\\s]/.test(password)) missing.push("special character (!@#$)");

  if (missing.length > 0) {
    const errorText = "Admin password must be strongest: please include " + missing.join(", ") + ".";
    if (errBox) {
      errBox.style.display = "flex";
      errBox.innerHTML = '<i class="fa-solid fa-triangle-exclamation"></i> ' + escapeHtml(errorText);
    } else {
      alert(errorText);
    }
    return;
  }"""

if old_author_check in text:
    text = text.replace(old_author_check, new_author_check, 1)
    print("Updated authorSignup strongest validation in frontend/script.js")
else:
    print("old_author_check not found in script.js")

# 2. Update handleSettingsPasswordInput and changeAuthorPassword
old_settings_fn = """function handleSettingsPasswordInput(pwd) {
  const bar = document.getElementById("settingsPwdStrengthBar");
  const text = document.getElementById("settingsPwdStrengthText");
  if (!bar || !text) return;

  const letterMet = /[a-zA-Z]/.test(pwd);
  const numberMet = /[0-9]/.test(pwd);
  const specialMet = /[^a-zA-Z0-9]/.test(pwd);

  let score = 0;
  if (pwd.length >= 8) score++;
  if (letterMet) score++;
  if (numberMet) score++;
  if (specialMet || pwd.length >= 12) score++;

  if (!pwd) {
    bar.style.width = "0%";
    bar.style.background = "#e2e8f0";
    text.innerText = "Enter new password";
    text.style.color = "#64748b";
  } else if (score <= 1) {
    bar.style.width = "25%";
    bar.style.background = "#ef4444";
    text.innerText = "Weak";
    text.style.color = "#dc2626";
  } else if (score === 2) {
    bar.style.width = "50%";
    bar.style.background = "#f59e0b";
    text.innerText = "Moderate";
    text.style.color = "#d97706";
  } else if (score === 3) {
    bar.style.width = "75%";
    bar.style.background = "#3b82f6";
    text.innerText = "Good";
    text.style.color = "#2563eb";
  } else {
    bar.style.width = "100%";
    bar.style.background = "#10b981";
    text.innerText = "Strong";
    text.style.color = "#059669";
  }
}

function changeAuthorPassword() {
  const currentPassword = document.getElementById("authorCurrentPassword") ? document.getElementById("authorCurrentPassword").value : "";
  const newPassword = document.getElementById("authorNewPassword") ? document.getElementById("authorNewPassword").value : "";
  const confirmPassword = document.getElementById("authorConfirmPassword") ? document.getElementById("authorConfirmPassword").value : "";
  const msgBox = document.getElementById("authorPwdChangeMsg");

  const showMsg = (msg, isError) => {
    if (!msgBox) {
      alert(msg);
      return;
    }
    msgBox.style.display = "block";
    msgBox.style.background = isError ? "#fef2f2" : "#f0fdf4";
    msgBox.style.color = isError ? "#991b1b" : "#166534";
    msgBox.style.border = `1px solid ${isError ? "#fca5a5" : "#bbf7d0"}`;
    msgBox.innerHTML = `${isError ? '<i class="fa-solid fa-circle-exclamation"></i>' : '<i class="fa-solid fa-circle-check"></i>'} ${escapeHtml(msg)}`;
  };

  if (!currentPassword || !newPassword || !confirmPassword) {
    showMsg("Please fill in current, new, and confirmation password.", true);
    return;
  }

  if (newPassword !== confirmPassword) {
    showMsg("New password and confirm password do not match.", true);
    return;
  }

  if (newPassword.length < 8 || !/[a-zA-Z]/.test(newPassword) || !/[0-9]/.test(newPassword)) {
    showMsg("New password must be at least 8 characters long and contain both letters and numbers.", true);
    return;
  }"""

new_settings_fn = """function handleSettingsPasswordInput(pwd) {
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
  if (specialMet) score++;

  if (!pwd) {
    bar.style.width = "0%";
    bar.style.background = "#e2e8f0";
    text.innerText = "Enter new password";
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

function changeAuthorPassword() {
  const currentPassword = document.getElementById("authorCurrentPassword") ? document.getElementById("authorCurrentPassword").value : "";
  const newPassword = document.getElementById("authorNewPassword") ? document.getElementById("authorNewPassword").value : "";
  const confirmPassword = document.getElementById("authorConfirmPassword") ? document.getElementById("authorConfirmPassword").value : "";
  const msgBox = document.getElementById("authorPwdChangeMsg");

  const showMsg = (msg, isError) => {
    if (!msgBox) {
      alert(msg);
      return;
    }
    msgBox.style.display = "block";
    msgBox.style.background = isError ? "#fef2f2" : "#f0fdf4";
    msgBox.style.color = isError ? "#991b1b" : "#166534";
    msgBox.style.border = `1px solid ${isError ? "#fca5a5" : "#bbf7d0"}`;
    msgBox.innerHTML = `${isError ? '<i class="fa-solid fa-circle-exclamation"></i>' : '<i class="fa-solid fa-circle-check"></i>'} ${escapeHtml(msg)}`;
  };

  if (!currentPassword || !newPassword || !confirmPassword) {
    showMsg("Please fill in current, new, and confirmation password.", true);
    return;
  }

  if (newPassword !== confirmPassword) {
    showMsg("New password and confirm password do not match.", true);
    return;
  }

  const missing = [];
  if (newPassword.length < 8) missing.push("8+ characters");
  if (!/[A-Z]/.test(newPassword)) missing.push("uppercase letter (A-Z)");
  if (!/[a-z]/.test(newPassword)) missing.push("lowercase letter (a-z)");
  if (!/[0-9]/.test(newPassword)) missing.push("number (0-9)");
  if (!/[^a-zA-Z0-9\\s]/.test(newPassword)) missing.push("special character (!@#$)");

  if (missing.length > 0) {
    showMsg("Admin password must be strongest: please include " + missing.join(", ") + ".", true);
    return;
  }"""

if old_settings_fn in text:
    text = text.replace(old_settings_fn, new_settings_fn, 1)
    print("Updated handleSettingsPasswordInput and changeAuthorPassword in frontend/script.js")
else:
    print("old_settings_fn not found in script.js")

with open("frontend/script.js", "w", encoding="utf-8") as f:
    f.write(text)

print("Saved frontend/script.js")
