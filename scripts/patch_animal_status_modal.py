import re

print("=== ENHANCING ANIMAL STATUS MODAL (REPLACING NATIVE PROMPT) ===")

# 1. Update frontend/style.css
with open("frontend/style.css", "r", encoding="utf-8") as f:
    css_text = f.read()

status_pills_css = """
/* Animal Status Selection Pills in Modal */
.animal-status-pills {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 10px;
  margin: 14px 0 16px 0;
}
.animal-status-pill-btn {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 14px;
  border-radius: 10px;
  border: 1.5px solid #e2e8f0;
  background: #f8fafc;
  cursor: pointer;
  font-family: 'Poppins', sans-serif;
  font-weight: 600;
  font-size: 0.88rem;
  color: #334155;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  user-select: none;
  text-align: left;
}
.animal-status-pill-btn:hover {
  border-color: #cbd5e1;
  background: #f1f5f9;
  transform: translateY(-1px);
}
.animal-status-pill-btn.active {
  border-color: #1e40af;
  background: #eff6ff;
  color: #1e3a8a;
  box-shadow: 0 4px 12px rgba(30, 58, 138, 0.12);
}
.animal-status-pill-btn.active.pill-milking { border-color: #10b981; background: #ecfdf5; color: #065f46; }
.animal-status-pill-btn.active.pill-dry { border-color: #f59e0b; background: #fffbeb; color: #92400e; }
.animal-status-pill-btn.active.pill-pregnant { border-color: #8b5cf6; background: #f5f3ff; color: #5b21b6; }
.animal-status-pill-btn.active.pill-sold { border-color: #f97316; background: #fff7ed; color: #9a3412; }
.animal-status-pill-btn.active.pill-dead { border-color: #ef4444; background: #fef2f2; color: #991b1b; }

.animal-status-pill-dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  flex-shrink: 0;
}
.animal-status-pill-dot.dot-milking { background: #10b981; }
.animal-status-pill-dot.dot-dry { background: #f59e0b; }
.animal-status-pill-dot.dot-pregnant { background: #8b5cf6; }
.animal-status-pill-dot.dot-sold { background: #f97316; }
.animal-status-pill-dot.dot-dead { background: #ef4444; }

.animal-status-pill-btn .pill-check {
  margin-left: auto;
  font-size: 0.9rem;
  opacity: 0;
  transition: opacity 0.15s ease;
}
.animal-status-pill-btn.active .pill-check {
  opacity: 1;
}
"""

if ".animal-status-pills" not in css_text:
    css_text += "\n" + status_pills_css
    with open("frontend/style.css", "w", encoding="utf-8") as f:
        f.write(css_text)
    print("Added status pills CSS to frontend/style.css")

# 2. Update author.html and user.html
modal_markup = """<!-- Universal Animal Status Change Modal -->
          <div id="animalStatusModal" class="cert-modal-backdrop" style="z-index: 1400;" onclick="if(event.target===this) closeAnimalStatusModal();">
            <div class="cert-modal-card" style="max-width: 480px; position: relative;">
              <button type="button" class="cert-modal-close" onclick="closeAnimalStatusModal()" aria-label="Close modal" title="Close (Esc)">&times;</button>
              <h3 id="animalStatusModalTitle" class="cert-modal-heading" style="color: #1e3a8a; margin-top: 0; font-size: 1.18rem;">
                <i class="fa-solid fa-arrows-rotate cert-modal-icon"></i> Change Animal Status
              </h3>
              <p id="animalStatusModalSub" class="cert-modal-description" style="margin-bottom: 14px; font-size: 0.88rem; color: #64748b;">
                Select the updated operational status for this cattle.
              </p>

              <input type="hidden" id="statusModalAnimalId" value="" />
              <input type="hidden" id="statusModalIsAdmin" value="1" />
              <input type="hidden" id="statusModalUserId" value="" />
              <input type="hidden" id="animalStatusSelect" value="MILKING" />

              <label style="display:block; font-weight:600; font-size:0.85rem; margin-bottom:8px; color:#1e293b;">
                Choose Operational Status:
              </label>
              <div class="animal-status-pills" id="animalStatusPillsContainer">
                <button type="button" class="animal-status-pill-btn pill-milking active" data-status="MILKING" onclick="selectAnimalStatusPill('MILKING')">
                  <span class="animal-status-pill-dot dot-milking"></span>
                  <span>Milking</span>
                  <i class="fa-solid fa-check pill-check"></i>
                </button>
                <button type="button" class="animal-status-pill-btn pill-dry" data-status="DRY" onclick="selectAnimalStatusPill('DRY')">
                  <span class="animal-status-pill-dot dot-dry"></span>
                  <span>Dry</span>
                  <i class="fa-solid fa-check pill-check"></i>
                </button>
                <button type="button" class="animal-status-pill-btn pill-pregnant" data-status="PREGNANT" onclick="selectAnimalStatusPill('PREGNANT')">
                  <span class="animal-status-pill-dot dot-pregnant"></span>
                  <span>Pregnant</span>
                  <i class="fa-solid fa-check pill-check"></i>
                </button>
                <button type="button" class="animal-status-pill-btn pill-sold" data-status="SOLD" onclick="selectAnimalStatusPill('SOLD')">
                  <span class="animal-status-pill-dot dot-sold"></span>
                  <span>Sold</span>
                  <i class="fa-solid fa-check pill-check"></i>
                </button>
                <button type="button" class="animal-status-pill-btn pill-dead" data-status="DEAD" onclick="selectAnimalStatusPill('DEAD')" style="grid-column: span 2;">
                  <span class="animal-status-pill-dot dot-dead"></span>
                  <span>Deceased / Dead</span>
                  <i class="fa-solid fa-check pill-check"></i>
                </button>
              </div>

              <div id="statusModalCalvingDiv" style="margin-bottom: 16px; display: none;">
                <label for="statusModalCalvingDate" style="display:block; font-weight:600; font-size:0.85rem; margin-bottom:6px; color:#1e293b;">
                  New Last Calving Date (Optional)
                </label>
                <input type="date" id="statusModalCalvingDate" class="input-field" style="width:100%; padding:8px 10px; border:1px solid #cbd5e1; border-radius:8px;" />
              </div>

              <div class="cert-modal-actions" style="margin-top: 20px; display:flex; justify-content:flex-end; gap:8px;">
                <button type="button" class="btn-outline" onclick="closeAnimalStatusModal()">Cancel</button>
                <button type="button" id="btnSubmitAnimalStatus" class="btn-primary" onclick="submitAnimalStatusUpdate()">
                  <i class="fa-solid fa-check"></i> Update Status
                </button>
              </div>
            </div>
          </div>"""

for html_file in ["frontend/author.html", "frontend/user.html"]:
    with open(html_file, "r", encoding="utf-8") as f:
        html = f.read()
    
    # Replace the existing animalStatusModal block
    regex = re.compile(r'<!-- Universal Animal Status Change Modal -->.*?<div id="animalStatusModal".*?</div>\s*</div>\s*</div>', re.DOTALL)
    if regex.search(html):
        html = regex.sub(modal_markup, html, count=1)
    else:
        # Fallback if comment differs
        regex2 = re.compile(r'<div id="animalStatusModal".*?</div>\s*</div>', re.DOTALL)
        html = regex2.sub(modal_markup, html, count=1)
    
    # Update cache-busting query params to ?v=20261102_05
    html = re.sub(r'script\.js\?v=\w+', 'script.js?v=20261102_05', html)
    html = re.sub(r'style\.css\?v=\w+', 'style.css?v=20261102_05', html)

    with open(html_file, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Updated animalStatusModal and cache busters in {html_file}")

# Also update index.html cache buster
with open("frontend/index.html", "r", encoding="utf-8") as f:
    idx_html = f.read()
idx_html = re.sub(r'script\.js\?v=\w+', 'script.js?v=20261102_05', idx_html)
idx_html = re.sub(r'style\.css\?v=\w+', 'style.css?v=20261102_05', idx_html)
with open("frontend/index.html", "w", encoding="utf-8") as f:
    f.write(idx_html)
print("Updated cache busters in frontend/index.html")

# 3. Update frontend/script.js
with open("frontend/script.js", "r", encoding="utf-8") as f:
    js_text = f.read()

new_status_controller = """function ensureAnimalStatusModal() {
  let modal = document.getElementById("animalStatusModal");
  if (!modal) {
    const div = document.createElement("div");
    div.id = "animalStatusModal";
    div.className = "cert-modal-backdrop";
    div.style.zIndex = "1400";
    div.onclick = function(e) { if (e.target === div) closeAnimalStatusModal(); };
    div.innerHTML = `
      <div class="cert-modal-card" style="max-width: 480px; position: relative;">
        <button type="button" class="cert-modal-close" onclick="closeAnimalStatusModal()" aria-label="Close modal" title="Close (Esc)">&times;</button>
        <h3 id="animalStatusModalTitle" class="cert-modal-heading" style="color: #1e3a8a; margin-top: 0; font-size: 1.18rem;">
          <i class="fa-solid fa-arrows-rotate cert-modal-icon"></i> Change Animal Status
        </h3>
        <p id="animalStatusModalSub" class="cert-modal-description" style="margin-bottom: 14px; font-size: 0.88rem; color: #64748b;">
          Select the updated operational status for this cattle.
        </p>

        <input type="hidden" id="statusModalAnimalId" value="" />
        <input type="hidden" id="statusModalIsAdmin" value="1" />
        <input type="hidden" id="statusModalUserId" value="" />
        <input type="hidden" id="animalStatusSelect" value="MILKING" />

        <label style="display:block; font-weight:600; font-size:0.85rem; margin-bottom:8px; color:#1e293b;">
          Choose Operational Status:
        </label>
        <div class="animal-status-pills" id="animalStatusPillsContainer">
          <button type="button" class="animal-status-pill-btn pill-milking active" data-status="MILKING" onclick="selectAnimalStatusPill('MILKING')">
            <span class="animal-status-pill-dot dot-milking"></span>
            <span>Milking</span>
            <i class="fa-solid fa-check pill-check"></i>
          </button>
          <button type="button" class="animal-status-pill-btn pill-dry" data-status="DRY" onclick="selectAnimalStatusPill('DRY')">
            <span class="animal-status-pill-dot dot-dry"></span>
            <span>Dry</span>
            <i class="fa-solid fa-check pill-check"></i>
          </button>
          <button type="button" class="animal-status-pill-btn pill-pregnant" data-status="PREGNANT" onclick="selectAnimalStatusPill('PREGNANT')">
            <span class="animal-status-pill-dot dot-pregnant"></span>
            <span>Pregnant</span>
            <i class="fa-solid fa-check pill-check"></i>
          </button>
          <button type="button" class="animal-status-pill-btn pill-sold" data-status="SOLD" onclick="selectAnimalStatusPill('SOLD')">
            <span class="animal-status-pill-dot dot-sold"></span>
            <span>Sold</span>
            <i class="fa-solid fa-check pill-check"></i>
          </button>
          <button type="button" class="animal-status-pill-btn pill-dead" data-status="DEAD" onclick="selectAnimalStatusPill('DEAD')" style="grid-column: span 2;">
            <span class="animal-status-pill-dot dot-dead"></span>
            <span>Deceased / Dead</span>
            <i class="fa-solid fa-check pill-check"></i>
          </button>
        </div>

        <div id="statusModalCalvingDiv" style="margin-bottom: 16px; display: none;">
          <label for="statusModalCalvingDate" style="display:block; font-weight:600; font-size:0.85rem; margin-bottom:6px; color:#1e293b;">
            New Last Calving Date (Optional)
          </label>
          <input type="date" id="statusModalCalvingDate" class="input-field" style="width:100%; padding:8px 10px; border:1px solid #cbd5e1; border-radius:8px;" />
        </div>

        <div class="cert-modal-actions" style="margin-top: 20px; display:flex; justify-content:flex-end; gap:8px;">
          <button type="button" class="btn-outline" onclick="closeAnimalStatusModal()">Cancel</button>
          <button type="button" id="btnSubmitAnimalStatus" class="btn-primary" onclick="submitAnimalStatusUpdate()">
            <i class="fa-solid fa-check"></i> Update Status
          </button>
        </div>
      </div>
    `;
    document.body.appendChild(div);
    modal = div;
  }
  return modal;
}

function selectAnimalStatusPill(status) {
  const select = document.getElementById("animalStatusSelect");
  if (select) select.value = status;

  const container = document.getElementById("animalStatusPillsContainer");
  if (container) {
    const btns = container.querySelectorAll(".animal-status-pill-btn");
    btns.forEach(btn => {
      if (btn.getAttribute("data-status") === status) {
        btn.classList.add("active");
      } else {
        btn.classList.remove("active");
      }
    });
  }

  handleAnimalStatusChangeSelect(status);
}

function openAnimalStatusModal(animalId, isAdmin, animalUserId = null) {
  const modal = ensureAnimalStatusModal();

  const idField = document.getElementById("statusModalAnimalId");
  const adminField = document.getElementById("statusModalIsAdmin");
  const uidField = document.getElementById("statusModalUserId");
  const title = document.getElementById("animalStatusModalTitle");
  const sub = document.getElementById("animalStatusModalSub");
  const calvingInput = document.getElementById("statusModalCalvingDate");

  if (idField) idField.value = animalId;
  if (adminField) adminField.value = isAdmin ? "1" : "0";
  if (uidField) uidField.value = animalUserId || "";

  let a = (window.allLoadedAnimalsMap && window.allLoadedAnimalsMap[String(animalId)]) || null;
  const curStatus = a ? (a.status || "MILKING") : "MILKING";

  if (a) {
    if (title) title.innerHTML = `<i class="fa-solid fa-arrows-rotate cert-modal-icon"></i> Status: #${escapeHtml(a.tag_no)} (${escapeHtml(a.name || a.species)})`;
    if (sub) sub.innerText = `Current status is ${a.status}. Choose updated operational status below:`;
    if (calvingInput) calvingInput.value = a.last_calving_date || "";
  } else {
    if (title) title.innerHTML = `<i class="fa-solid fa-arrows-rotate cert-modal-icon"></i> Change Animal Status`;
    if (sub) sub.innerText = `Choose updated operational status below:`;
  }

  selectAnimalStatusPill(curStatus);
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
    if (typeof showToast === "function") {
      showToast("Please choose an animal status.", "warning");
    } else {
      alert("Please choose an animal status.");
    }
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
        if (typeof showToast === "function") {
          showToast(`Animal status updated to ${newStatus}.`, "success");
        } else {
          alert(`Animal status updated to ${newStatus}.`);
        }
        closeAnimalStatusModal();

        // Update local map
        if (window.allLoadedAnimalsMap && window.allLoadedAnimalsMap[String(animalId)]) {
          window.allLoadedAnimalsMap[String(animalId)].status = newStatus;
          if (newStatus === "MILKING" && newCalvingDate) {
            window.allLoadedAnimalsMap[String(animalId)].last_calving_date = newCalvingDate;
          }
        }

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
        if (typeof showToast === "function") {
          showToast(res.error || "Failed to update animal status.", "error");
        } else {
          alert(res.error || "Failed to update animal status.");
        }
      }
    })
    .catch(err => {
      if (btn) btn.disabled = false;
      console.error("Error updating status:", err);
      if (typeof showToast === "function") {
        showToast("Error updating animal status.", "error");
      } else {
        alert("Error updating animal status.");
      }
    });
}

function changeAnimalStatusPrompt(animalId, isAdmin) {
  openAnimalStatusModal(animalId, isAdmin);
}"""

# Replace the block from function openAnimalStatusModal to function changeAnimalStatusPrompt
js_regex = re.compile(r'function openAnimalStatusModal\(animalId, isAdmin, animalUserId = null\) \{.*?function changeAnimalStatusPrompt\(animalId, isAdmin\) \{.*?^\}', re.DOTALL | re.MULTILINE)

if js_regex.search(js_text):
    js_text = js_regex.sub(new_status_controller, js_text, count=1)
    with open("frontend/script.js", "w", encoding="utf-8") as f:
        f.write(js_text)
    print("Updated openAnimalStatusModal, selectAnimalStatusPill, and submitAnimalStatusUpdate in frontend/script.js!")
else:
    print("ERROR: Regex did not match openAnimalStatusModal in frontend/script.js")
