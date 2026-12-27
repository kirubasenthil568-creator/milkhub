import re

print("=== PATCHING MEMBER DROPDOWN AND CATTLE FILTER ===")

# 1. Update frontend/author.html: Ensure onchange passes this.value
with open("frontend/author.html", "r", encoding="utf-8") as f:
    author_html = f.read()

author_html = re.sub(
    r'<select id="authorAnimalMemberFilter" class="input-field animals-filter-select" onchange="loadAuthorAnimals\(\)"',
    '<select id="authorAnimalMemberFilter" class="input-field animals-filter-select" onchange="loadAuthorAnimals(this.value)"',
    author_html
)

# Bump cache busters
author_html = re.sub(r'script\.js\?v=\w+', 'script.js?v=20261102_06', author_html)
author_html = re.sub(r'style\.css\?v=\w+', 'style.css?v=20261102_06', author_html)

with open("frontend/author.html", "w", encoding="utf-8") as f:
    f.write(author_html)
print("Updated frontend/author.html")

# Bump user.html and index.html cache busters
for fname in ["frontend/user.html", "frontend/index.html"]:
    with open(fname, "r", encoding="utf-8") as f:
        content = f.read()
    content = re.sub(r'script\.js\?v=\w+', 'script.js?v=20261102_06', content)
    content = re.sub(r'style\.css\?v=\w+', 'style.css?v=20261102_06', content)
    with open(fname, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Updated cache busters in {fname}")

# 2. Update frontend/script.js
with open("frontend/script.js", "r", encoding="utf-8") as f:
    js_text = f.read()

new_filter_and_modal_code = """function viewMemberInCattleRegister() {
  if (!activeModalMember || !activeModalMember.user_id) return;
  const uid = activeModalMember.user_id;
  closeMemberDetailsModal();
  viewMemberAnimals(uid);
}

function viewMemberAnimals(userId) {
  showSection('authorProfilesSection');
  switchProfilesTab('cattle');
  loadAuthorAnimals(userId);
}

function clearAuthorAnimalFilter() {
  const sel = document.getElementById("authorAnimalMemberFilter");
  if (sel) sel.value = "";
  loadAuthorAnimals("");
}

function loadAuthorAnimals(targetUserId = null) {
  const authorId = localStorage.getItem("author_id");
  if (!authorId) return;

  const grid = document.getElementById("authorAnimalsGrid");
  if (!grid) return;

  const memberFilterSelect = document.getElementById("authorAnimalMemberFilter");
  let memberFilter = "";

  if (targetUserId !== null && targetUserId !== undefined) {
    memberFilter = String(targetUserId).trim();
    if (memberFilterSelect) {
      memberFilterSelect.value = memberFilter;
    }
  } else {
    memberFilter = memberFilterSelect ? (memberFilterSelect.value || "").trim() : "";
  }

  // Populate dropdown once if empty, while preserving selection
  if (!memberFilterSelect || memberFilterSelect.options.length <= 1) {
    populateAuthorAnimalMemberFilter(memberFilter);
  }

  const noticeEl = document.getElementById("cattleMemberFilterNotice");
  if (noticeEl) {
    if (memberFilter) {
      noticeEl.innerHTML = `<span style="background:#eff6ff; border:1px solid #bfdbfe; color:#1e40af; padding:5px 12px; border-radius:6px; font-size:0.85rem; font-weight:600; display:inline-flex; align-items:center; gap:8px;"><i class="fa-solid fa-filter"></i> Showing cattle for Member #${escapeHtml(memberFilter)} <button type="button" onclick="clearAuthorAnimalFilter()" style="border:none; background:transparent; color:#dc2626; cursor:pointer; font-weight:700; margin-left:4px;" title="Clear member filter">&times; Clear</button></span>`;
      noticeEl.style.display = "block";
    } else {
      noticeEl.style.display = "none";
      noticeEl.innerHTML = "";
    }
  }

  const statusFilter = document.getElementById("authorAnimalStatusFilter") ? document.getElementById("authorAnimalStatusFilter").value : "";
  const speciesFilter = document.getElementById("authorAnimalSpeciesFilter") ? document.getElementById("authorAnimalSpeciesFilter").value : "";

  let url = `${API}/api/farmer/animals?author_id=${encodeURIComponent(authorId)}&is_admin=1`;
  if (memberFilter) url += `&user_id=${encodeURIComponent(memberFilter)}`;
  if (statusFilter) url += `&status=${encodeURIComponent(statusFilter)}`;
  if (speciesFilter) url += `&species=${encodeURIComponent(speciesFilter)}`;

  grid.innerHTML = `<div class="animals-loading-card"><i class="fa-solid fa-spinner fa-spin"></i> Loading animal profiles...</div>`;

  fetch(url, { credentials: "include" })
    .then(res => res.json())
    .then(res => {
      if (!res.success) {
        grid.innerHTML = `<div class="animals-empty-state"><i class="fa-solid fa-triangle-exclamation"></i> ${res.error || "Failed to load animals"}</div>`;
        return;
      }

      currentAuthorAnimalsList = res.data || [];
      if (!window.allLoadedAnimalsMap) window.allLoadedAnimalsMap = {};
      currentAuthorAnimalsList.forEach(a => {
        window.allLoadedAnimalsMap[String(a.id)] = a;
      });

      const cattleBadge = document.getElementById("authorCattleCountBadge");
      if (cattleBadge) {
        cattleBadge.textContent = `${currentAuthorAnimalsList.length} Head`;
      }
      if (currentAuthorAnimalsList.length === 0) {
        grid.innerHTML = `
          <div class="animals-empty-state">
            <i class="fa-solid fa-cow icon-empty-cow"></i>
            <h4 class="empty-title">No animals found</h4>
            <p class="empty-sub">${memberFilter ? `No cattle registered for Member #${escapeHtml(memberFilter)} yet.` : 'Click "+ Register Animal" above to add cattle for your collection center members.'}</p>
            ${memberFilter ? `<button type="button" class="btn-outline" onclick="clearAuthorAnimalFilter()" style="margin-top:10px;"><i class="fa-solid fa-arrows-rotate"></i> Show All Members' Cattle</button>` : ''}
          </div>
        `;
        return;
      }

      grid.innerHTML = currentAuthorAnimalsList.map(a => renderAnimalCardHtml(a, true)).join("");
    })
    .catch(err => {
      console.error("Error loading animals:", err);
      grid.innerHTML = `<div class="animals-empty-state"><i class="fa-solid fa-triangle-exclamation"></i> Error loading animal records.</div>`;
    });
}

function populateAuthorAnimalMemberFilter(selectedUserId = null, callback = null) {
  const authorId = localStorage.getItem("author_id");
  const filterSelect = document.getElementById("authorAnimalMemberFilter");
  const formMemberSelect = document.getElementById("authorAnimalUserId");
  if (!authorId) return;

  const applyUsers = (users) => {
    if (!Array.isArray(users)) return;
    const targetFilterVal = selectedUserId !== null && selectedUserId !== undefined ? String(selectedUserId) : (filterSelect ? (filterSelect.value || "") : "");
    const targetFormVal = selectedUserId !== null && selectedUserId !== undefined ? String(selectedUserId) : (formMemberSelect ? (formMemberSelect.value || "") : "");

    let optHtml = `<option value="">-- All Center Members --</option>`;
    let formOptHtml = `<option value="">-- Select Member --</option>`;

    users.forEach(u => {
      const uidStr = String(u.user_id);
      const isFilterSel = targetFilterVal && uidStr === targetFilterVal ? " selected" : "";
      const isFormSel = targetFormVal && uidStr === targetFormVal ? " selected" : "";
      const label = `${u.user_id} - ${u.user_name || "Member"}`;
      optHtml += `<option value="${escapeHtml(u.user_id)}"${isFilterSel}>${escapeHtml(label)}</option>`;
      formOptHtml += `<option value="${escapeHtml(u.user_id)}"${isFormSel}>${escapeHtml(label)}</option>`;
    });

    if (filterSelect) {
      filterSelect.innerHTML = optHtml;
      if (targetFilterVal) filterSelect.value = targetFilterVal;
    }

    if (formMemberSelect) {
      formMemberSelect.innerHTML = formOptHtml;
      if (targetFormVal) formMemberSelect.value = targetFormVal;
    }

    if (typeof callback === "function") callback(users);
  };

  // Immediate sync render if cache exists
  if (navAuthorUsersCache && navAuthorUsersCache.length > 0) {
    applyUsers(navAuthorUsersCache);
  }

  fetch(`${API}/get_users_by_author/${encodeURIComponent(authorId)}`, { credentials: "include" })
    .then(res => res.json())
    .then(users => {
      if (Array.isArray(users)) {
        navAuthorUsersCache = users;
        window.allCenterMembersCache = users;
        applyUsers(users);
      }
    })
    .catch(err => console.error("Error loading members for animal filter:", err));
}"""

# Replace block from function viewMemberInCattleRegister() to end of populateAuthorAnimalMemberFilter
old_block_regex = re.compile(r'function viewMemberInCattleRegister\(\) \{.*?function populateAuthorAnimalMemberFilter\(selectedUserId = null\) \{.*?^\}', re.DOTALL | re.MULTILINE)
if old_block_regex.search(js_text):
    js_text = old_block_regex.sub(new_filter_and_modal_code, js_text, count=1)
    print("Replaced viewMemberInCattleRegister, loadAuthorAnimals, and populateAuthorAnimalMemberFilter")
else:
    print("WARNING: Regex for loadAuthorAnimals block not matched")

# Update openAuthorAnimalModal
new_author_modal_code = """function openAuthorAnimalModal(animalId = null, prefillUserId = null) {
  const modal = document.getElementById("authorAnimalModal");
  const form = document.getElementById("authorAnimalForm");
  const title = document.getElementById("authorAnimalModalTitle");
  const editIdField = document.getElementById("authorAnimalEditId");
  const userSelect = document.getElementById("authorAnimalUserId");
  if (!modal || !form) return;

  const targetUid = prefillUserId || null;
  populateAuthorAnimalMemberFilter(targetUid, (users) => {
    if (userSelect && targetUid) {
      userSelect.value = String(targetUid);
    }
  });

  form.reset();

  const populateFields = (a) => {
    title.innerHTML = `<i class="fa-solid fa-pen-to-square cert-modal-icon"></i> Edit Animal #${escapeHtml(a.tag_no)}`;
    editIdField.value = a.id;

    if (userSelect) {
      // Ensure all members are populated and select this animal's user
      populateAuthorAnimalMemberFilter(a.user_id, () => {
        userSelect.value = String(a.user_id);
      });
      userSelect.value = String(a.user_id);
    }

    document.getElementById("authorAnimalTagNo").value = a.tag_no || "";
    document.getElementById("authorAnimalName").value = a.name || "";
    document.getElementById("authorAnimalSpecies").value = a.species || "COW";
    document.getElementById("authorAnimalBreed").value = a.breed || "";
    document.getElementById("authorAnimalDob").value = a.date_of_birth || "";
    document.getElementById("authorAnimalLactation").value = a.lactation_no || 1;
    document.getElementById("authorAnimalCalvingDate").value = a.last_calving_date || "";
    document.getElementById("authorAnimalStatus").value = a.status || "MILKING";
    document.getElementById("authorAnimalNotes").value = a.notes || "";
    modal.style.display = "flex";
  };

  if (animalId) {
    let a = (window.allLoadedAnimalsMap && window.allLoadedAnimalsMap[String(animalId)]) ||
            (currentAuthorAnimalsList && currentAuthorAnimalsList.find(item => String(item.id) === String(animalId)));
    if (a) {
      populateFields(a);
    } else {
      const authorId = localStorage.getItem("author_id") || "";
      fetch(`${API}/api/farmer/animals/${animalId}?author_id=${encodeURIComponent(authorId)}&is_admin=1`, { credentials: "include" })
        .then(r => r.json())
        .then(res => {
          if (res.success && res.data) {
            if (!window.allLoadedAnimalsMap) window.allLoadedAnimalsMap = {};
            window.allLoadedAnimalsMap[String(animalId)] = res.data;
            populateFields(res.data);
          } else {
            alert(res.error || "Failed to load animal profile.");
          }
        })
        .catch(err => {
          console.error("Error fetching animal details:", err);
          alert("Error fetching animal details.");
        });
      return;
    }
  } else {
    title.innerHTML = `<i class="fa-solid fa-cow cert-modal-icon"></i> Register Animal Profile`;
    editIdField.value = "";
    if (userSelect && prefillUserId) {
      userSelect.value = String(prefillUserId);
    }
    modal.style.display = "flex";
  }
}"""

author_modal_regex = re.compile(r'function openAuthorAnimalModal\(animalId = null, prefillUserId = null\) \{.*?^function closeAuthorAnimalModal\(\) \{', re.DOTALL | re.MULTILINE)
if author_modal_regex.search(js_text):
    js_text = author_modal_regex.sub(new_author_modal_code + "\n\nfunction closeAuthorAnimalModal() {", js_text, count=1)
    print("Updated openAuthorAnimalModal")
else:
    print("WARNING: Regex for openAuthorAnimalModal not matched")

# Also ensure credentials: "include" on loadNavAuthorUsers
js_text = js_text.replace(
    'fetch(`${API}/get_users_by_author/${aid}`)',
    'fetch(`${API}/get_users_by_author/${aid}`, { credentials: "include" })'
)

# And fetchNextNavUserId
js_text = js_text.replace(
    'fetch(`${API}/get_next_user_id/${authorId}`)',
    'fetch(`${API}/get_next_user_id/${authorId}`, { credentials: "include" })'
)

# And openMemberFullDetailsModal profile fetch
js_text = js_text.replace(
    'fetch(`${API}/get_user_profile/${encodeURIComponent(userId)}?author_id=${encodeURIComponent(authorId)}`)',
    'fetch(`${API}/get_user_profile/${encodeURIComponent(userId)}?author_id=${encodeURIComponent(authorId)}`, { credentials: "include" })'
)

with open("frontend/script.js", "w", encoding="utf-8") as f:
    f.write(js_text)
print("Updated frontend/script.js successfully!")
