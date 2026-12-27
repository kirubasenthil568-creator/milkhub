import re
import os

print("=== STARTING CATTLE CHANGE & EDIT ENHANCEMENT ===")

# ----------------------------------------------------------------------
# 1. Update backend/app.py
# ----------------------------------------------------------------------
with open("backend/app.py", "r", encoding="utf-8") as f:
    app_code = f.read()

# Fix get_tenant_and_farmer so admin doesn't inherit sess_uid
old_target_uid = 'target_uid = user_id if (user_id is not None and str(user_id).strip() != "") else sess_uid\n        return target_uid, sess_aid, None'
new_target_uid = 'target_uid = user_id if (user_id is not None and str(user_id).strip() != "") else None\n        return target_uid, sess_aid, None'

if old_target_uid in app_code:
    app_code = app_code.replace(old_target_uid, new_target_uid, 1)
    print("Updated get_tenant_and_farmer in app.py!")
else:
    print("target_uid pattern not found in app.py, checking...")

# Fix animal detail query for admin in api_farmer_animal_detail
old_detail_query = """        # Strict ownership verification
        if user_id:
            cur.execute(\"\"\"
                SELECT * FROM animals
                WHERE id = %s AND user_id = %s AND author_id = %s
            \"\"\", (id, user_id, author_id))
        else:
            cur.execute(\"\"\"
                SELECT * FROM animals
                WHERE id = %s AND author_id = %s
            \"\"\", (id, author_id))"""

new_detail_query = """        # Strict ownership verification: Farmer restricted to own animals; Admin has access to all animals in their center
        if is_farmer:
            cur.execute(\"\"\"
                SELECT * FROM animals
                WHERE id = %s AND user_id = %s AND author_id = %s
            \"\"\", (id, user_id, author_id))
        else:
            cur.execute(\"\"\"
                SELECT * FROM animals
                WHERE id = %s AND author_id = %s
            \"\"\", (id, author_id))"""

if old_detail_query in app_code:
    app_code = app_code.replace(old_detail_query, new_detail_query, 1)
    print("Updated api_farmer_animal_detail ownership check in app.py!")
else:
    print("Old detail query pattern not matched in app.py!")

with open("backend/app.py", "w", encoding="utf-8") as f:
    f.write(app_code)

# ----------------------------------------------------------------------
# 2. Update frontend/author.html
# ----------------------------------------------------------------------
with open("frontend/author.html", "r", encoding="utf-8") as f:
    author_html = f.read()

# Add inline z-index to authorAnimalModal
if '<div id="authorAnimalModal" class="cert-modal-backdrop">' in author_html:
    author_html = author_html.replace(
        '<div id="authorAnimalModal" class="cert-modal-backdrop">',
        '<div id="authorAnimalModal" class="cert-modal-backdrop" style="z-index: 1300;">',
        1
    )
    print("Set z-index 1300 on authorAnimalModal in author.html!")

# Add Change Status Modal if not already present
status_modal_html = """
          <!-- Universal Animal Status Change Modal -->
          <div id="animalStatusModal" class="cert-modal-backdrop" style="z-index: 1400;">
            <div class="cert-modal-card" style="max-width: 440px;">
              <span class="cert-modal-close" onclick="closeAnimalStatusModal()">&times;</span>
              <h3 id="animalStatusModalTitle" class="cert-modal-heading" style="color: #1e3a8a; margin-top: 0; font-size: 1.15rem;">
                <i class="fa-solid fa-arrows-rotate cert-modal-icon"></i> Change Animal Status
              </h3>
              <p id="animalStatusModalSub" class="cert-modal-description" style="margin-bottom: 14px; font-size: 0.85rem; color: #64748b;">
                Select the new operational status for this cattle.
              </p>

              <input type="hidden" id="statusModalAnimalId" value="" />
              <input type="hidden" id="statusModalIsAdmin" value="1" />
              <input type="hidden" id="statusModalUserId" value="" />

              <div style="margin-bottom: 16px;">
                <label for="animalStatusSelect" style="display:block; font-weight:600; font-size:0.85rem; margin-bottom:6px; color:#1e293b;">
                  Operational Status *
                </label>
                <select id="animalStatusSelect" class="input-field" style="width:100%; padding:10px 12px; border:1px solid #cbd5e1; border-radius:8px; font-weight:600; font-size:0.92rem; background:#fff;" onchange="handleAnimalStatusChangeSelect(this.value)">
                  <option value="MILKING">🟢 MILKING — Active Lactation</option>
                  <option value="DRY">🟡 DRY — Non-Lactating / Rest</option>
                  <option value="PREGNANT">🟣 PREGNANT — Expecting Calving</option>
                  <option value="SOLD">🟠 SOLD — Transferred / Sold</option>
                  <option value="DEAD">🔴 DEAD — Deceased / Inactive</option>
                </select>
              </div>

              <div id="statusModalCalvingDiv" style="margin-bottom: 16px; display: none;">
                <label for="statusModalCalvingDate" style="display:block; font-weight:600; font-size:0.85rem; margin-bottom:6px; color:#1e293b;">
                  New Last Calving Date (Optional)
                </label>
                <input type="date" id="statusModalCalvingDate" class="input-field" style="width:100%; padding:8px 10px; border:1px solid #cbd5e1; border-radius:8px;" />
              </div>

              <div class="cert-modal-actions" style="margin-top: 18px; display:flex; justify-content:flex-end; gap:8px;">
                <button type="button" class="btn-outline" onclick="closeAnimalStatusModal()">Cancel</button>
                <button type="button" id="btnSubmitAnimalStatus" class="btn-primary" onclick="submitAnimalStatusUpdate()">
                  <i class="fa-solid fa-check"></i> Update Status
                </button>
              </div>
            </div>
          </div>
"""

if 'id="animalStatusModal"' not in author_html:
    # Insert right after authorAnimalModal closing </div>
    marker = '</div>\n          </div>\n\n          <div id="memberDetailsModal"'
    if marker in author_html:
        author_html = author_html.replace(marker, '</div>\n          </div>\n' + status_modal_html + '\n          <div id="memberDetailsModal"', 1)
        print("Injected animalStatusModal into author.html!")
    else:
        # Fallback placement
        author_html = author_html.replace('<div id="memberDetailsModal"', status_modal_html + '\n          <div id="memberDetailsModal"', 1)
        print("Injected animalStatusModal (fallback) into author.html!")

# In memberDetailsModal, add Open in Cattle Register button
old_member_btn_row = """              <!-- Member Animals List -->
              <div class="member-animals-section-title">
                <span><i class="fa-solid fa-cow"></i> Registered Cattle &amp; Livestock (<span id="modalMemberAnimalCount">0</span>)</span>
                <button type="button" class="btn-primary member-modal-btn-add" onclick="addAnimalForCurrentModalMember()">
                  <i class="fa-solid fa-plus"></i> Add Animal
                </button>
              </div>"""

new_member_btn_row = """              <!-- Member Animals List -->
              <div class="member-animals-section-title" style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
                <span><i class="fa-solid fa-cow"></i> Registered Cattle &amp; Livestock (<span id="modalMemberAnimalCount">0</span>)</span>
                <div style="display:flex; gap:8px;">
                  <button type="button" class="btn-outline" onclick="viewMemberInCattleRegister()" style="font-size:0.8rem; padding:6px 12px; border-color:#2563eb; color:#2563eb;" title="Open this member's cattle in the main Cattle Register table">
                    <i class="fa-solid fa-arrow-up-right-from-square"></i> Open in Cattle Register
                  </button>
                  <button type="button" class="btn-primary member-modal-btn-add" onclick="addAnimalForCurrentModalMember()">
                    <i class="fa-solid fa-plus"></i> Add Animal
                  </button>
                </div>
              </div>"""

if old_member_btn_row in author_html:
    author_html = author_html.replace(old_member_btn_row, new_member_btn_row, 1)
    print("Added 'Open in Cattle Register' button into memberDetailsModal in author.html!")

with open("frontend/author.html", "w", encoding="utf-8") as f:
    f.write(author_html)

# ----------------------------------------------------------------------
# 3. Update frontend/user.html (Farmer Side)
# ----------------------------------------------------------------------
with open("frontend/user.html", "r", encoding="utf-8") as f:
    user_html = f.read()

if 'id="animalStatusModal"' not in user_html:
    user_html = user_html.replace(
        '<div id="userAnimalModal"',
        status_modal_html.replace('statusModalIsAdmin" value="1"', 'statusModalIsAdmin" value="0"') + '\n          <div id="userAnimalModal"',
        1
    )
    print("Injected animalStatusModal into user.html!")

with open("frontend/user.html", "w", encoding="utf-8") as f:
    f.write(user_html)

print("HTML updates applied successfully!")
