with open('frontend/script.js', 'r', encoding='utf-8') as f:
    content = f.read()

import re

# Find switchProfilesTab
old_switch_regex = r'function switchProfilesTab\(tab\)\s*\{[\s\S]*?\n\}'

new_switch_js = """function switchProfilesTab(tab) {
  const membersTabBtn = document.getElementById("btnProfilesMembers");
  const cattleTabBtn = document.getElementById("btnProfilesCattle");
  const requestsTabBtn = document.getElementById("btnProfilesRequests");
  const membersPanel = document.getElementById("profilesMembersPanel");
  const cattlePanel = document.getElementById("profilesCattlePanel");
  const requestsPanel = document.getElementById("profilesRequestsPanel");

  if (!membersPanel || !cattlePanel) return;

  // 1. Reset all button states
  [membersTabBtn, cattleTabBtn, requestsTabBtn].forEach(btn => {
    if (btn) {
      btn.classList.remove("active-orange", "active", "profile-tab-btn-active");
      btn.classList.add("profile-tab-btn-inactive");
    }
  });

  // 2. Hide all panels completely
  [membersPanel, cattlePanel, requestsPanel].forEach(panel => {
    if (panel) {
      panel.style.display = "none";
      panel.classList.add("is-hidden");
      panel.classList.add("d-none");
    }
  });

  if (tab === "cattle") {
    cattlePanel.style.display = "block";
    cattlePanel.classList.remove("is-hidden", "d-none");
    if (cattleTabBtn) {
      cattleTabBtn.classList.remove("profile-tab-btn-inactive");
      cattleTabBtn.classList.add("active-orange");
    }
    loadAuthorAnimals();
  } else if (tab === "requests") {
    if (requestsPanel) {
      requestsPanel.style.display = "block";
      requestsPanel.classList.remove("is-hidden", "d-none");
    }
    if (requestsTabBtn) {
      requestsTabBtn.classList.remove("profile-tab-btn-inactive");
      requestsTabBtn.classList.add("active-orange");
    }
    loadAdminRequests();
    if (typeof loadAdminKycRequests === "function") {
      loadAdminKycRequests();
    }
  } else {
    // Default to members directory
    membersPanel.style.display = "block";
    membersPanel.classList.remove("is-hidden", "d-none");
    if (membersTabBtn) {
      membersTabBtn.classList.remove("profile-tab-btn-inactive");
      membersTabBtn.classList.add("active-orange");
    }
    loadNavAuthorUsers();
  }
}"""

content = re.sub(old_switch_regex, new_switch_js, content, count=1)

# Also ensure loadAdminRequests checks both adminRequestsTable and authorRequestsTable
content = content.replace(
    'const tbody = document.getElementById("adminRequestsTable");',
    'const tbody = document.getElementById("adminRequestsTable") || document.getElementById("authorRequestsTable");'
)

with open('frontend/script.js', 'w', encoding='utf-8') as f:
    f.write(content)

print("Patched switchProfilesTab and loadAdminRequests in script.js successfully.")
