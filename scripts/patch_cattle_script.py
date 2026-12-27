import re

print("=== PATCHING SCRIPT.JS FOR CATTLE CHANGE & EDIT ===")

with open("frontend/script.js", "r", encoding="utf-8") as f:
    text = f.read()

# 1. Update renderAnimalCardHtml
old_render_start = "function renderAnimalCardHtml(a, isAdmin) {"
new_render_code = """function renderAnimalCardHtml(a, isAdmin) {
  if (!a) return "";
  if (!window.allLoadedAnimalsMap) window.allLoadedAnimalsMap = {};
  window.allLoadedAnimalsMap[String(a.id)] = a;

  const species = (a.species || "COW").toUpperCase();
  const avatarClass = species === "BUFFALO" ? "buffalo" : "cow";
  const speciesIcon = species === "BUFFALO" ? "fa-water" : "fa-cow";
  const statusChip = getAnimalStatusChip(a.status);
  const stageBadge = getAnimalStageBadge(a.lactation_stage);

  const dimText = a.days_in_milk !== null && a.days_in_milk !== undefined
    ? `${a.days_in_milk} days`
    : (a.last_calving_date ? "N/A" : "Not recorded");

  const calvingText = a.last_calving_date ? a.last_calving_date : "No date";
  const ownerLabel = a.user_name ? `${a.user_name} (${a.user_id})` : `Member #${a.user_id}`;

  const editFn = isAdmin ? `openAuthorAnimalModal(${a.id}, '${escapeJsArg(a.user_id)}')` : `openFarmerAnimalModal(${a.id})`;
  const statusChangeFn = isAdmin ? `openAnimalStatusModal(${a.id}, true, '${escapeJsArg(a.user_id)}')` : `openAnimalStatusModal(${a.id}, false, '${escapeJsArg(a.user_id)}')`;

  return `
    <div class="animal-card">
      <div>
        <div class="animal-header">
          <div class="animal-title-area">
            <div class="animal-avatar ${avatarClass}">
              <i class="fa-solid ${speciesIcon}"></i>
            </div>
            <div>
              <span class="animal-tag">#${escapeHtml(a.tag_no)}</span>
              <div class="animal-name">${escapeHtml(a.name || species)}</div>
              <div class="animal-breed">${escapeHtml(a.breed || "Standard Breed")} &bull; ${escapeHtml(species)}</div>
            </div>
          </div>
          <div>
            ${statusChip}
          </div>
        </div>

        ${isAdmin ? `<div class="member-owner-tag"><i class="fa-solid fa-user"></i> <b>Owner:</b> ${escapeHtml(ownerLabel)}</div>` : ""}

        <div class="animal-stats-strip">
          <div>
            <div class="animal-stat-label">Lactation No.</div>
            <div class="animal-stat-val">L-${a.lactation_no || 1}</div>
          </div>
          <div>
            <div class="animal-stat-label">Days in Milk</div>
            <div class="animal-stat-val">${dimText} ${stageBadge}</div>
          </div>
          <div>
            <div class="animal-stat-label">Last Calved</div>
            <div class="animal-stat-val">${calvingText}</div>
          </div>
          <div>
            <div class="animal-stat-label">Born / Age</div>
            <div class="animal-stat-val">${a.date_of_birth ? a.date_of_birth : "Not specified"}</div>
          </div>
        </div>

        ${a.notes ? `<div class="animal-notes"><i class="fa-regular fa-note-sticky"></i> "${escapeHtml(a.notes)}"</div>` : ""}
      </div>

      <div class="animal-actions">
        <button type="button" class="animal-btn-status" onclick="${statusChangeFn}" title="Change status (Milking, Dry, Pregnant, Sold, Dead)">
          <i class="fa-solid fa-arrows-rotate"></i> Change Status
        </button>
        <button type="button" class="animal-btn-edit" onclick="${editFn}" title="Edit animal details">
          <i class="fa-solid fa-pen"></i> Edit
        </button>
      </div>
    </div>
  `;
}"""

# Find block of renderAnimalCardHtml
render_regex = re.compile(r'function renderAnimalCardHtml\(a, isAdmin\) \{.*?^\}', re.DOTALL | re.MULTILINE)
text = render_regex.sub(new_render_code, text, count=1)
print("Updated renderAnimalCardHtml in script.js!")

# 2. Update openAuthorAnimalModal and submitAuthorAnimalForm
new_author_modal_funcs = """function openAuthorAnimalModal(animalId = null, prefillUserId = null) {
  const modal = document.getElementById("authorAnimalModal");
  const form = document.getElementById("authorAnimalForm");
  const title = document.getElementById("authorAnimalModalTitle");
  const editIdField = document.getElementById("authorAnimalEditId");
  if (!modal || !form) return;

  populateAuthorAnimalMemberFilter(prefillUserId);
  form.reset();

  const populateFields = (a) => {
    title.innerHTML = `<i class="fa-solid fa-pen-to-square cert-modal-icon"></i> Edit Animal #${escapeHtml(a.tag_no)}`;
    editIdField.value = a.id;

    const userSelect = document.getElementById("authorAnimalUserId");
    if (userSelect) {
      if (userSelect.options.length <= 1) {
        userSelect.innerHTML = `<option value="${escapeHtml(a.user_id)}">${escapeHtml(a.user_name || a.user_id)}</option>`;
      }
      userSelect.value = a.user_id;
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
    const userSel = document.getElementById("authorAnimalUserId");
    if (userSel && prefillUserId) {
      userSel.value = prefillUserId;
    }
    modal.style.display = "flex";
  }
}

function closeAuthorAnimalModal() {
  const modal = document.getElementById("authorAnimalModal");
  if (modal) modal.style.display = "none";
}

function submitAuthorAnimalForm(e) {
  e.preventDefault();
  const authorId = localStorage.getItem("author_id");
  const editId = document.getElementById("authorAnimalEditId").value;
  let userId = document.getElementById("authorAnimalUserId") ? document.getElementById("authorAnimalUserId").value : "";
  const tagNo = document.getElementById("authorAnimalTagNo").value.trim();
  const name = document.getElementById("authorAnimalName").value.trim();
  const species = document.getElementById("authorAnimalSpecies").value;
  const breed = document.getElementById("authorAnimalBreed").value.trim();
  const dob = document.getElementById("authorAnimalDob").value;
  const lactationNo = parseInt(document.getElementById("authorAnimalLactation").value, 10) || 1;
  const calvingDate = document.getElementById("authorAnimalCalvingDate").value;
  const status = document.getElementById("authorAnimalStatus").value;
  const notes = document.getElementById("authorAnimalNotes").value.trim();

  if (editId && !userId && window.allLoadedAnimalsMap && window.allLoadedAnimalsMap[String(editId)]) {
    userId = window.allLoadedAnimalsMap[String(editId)].user_id;
  }

  if (!userId) {
    alert("Please select a Member Owner");
    return;
  }
  if (!tagNo) {
    alert("Please enter Tag / Ear number");
    return;
  }

  const payload = {
    author_id: authorId,
    user_id: userId,
    tag_no: tagNo,
    name: name,
    species: species,
    breed: breed,
    date_of_birth: dob || null,
    lactation_no: lactationNo,
    last_calving_date: calvingDate || null,
    status: status,
    notes: notes,
    is_admin: 1
  };

  const btn = document.getElementById("btnAuthorAnimalSubmit");
  if (btn) btn.disabled = true;

  const url = editId ? `${API}/api/farmer/animals/${editId}` : `${API}/api/farmer/animals`;
  const method = editId ? "PUT" : "POST";

  fetch(url, {
    method: method,
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify(payload)
  })
    .then(res => res.json())
    .then(res => {
      if (btn) btn.disabled = false;
      if (res.success) {
        alert(res.message || "Animal profile saved successfully.");
        closeAuthorAnimalModal();
        if (typeof loadAuthorAnimals === "function") loadAuthorAnimals();
        if (typeof loadNavAuthorUsers === "function") loadNavAuthorUsers();
        if (activeModalMember && String(activeModalMember.user_id) === String(userId)) {
          openMemberFullDetailsModal(userId);
        }
      } else {
        alert(res.error || "Failed to save animal.");
      }
    })
    .catch(err => {
      if (btn) btn.disabled = false;
      console.error("Error submitting animal form:", err);
      alert("Error saving animal profile.");
    });
}"""

author_modal_regex = re.compile(r'function openAuthorAnimalModal\(animalId = null, prefillUserId = null\) \{.*?^function loadFarmerAnimals\(\) \{', re.DOTALL | re.MULTILINE)
text = author_modal_regex.sub(new_author_modal_funcs + "\n\nfunction loadFarmerAnimals() {", text, count=1)
print("Updated openAuthorAnimalModal and submitAuthorAnimalForm in script.js!")

# 3. Replace changeAnimalStatusPrompt with Universal Modal functions
status_modal_funcs = """function openAnimalStatusModal(animalId, isAdmin, animalUserId = null) {
  const modal = document.getElementById("animalStatusModal");
  if (!modal) {
    // Fallback if modal not in DOM
    changeAnimalStatusPrompt(animalId, isAdmin);
    return;
  }

  const idField = document.getElementById("statusModalAnimalId");
  const adminField = document.getElementById("statusModalIsAdmin");
  const uidField = document.getElementById("statusModalUserId");
  const title = document.getElementById("animalStatusModalTitle");
  const sub = document.getElementById("animalStatusModalSub");
  const statusSel = document.getElementById("animalStatusSelect");
  const calvingDiv = document.getElementById("statusModalCalvingDiv");
  const calvingInput = document.getElementById("statusModalCalvingDate");

  if (idField) idField.value = animalId;
  if (adminField) adminField.value = isAdmin ? "1" : "0";
  if (uidField) uidField.value = animalUserId || "";

  let a = (window.allLoadedAnimalsMap && window.allLoadedAnimalsMap[String(animalId)]) || null;
  if (a) {
    if (title) title.innerHTML = `<i class="fa-solid fa-arrows-rotate cert-modal-icon"></i> Status: #${escapeHtml(a.tag_no)} (${escapeHtml(a.name || a.species)})`;
    if (sub) sub.innerText = `Current status is ${a.status}. Select the updated operational status below.`;
    if (statusSel) statusSel.value = a.status || "MILKING";
    if (calvingInput) calvingInput.value = a.last_calving_date || "";
  } else {
    if (title) title.innerHTML = `<i class="fa-solid fa-arrows-rotate cert-modal-icon"></i> Change Animal Status`;
  }

  handleAnimalStatusChangeSelect(statusSel ? statusSel.value : "");
  modal.style.display = "flex";
}

function closeAnimalStatusModal() {
  const modal = document.getElementById("animalStatusModal");
  if (modal) modal.style.display = "none";
}

function handleAnimalStatusChangeSelect(val) {
  const calvingDiv = document.getElementById("statusModalCalvingDiv");
  if (!calvingDiv) return;
  if (val === "MILKING") {
    calvingDiv.style.display = "block";
  } else {
    calvingDiv.style.display = "none";
  }
}

function submitAnimalStatusUpdate() {
  const animalId = document.getElementById("statusModalAnimalId")?.value;
  const isAdmin = document.getElementById("statusModalIsAdmin")?.value === "1";
  const userId = document.getElementById("statusModalUserId")?.value;
  const newStatus = document.getElementById("animalStatusSelect")?.value;
  const newCalvingDate = document.getElementById("statusModalCalvingDate")?.value;

  if (!animalId || !newStatus) {
    alert("Please select a status");
    return;
  }

  const authorId = localStorage.getItem("author_id") || "";
  const sessUid = localStorage.getItem("user_id") || "";
  const payload = {
    status: newStatus,
    author_id: authorId,
    user_id: isAdmin ? (userId || sessUid) : sessUid
  };
  if (newStatus === "MILKING" && newCalvingDate) {
    payload.last_calving_date = newCalvingDate;
  }

  const btn = document.getElementById("btnSubmitAnimalStatus");
  if (btn) btn.disabled = true;

  fetch(`${API}/api/farmer/animals/${animalId}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify(payload)
  })
    .then(r => r.json())
    .then(res => {
      if (btn) btn.disabled = false;
      if (res.success) {
        alert(res.message || `Animal status updated to ${newStatus}.`);
        closeAnimalStatusModal();
        if (isAdmin) {
          if (typeof loadAuthorAnimals === "function") loadAuthorAnimals();
          if (typeof loadNavAuthorUsers === "function") loadNavAuthorUsers();
          if (activeModalMember && activeModalMember.user_id) {
            openMemberFullDetailsModal(activeModalMember.user_id);
          }
        } else {
          if (typeof loadFarmerAnimals === "function") loadFarmerAnimals();
        }
      } else {
        alert(res.error || "Failed to update animal status.");
      }
    })
    .catch(err => {
      if (btn) btn.disabled = false;
      console.error("Error updating status:", err);
      alert("Error updating animal status.");
    });
}

function changeAnimalStatusPrompt(animalId, isAdmin) {
  openAnimalStatusModal(animalId, isAdmin);
}"""

old_status_prompt_regex = re.compile(r'function changeAnimalStatusPrompt\(animalId, isAdmin\) \{.*?^\}', re.DOTALL | re.MULTILINE)
text = old_status_prompt_regex.sub(status_modal_funcs, text, count=1)
print("Replaced changeAnimalStatusPrompt with modal controller in script.js!")

# 4. Enhance loadAuthorAnimals and populateAuthorAnimalMemberFilter to handle member filtering smoothly
new_filter_funcs = """function viewMemberInCattleRegister() {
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
  loadAuthorAnimals(null);
}

function loadAuthorAnimals(targetUserId = null) {
  const authorId = localStorage.getItem("author_id");
  if (!authorId) return;

  const grid = document.getElementById("authorAnimalsGrid");
  if (!grid) return;

  populateAuthorAnimalMemberFilter(targetUserId);

  let memberFilter = "";
  if (targetUserId !== null && targetUserId !== undefined) {
    memberFilter = String(targetUserId);
    const memberFilterSelect = document.getElementById("authorAnimalMemberFilter");
    if (memberFilterSelect) {
      memberFilterSelect.value = memberFilter;
    }
  } else {
    memberFilter = document.getElementById("authorAnimalMemberFilter") ? document.getElementById("authorAnimalMemberFilter").value : "";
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

function populateAuthorAnimalMemberFilter(selectedUserId = null) {
  const authorId = localStorage.getItem("author_id");
  const filterSelect = document.getElementById("authorAnimalMemberFilter");
  const formMemberSelect = document.getElementById("authorAnimalUserId");
  if (!authorId || !filterSelect) return;

  fetch(`${API}/get_users_by_author/${authorId}`)
    .then(res => res.json())
    .then(users => {
      if (!Array.isArray(users)) return;
      let optHtml = `<option value="">-- All Center Members --</option>`;
      let formOptHtml = `<option value="">-- Select Member --</option>`;
      users.forEach(u => {
        const isSel = selectedUserId && String(u.user_id) === String(selectedUserId) ? " selected" : "";
        const label = `${u.user_id} - ${u.user_name || "Member"}`;
        optHtml += `<option value="${u.user_id}"${isSel}>${label}</option>`;
        formOptHtml += `<option value="${u.user_id}">${label}</option>`;
      });
      filterSelect.innerHTML = optHtml;
      if (selectedUserId) {
        filterSelect.value = selectedUserId;
      }
      if (formMemberSelect && formMemberSelect.options.length <= 1) {
        formMemberSelect.innerHTML = formOptHtml;
      }
    })
    .catch(err => console.error("Error loading members for animal filter:", err));
}"""

old_filter_regex = re.compile(r'function viewMemberAnimals\(userId\) \{.*?^function renderAnimalCardHtml', re.DOTALL | re.MULTILINE)
text = old_filter_regex.sub(new_filter_funcs + "\n\nfunction renderAnimalCardHtml", text, count=1)
print("Updated viewMemberAnimals and loadAuthorAnimals in script.js!")

# 5. Update openMemberFullDetailsModal to cache all returned animals
old_modal_animals = """      const animals = res.data || [];
      const countEl = document.getElementById("modalMemberAnimalCount");
      if (countEl) countEl.innerText = animals.length;"""

new_modal_animals = """      const animals = res.data || [];
      const countEl = document.getElementById("modalMemberAnimalCount");
      if (countEl) countEl.innerText = animals.length;

      if (!window.allLoadedAnimalsMap) window.allLoadedAnimalsMap = {};
      animals.forEach(a => {
        window.allLoadedAnimalsMap[String(a.id)] = a;
      });"""

if old_modal_animals in text:
    text = text.replace(old_modal_animals, new_modal_animals, 1)
    print("Updated openMemberFullDetailsModal animal caching in script.js!")

with open("frontend/script.js", "w", encoding="utf-8") as f:
    f.write(text)

print("script.js patched successfully!")
