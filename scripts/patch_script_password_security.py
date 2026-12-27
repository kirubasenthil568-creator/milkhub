with open("frontend/script.js", "r", encoding="utf-8") as f:
    text = f.read()

# 1. Update authorSignup
old_author_signup = """function authorSignup() {
  const author_name = document.getElementById("author_name").value.trim();
  const milk_center_name = document.getElementById("milk_center_name").value.trim();
  const email = document.getElementById("email").value.trim();
  const phone = document.getElementById("phone").value.trim();
  const password = document.getElementById("password").value;

  if (!author_name || !milk_center_name || !email || !phone || !password) {
    alert("Please fill all fields");
    return;
  }

  fetch(`${API}/author_signup`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      author_name: author_name,
      milk_center_name: milk_center_name,
      email: email,
      phone: phone,
      password: password
    })
  })
    .then(res => res.json())
    .then(data => {
      alert(data.message);
      if (data.success) {
        window.location.href = "index.html";
      }
    })
    .catch(() => alert("Author signup failed"));
}"""

new_author_signup = """function authorSignup() {
  const author_name = document.getElementById("author_name").value.trim();
  const milk_center_name = document.getElementById("milk_center_name").value.trim();
  const email = document.getElementById("email").value.trim();
  const phone = document.getElementById("phone").value.trim();
  const password = document.getElementById("password").value;
  const errBox = document.getElementById("signupErrorBox");

  if (errBox) errBox.style.display = "none";

  if (!author_name || !milk_center_name || !email || !phone || !password) {
    if (errBox) {
      errBox.style.display = "flex";
      errBox.innerHTML = '<i class="fa-solid fa-circle-exclamation"></i> Please fill in all required fields.';
    } else {
      alert("Please fill all fields");
    }
    return;
  }

  if (password.length < 8 || !/[a-zA-Z]/.test(password) || !/[0-9]/.test(password)) {
    if (errBox) {
      errBox.style.display = "flex";
      errBox.innerHTML = '<i class="fa-solid fa-triangle-exclamation"></i> Password must be at least 8 characters and contain both letters and numbers.';
    } else {
      alert("Password must be at least 8 characters and contain both letters and numbers.");
    }
    return;
  }

  const btn = document.getElementById("btnSignup");
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Registering...';
  }

  fetch(`${API}/author_signup`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      author_name: author_name,
      milk_center_name: milk_center_name,
      email: email,
      phone: phone,
      password: password
    })
  })
    .then(res => res.json())
    .then(data => {
      if (btn) {
        btn.disabled = false;
        btn.innerHTML = '<i class="fa-solid fa-user-plus"></i> Create Admin Account';
      }
      if (data.success) {
        alert("Registration successful! Your Author ID is: " + (data.author_id || "") + "\\nPlease login with your credentials.");
        window.location.href = "index.html";
      } else {
        if (errBox) {
          errBox.style.display = "flex";
          errBox.innerHTML = '<i class="fa-solid fa-circle-exclamation"></i> ' + (data.message || "Signup failed");
        } else {
          alert(data.message || "Author signup failed");
        }
      }
    })
    .catch(() => {
      if (btn) {
        btn.disabled = false;
        btn.innerHTML = '<i class="fa-solid fa-user-plus"></i> Create Admin Account';
      }
      if (errBox) {
        errBox.style.display = "flex";
        errBox.innerHTML = '<i class="fa-solid fa-circle-exclamation"></i> Network error connecting to server.';
      } else {
        alert("Author signup failed");
      }
    });
}"""

if old_author_signup.replace("\r\n", "\n") in text.replace("\r\n", "\n"):
    text = text.replace(old_author_signup.replace("\r\n", "\n"), new_author_signup.replace("\r\n", "\n"))
    print("Updated authorSignup in frontend/script.js")
else:
    print("old_author_signup not found")

# 2. Update addNavUser to validate password strength
old_add_user_val = """  if (!author_id || !user_id || !name || !phone || !password) {
    alert("Please fill all required fields (User ID, Name, Phone, Password).");
    return;
  }"""

new_add_user_val = """  if (!author_id || !user_id || !name || !phone || !password) {
    alert("Please fill all required fields (User ID, Name, Phone, Password).");
    return;
  }

  if (password.length < 8 || !/[a-zA-Z]/.test(password) || !/[0-9]/.test(password)) {
    alert("Farmer password must be at least 8 characters long and contain both letters and numbers.");
    return;
  }"""

if old_add_user_val in text:
    text = text.replace(old_add_user_val, new_add_user_val, 1)
    print("Updated addNavUser password validation in frontend/script.js")
elif old_add_user_val.replace("\r\n", "\n") in text.replace("\r\n", "\n"):
    text = text.replace(old_add_user_val.replace("\r\n", "\n"), new_add_user_val.replace("\r\n", "\n"), 1)
    print("Updated addNavUser password validation (normalized) in frontend/script.js")

# 3. Append helper functions if not present
helpers = """
/* ============================================================
   PASSWORD SECURITY & TOGGLE HELPERS
   ============================================================ */
function togglePasswordVisibility(inputId, btn) {
  const input = document.getElementById(inputId);
  if (!input) return;
  const isPass = input.type === "password";
  input.type = isPass ? "text" : "password";
  const icon = btn ? btn.querySelector("i") : null;
  if (icon) {
    icon.className = isPass ? "fa-solid fa-eye-slash" : "fa-solid fa-eye";
  }
}

function generateSecurePassword(targetInputId) {
  const upper = "ABCDEFGHJKLMNPQRSTUVWXYZ";
  const lower = "abcdefghjkmnpqrstuvwxyz";
  const digits = "23456789";
  const specials = "!@#$%^&*";

  let pwd = "";
  pwd += upper.charAt(Math.floor(Math.random() * upper.length));
  pwd += lower.charAt(Math.floor(Math.random() * lower.length));
  pwd += digits.charAt(Math.floor(Math.random() * digits.length));
  pwd += specials.charAt(Math.floor(Math.random() * specials.length));

  const all = upper + lower + digits + specials;
  for (let i = 4; i < 11; i++) {
    pwd += all.charAt(Math.floor(Math.random() * all.length));
  }
  pwd = pwd.split("").sort(() => 0.5 - Math.random()).join("");

  const input = document.getElementById(targetInputId);
  if (input) {
    input.type = "text";
    input.value = pwd;
    const parent = input.parentElement;
    if (parent) {
      const eyeIcon = parent.querySelector(".password-toggle-btn i");
      if (eyeIcon) eyeIcon.className = "fa-solid fa-eye-slash";
    }
    input.focus();
    if (typeof showToast === "function") {
      showToast("Generated strong password: " + pwd, "info");
    }
  }
  return pwd;
}

function handleSettingsPasswordInput(pwd) {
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
  }

  if (currentPassword === newPassword) {
    showMsg("New password must be different from current password.", true);
    return;
  }

  fetch(`${API}/api/change_password`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({
      current_password: currentPassword,
      new_password: newPassword
    })
  })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        showMsg("Password updated successfully!", false);
        document.getElementById("authorCurrentPassword").value = "";
        document.getElementById("authorNewPassword").value = "";
        document.getElementById("authorConfirmPassword").value = "";
        handleSettingsPasswordInput("");
      } else {
        showMsg(data.message || "Failed to update password.", true);
      }
    })
    .catch(() => showMsg("Network error updating password.", true));
}
"""

if "function togglePasswordVisibility" not in text:
    text += helpers
    print("Appended password security helpers to frontend/script.js")

with open("frontend/script.js", "w", encoding="utf-8") as f:
    f.write(text)
print("Saved frontend/script.js")
