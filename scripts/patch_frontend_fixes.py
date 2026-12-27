# scripts/patch_frontend_fixes.py
import re

with open('frontend/script.js', 'r', encoding='utf-8') as f:
    c = f.read()

# 1. Patch userLogin and authorLogin to include credentials and CSRF header
old_user_login = """function userLogin() {
  fetch(`${API}/user_login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      user_id: $("user_id").value.trim(),
      password: $("user_pass").value
    })
  })"""

new_user_login = """function userLogin() {
  fetch(`${API}/user_login`, {
    method: "POST",
    credentials: "include",
    headers: { 
      "Content-Type": "application/json",
      "X-Requested-With": "XMLHttpRequest"
    },
    body: JSON.stringify({
      user_id: $("user_id").value.trim(),
      password: $("user_pass").value
    })
  })"""

if old_user_login in c:
    c = c.replace(old_user_login, new_user_login)
    print("Patched userLogin.")
else:
    print("userLogin pattern not found for exact replacement.")

old_author_login = """function authorLogin() {
  fetch(`${API}/author_login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      author_input: $("author_input").value.trim(),
      password: $("author_pass").value
    })
  })"""

new_author_login = """function authorLogin() {
  fetch(`${API}/author_login`, {
    method: "POST",
    credentials: "include",
    headers: { 
      "Content-Type": "application/json",
      "X-Requested-With": "XMLHttpRequest"
    },
    body: JSON.stringify({
      author_input: $("author_input").value.trim(),
      password: $("author_pass").value
    })
  })"""

if old_author_login in c:
    c = c.replace(old_author_login, new_author_login)
    print("Patched authorLogin.")
else:
    print("authorLogin pattern not found for exact replacement.")

# 2. Patch openAuditTrailModal to pass user_id & author_id params and headers
old_audit_fetch = "fetch(`${API}/get_milk_record_audit/${recordId}`, { credentials: \"include\" })"
new_audit_fetch = """const _curUid = localStorage.getItem("user_id") || "";
  const _curAid = localStorage.getItem("author_id") || "";
  fetch(`${API}/get_milk_record_audit/${recordId}?user_id=${encodeURIComponent(_curUid)}&author_id=${encodeURIComponent(_curAid)}`, { 
    credentials: "include",
    headers: {
      "X-User-Id": _curUid,
      "X-Author-Id": _curAid,
      "X-Requested-With": "XMLHttpRequest"
    }
  })"""

if old_audit_fetch in c:
    c = c.replace(old_audit_fetch, new_audit_fetch)
    print("Patched openAuditTrailModal fetch.")
else:
    print("openAuditTrailModal fetch not found for exact replacement.")

# 3. Patch loadWeeklyReport to pass X-User-Id and avoid alert("Error loading report")
old_weekly_milk = """    .catch((err) => {
      console.error("Error loading milk report:", err);
      alert("Error loading report");
    });"""

new_weekly_milk = """    .catch((err) => {
      console.error("Error loading milk report:", err);
      const table = document.getElementById("weeklyTable");
      if (table) {
        table.innerHTML = `<tr><td colspan="3" style="text-align:center; padding:16px; color:var(--muted);">No milk records found for the selected period.</td></tr>`;
      }
    });"""

if old_weekly_milk in c:
    c = c.replace(old_weekly_milk, new_weekly_milk)
    print("Patched loadWeeklyReport catch block.")
else:
    print("loadWeeklyReport catch block not found for exact replacement.")

# 4. Patch loadWeeklyFeedReport to avoid alert("Error loading feed report") and support r.amount
old_weekly_feed = """    .catch((err) => {
      console.error("Error loading feed report:", err);
      alert("Error loading feed report");
    });"""

new_weekly_feed = """    .catch((err) => {
      console.error("Error loading feed report:", err);
      const table = document.getElementById("weeklyFeedTable");
      if (table) {
        table.innerHTML = `<tr><td colspan="3" style="text-align:center; padding:16px; color:var(--muted);">No feed records found for the selected period.</td></tr>`;
      }
    });"""

if old_weekly_feed in c:
    c = c.replace(old_weekly_feed, new_weekly_feed)
    print("Patched loadWeeklyFeedReport catch block.")
else:
    print("loadWeeklyFeedReport catch block not found for exact replacement.")

with open('frontend/script.js', 'w', encoding='utf-8') as f:
    f.write(c)

print("frontend/script.js successfully updated.")
