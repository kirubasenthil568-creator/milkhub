import re

# 1. Update frontend/author.html
with open('frontend/author.html', 'r', encoding='utf-8') as f:
    author_html = f.read()

modal_html = """          <!-- AUDIT TRAIL MODAL (MILK RECORD EDIT AUDIT HISTORY) -->
          <div id="auditTrailModal" class="modal auto-style-8784d9" onclick="if(event.target===this)closeAuditTrailModal()">
            <div class="modal-content erp-card auto-style-1bb069" style="max-width:540px; width:95%; border-radius:12px; box-shadow:0 12px 36px rgba(0,0,0,0.25);">
              <span onclick="closeAuditTrailModal()" class="auto-style-432b50" title="Close modal">&times;</span>
              <h3 class="auto-style-e0dc64" style="color:var(--primary); display:flex; align-items:center; gap:8px;">
                <i class="fa-solid fa-clock-rotate-left"></i> Edit Audit History
              </h3>
              <div id="userAuditHistoryBox" style="max-height:360px; overflow-y:auto; padding-right:4px;">
                <!-- Audit records -->
              </div>
              <div style="display:flex; justify-content:flex-end; margin-top:16px; padding-top:10px; border-top:1px solid var(--border);">
                <button type="button" class="btn-outline" onclick="closeAuditTrailModal()" style="padding:6px 16px; font-size:0.85rem; border-radius:6px;">Close</button>
              </div>
            </div>
          </div>
"""

if 'id="auditTrailModal"' not in author_html:
    target_pos = author_html.find('</div><!-- content -->')
    if target_pos != -1:
        author_html = author_html[:target_pos] + modal_html + "\n        " + author_html[target_pos:]
        print("Added #auditTrailModal to author.html")
    else:
        print("ERROR: could not find insertion point in author.html")
else:
    print("auditTrailModal already exists in author.html")

# Bump cache buster in author.html
author_html = re.sub(r'script\.js\?v=[^\"]+', 'script.js?v=20261102_09', author_html)
author_html = re.sub(r'style\.css\?v=[^\"]+', 'style.css?v=20261102_09', author_html)

with open('frontend/author.html', 'w', encoding='utf-8') as f:
    f.write(author_html)

# 2. Update frontend/user.html
with open('frontend/user.html', 'r', encoding='utf-8') as f:
    user_html = f.read()

# Update auditTrailModal in user.html if needed
old_user_modal = """          <!-- AUDIT TRAIL MODAL -->
          <div id="auditTrailModal" class="modal auto-style-8784d9">
            <div class="modal-content erp-card auto-style-1bb069">
              <span onclick="closeAuditTrailModal()" class="auto-style-432b50">&times;</span>
              <h3 class="auto-style-e0dc64"><i class="fa-solid fa-clock-rotate-left"></i> Edit History (Audit Trail)</h3>
              <div id="userAuditHistoryBox" class="auto-style-fc38ef">
                <!-- Audit records -->
              </div>
            </div>
          </div>"""

new_user_modal = """          <!-- AUDIT TRAIL MODAL -->
          <div id="auditTrailModal" class="modal auto-style-8784d9" onclick="if(event.target===this)closeAuditTrailModal()">
            <div class="modal-content erp-card auto-style-1bb069" style="max-width:540px; width:95%; border-radius:12px; box-shadow:0 12px 36px rgba(0,0,0,0.25);">
              <span onclick="closeAuditTrailModal()" class="auto-style-432b50" title="Close modal">&times;</span>
              <h3 class="auto-style-e0dc64" style="color:var(--primary); display:flex; align-items:center; gap:8px;">
                <i class="fa-solid fa-clock-rotate-left"></i> Edit History (Audit Trail)
              </h3>
              <div id="userAuditHistoryBox" style="max-height:360px; overflow-y:auto; padding-right:4px;">
                <!-- Audit records -->
              </div>
              <div style="display:flex; justify-content:flex-end; margin-top:16px; padding-top:10px; border-top:1px solid var(--border);">
                <button type="button" class="btn-outline" onclick="closeAuditTrailModal()" style="padding:6px 16px; font-size:0.85rem; border-radius:6px;">Close</button>
              </div>
            </div>
          </div>"""

user_html_norm = user_html.replace('\r\n', '\n')
if old_user_modal in user_html_norm:
    user_html_norm = user_html_norm.replace(old_user_modal, new_user_modal, 1)
    print("Updated #auditTrailModal in user.html")

user_html_norm = re.sub(r'script\.js\?v=[^\"]+', 'script.js?v=20261102_09', user_html_norm)
user_html_norm = re.sub(r'style\.css\?v=[^\"]+', 'style.css?v=20261102_09', user_html_norm)

with open('frontend/user.html', 'w', encoding='utf-8') as f:
    f.write(user_html_norm)

# 3. Update frontend/script.js
with open('frontend/script.js', 'r', encoding='utf-8') as f:
    script_js = f.read()

old_script_target = """function openAuditTrailModal(recordId) {
  const auditBox = document.getElementById("userAuditHistoryBox");
  if (!auditBox) return;
  auditBox.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Loading history...';

  fetch(`${API}/get_milk_record_audit/${recordId}`)
    .then(res => res.json())
    .then(res => {
      if (res.success && res.audit.length > 0) {
        auditBox.innerHTML = res.audit.map(log => {
          const dateStr = new Date(log.changed_at).toLocaleString();
          return `
            <div style="border-bottom:1px solid var(--border); padding:8px 0; line-height:1.4;">
              <strong>${log.changed_by}</strong> changed field <strong>${log.field_name}</strong>
              <br/>Old: <span style="text-decoration:line-through; color:#ef4444;">${log.old_value}</span> &rarr; New: <span style="color:#10b981; font-weight:bold;">${log.new_value}</span>
              <br/><span style="font-size:0.7rem; color:var(--muted);">${dateStr}</span>
            </div>
          `;
        }).join("");
      } else {
        auditBox.innerHTML = '<div style="padding:10px 0; text-align:center; color:var(--muted);">No changes have been made to this record.</div>';
      }
    })
    .catch(() => {
      auditBox.innerHTML = '<span style="color:#ef4444;">Failed to load audit history.</span>';
    });

  const modal = document.getElementById("auditTrailModal");
  if (modal) modal.style.display = "flex";
}

function closeAuditTrailModal() {
  const modal = document.getElementById("auditTrailModal");
  if (modal) modal.style.display = "none";
}"""

new_script_replacement = """function ensureAuditTrailModal() {
  let modal = document.getElementById("auditTrailModal");
  if (!modal) {
    modal = document.createElement("div");
    modal.id = "auditTrailModal";
    modal.className = "modal auto-style-8784d9";
    modal.style.display = "none";
    modal.setAttribute("onclick", "if(event.target===this)closeAuditTrailModal()");
    modal.innerHTML = `
      <div class="modal-content erp-card auto-style-1bb069" style="max-width:540px; width:95%; border-radius:12px; box-shadow:0 12px 36px rgba(0,0,0,0.25);">
        <span onclick="closeAuditTrailModal()" class="auto-style-432b50" title="Close">&times;</span>
        <h3 class="auto-style-e0dc64" style="color:var(--primary); display:flex; align-items:center; gap:8px;">
          <i class="fa-solid fa-clock-rotate-left"></i> Edit Audit History
        </h3>
        <div id="userAuditHistoryBox" style="max-height:360px; overflow-y:auto; padding-right:4px;"></div>
        <div style="display:flex; justify-content:flex-end; margin-top:16px; padding-top:10px; border-top:1px solid var(--border);">
          <button type="button" class="btn-outline" onclick="closeAuditTrailModal()" style="padding:6px 16px; font-size:0.85rem; border-radius:6px;">Close</button>
        </div>
      </div>
    `;
    document.body.appendChild(modal);
  }
  return modal;
}

function openAuditTrailModal(recordId) {
  if (!recordId) return;
  const modal = ensureAuditTrailModal();
  const auditBox = document.getElementById("userAuditHistoryBox");
  if (modal) modal.style.display = "flex";

  if (auditBox) {
    auditBox.innerHTML = `
      <div style="text-align:center; padding:24px 0; color:var(--muted);">
        <i class="fa-solid fa-spinner fa-spin" style="font-size:1.5rem; color:var(--primary); margin-bottom:8px;"></i>
        <div>Loading audit history for record #${recordId}...</div>
      </div>
    `;
  }

  fetch(`${API}/get_milk_record_audit/${recordId}`, { credentials: "include" })
    .then(res => res.json())
    .then(res => {
      if (!auditBox) return;
      if (!res.success) {
        auditBox.innerHTML = `
          <div style="background:#fff5f5; border:1px solid #feb2b2; border-radius:8px; padding:16px; color:#c53030; text-align:center;">
            <i class="fa-solid fa-circle-exclamation" style="font-size:1.2rem; margin-bottom:6px;"></i>
            <div>${escapeHtml(res.message || res.error || "Unable to fetch audit trail.")}</div>
          </div>
        `;
        return;
      }

      let metaHtml = `
        <div style="background:var(--card-bg, #f7fafc); border:1px solid var(--border); border-radius:8px; padding:10px 14px; margin-bottom:14px; font-size:0.85rem; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
          <div>
            <strong>Record #${recordId}</strong>
            <span style="margin-left:8px; font-size:0.75rem; padding:2px 8px; border-radius:12px; background:${res.source === 'ANALYZER' ? '#ebf8ff' : res.source === 'MANUAL_OVERRIDE' ? '#fefcbf' : '#edf2f7'}; color:${res.source === 'ANALYZER' ? '#2b6cb0' : res.source === 'MANUAL_OVERRIDE' ? '#b7791f' : '#4a5568'}; font-weight:600;">
              Source: ${escapeHtml(res.source || 'MANUAL')}
            </span>
          </div>
          ${res.override_reason ? `<div style="font-size:0.78rem; color:#744210; font-style:italic;">Reason: ${escapeHtml(res.override_reason)}</div>` : ''}
        </div>
      `;

      if (res.audit && res.audit.length > 0) {
        const rowsHtml = res.audit.map(log => {
          const dateStr = log.changed_at ? new Date(log.changed_at).toLocaleString() : "-";
          const isDelete = log.field_name === "DELETED";
          return `
            <div style="border-bottom:1px solid var(--border); padding:10px 0; line-height:1.45; font-size:0.85rem;">
              <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
                <span style="font-weight:600; color:var(--dark);"><i class="fa-solid fa-user-pen" style="color:var(--primary); margin-right:4px;"></i> ${escapeHtml(log.changed_by || 'Admin')}</span>
                <span style="font-size:0.72rem; color:var(--muted);">${dateStr}</span>
              </div>
              ${isDelete ? `
                <div style="color:#e53e3e; font-weight:600;"><i class="fa-solid fa-trash"></i> Record was deleted (${escapeHtml(log.old_value || '')})</div>
              ` : `
                <div style="color:#4a5568;">
                  Field: <strong style="color:var(--dark);">${escapeHtml(log.field_name || '')}</strong>
                </div>
                <div style="font-size:0.8rem; margin-top:2px;">
                  Old: <span style="text-decoration:line-through; color:#e53e3e; background:#fff5f5; padding:1px 4px; border-radius:3px;">${escapeHtml(String(log.old_value ?? ''))}</span>
                  &rarr;
                  New: <span style="color:#10b981; font-weight:600; background:#f0fdf4; padding:1px 4px; border-radius:3px;">${escapeHtml(String(log.new_value ?? ''))}</span>
                </div>
              `}
            </div>
          `;
        }).join("");
        auditBox.innerHTML = metaHtml + rowsHtml;
      } else {
        auditBox.innerHTML = metaHtml + `
          <div style="padding:24px 0; text-align:center; color:var(--muted); font-size:0.9rem;">
            <i class="fa-solid fa-file-circle-check" style="font-size:1.8rem; color:#10b981; margin-bottom:8px; display:block;"></i>
            <strong>Original Record Intact</strong>
            <div style="font-size:0.8rem; margin-top:4px;">No changes or manual overrides have been made to this record.</div>
          </div>
        `;
      }
    })
    .catch(err => {
      console.error("Audit load error:", err);
      if (auditBox) {
        auditBox.innerHTML = `
          <div style="background:#fff5f5; border:1px solid #feb2b2; border-radius:8px; padding:14px; color:#c53030; text-align:center; font-size:0.85rem;">
            <i class="fa-solid fa-triangle-exclamation" style="margin-right:6px;"></i> Failed to load audit history. Check connection or session.
          </div>
        `;
      }
    });
}

function closeAuditTrailModal() {
  const modal = document.getElementById("auditTrailModal");
  if (modal) modal.style.display = "none";
}

document.addEventListener("keydown", function(e) {
  if (e.key === "Escape") {
    const modal = document.getElementById("auditTrailModal");
    if (modal && modal.style.display === "flex") {
      closeAuditTrailModal();
    }
  }
});"""

script_js_norm = script_js.replace('\r\n', '\n')
if old_script_target in script_js_norm:
    script_js_norm = script_js_norm.replace(old_script_target, new_script_replacement, 1)
    with open('frontend/script.js', 'w', encoding='utf-8') as f:
        f.write(script_js_norm)
    print("SUCCESS: Patched frontend/script.js")
else:
    print("ERROR: old_script_target not found in frontend/script.js")

# 4. Bump index.html cache busters
with open('frontend/index.html', 'r', encoding='utf-8') as f:
    idx_html = f.read()

idx_html = re.sub(r'script\.js\?v=[^\"]+', 'script.js?v=20261102_09', idx_html)
idx_html = re.sub(r'style\.css\?v=[^\"]+', 'style.css?v=20261102_09', idx_html)
with open('frontend/index.html', 'w', encoding='utf-8') as f:
    f.write(idx_html)
print("SUCCESS: All frontend files updated and cache buster bumped to 20261102_09")
