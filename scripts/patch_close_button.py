import re

print("=== APPLYING CLOSE BUTTON ENHANCEMENT ===")

# 1. Update frontend/style.css
with open("frontend/style.css", "r", encoding="utf-8") as f:
    css = f.read()

# Replace .cert-modal-close
old_close_css = ".cert-modal-close { position: absolute; right: 18px; top: 16px; font-size: 1.5rem; cursor: pointer; color: #64748b; }"
new_close_css = """.cert-modal-close {
  position: absolute;
  right: 18px;
  top: 16px;
  width: 34px;
  height: 34px;
  border-radius: 50%;
  background: #f1f5f9;
  border: 1px solid #cbd5e1;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.35rem;
  line-height: 1;
  cursor: pointer;
  color: #475569;
  transition: all 0.2s ease;
  z-index: 20;
}
.cert-modal-close:hover {
  background: #fee2e2;
  color: #dc2626;
  border-color: #fca5a5;
  transform: scale(1.08);
}"""

if old_close_css in css:
    css = css.replace(old_close_css, new_close_css, 1)
    print("Updated .cert-modal-close in style.css!")
else:
    print("Old .cert-modal-close not matched in style.css, checking regex...")
    css = re.sub(r'\.cert-modal-close\s*\{[^}]+\}', new_close_css, css, count=1)
    print("Replaced .cert-modal-close via regex in style.css!")

# Update .member-details-modal-card to include position: relative;
old_card_css = """.member-details-modal-card {
  max-width: 780px;"""
new_card_css = """.member-details-modal-card {
  position: relative;
  max-width: 780px;"""

if old_card_css in css:
    css = css.replace(old_card_css, new_card_css, 1)
    print("Added position: relative to .member-details-modal-card in style.css!")
else:
    print(".member-details-modal-card not matched in style.css!")

with open("frontend/style.css", "w", encoding="utf-8") as f:
    f.write(css)

# 2. Update frontend/author.html
with open("frontend/author.html", "r", encoding="utf-8") as f:
    author_html = f.read()

# Add backdrop click and footer close to memberDetailsModal
old_member_modal_tag = '<div id="memberDetailsModal" class="cert-modal-backdrop">'
new_member_modal_tag = '<div id="memberDetailsModal" class="cert-modal-backdrop" onclick="if(event.target===this) closeMemberDetailsModal();">'

if old_member_modal_tag in author_html:
    author_html = author_html.replace(old_member_modal_tag, new_member_modal_tag, 1)
    print("Added backdrop click listener to memberDetailsModal!")

old_close_span = '<span class="cert-modal-close" onclick="closeMemberDetailsModal()">&times;</span>'
new_close_span = '<button type="button" class="cert-modal-close" onclick="closeMemberDetailsModal()" aria-label="Close modal" title="Close (Esc)">&times;</button>'

if old_close_span in author_html:
    author_html = author_html.replace(old_close_span, new_close_span, 1)
    print("Converted cert-modal-close to accessible button in author.html!")

# Add footer close button if not present
old_modal_end = """              <div id="modalMemberAnimalsContainer" class="animal-grid">
                <div class="animals-loading-card">
                  <i class="fa-solid fa-spinner fa-spin"></i> Loading cattle details...
                </div>
              </div>
            </div>
          </div>"""

new_modal_end = """              <div id="modalMemberAnimalsContainer" class="animal-grid">
                <div class="animals-loading-card">
                  <i class="fa-solid fa-spinner fa-spin"></i> Loading cattle details...
                </div>
              </div>

              <div style="margin-top: 24px; padding-top: 14px; border-top: 1px solid #e2e8f0; display: flex; justify-content: flex-end; gap: 8px;">
                <button type="button" class="btn-outline" onclick="closeMemberDetailsModal()" style="padding: 7px 18px; font-weight: 600;">
                  <i class="fa-solid fa-xmark"></i> Close
                </button>
              </div>
            </div>
          </div>"""

if old_modal_end in author_html:
    author_html = author_html.replace(old_modal_end, new_modal_end, 1)
    print("Added footer close button in memberDetailsModal!")
else:
    # Try CRLF
    old_modal_end_crlf = old_modal_end.replace('\n', '\r\n')
    if old_modal_end_crlf in author_html:
        author_html = author_html.replace(old_modal_end_crlf, new_modal_end.replace('\n', '\r\n'), 1)
        print("Added footer close button in memberDetailsModal (CRLF)!")
    else:
        print("Footer target not found in author.html!")

with open("frontend/author.html", "w", encoding="utf-8") as f:
    f.write(author_html)

# 3. Add global Escape key listener in frontend/script.js
with open("frontend/script.js", "r", encoding="utf-8") as f:
    script_js = f.read()

escape_listener = """
// Global ESC key listener to dismiss open dialogs
document.addEventListener("keydown", function(e) {
  if (e.key === "Escape") {
    if (typeof closeAnimalStatusModal === "function") closeAnimalStatusModal();
    if (typeof closeAuthorAnimalModal === "function") closeAuthorAnimalModal();
    if (typeof closeMemberDetailsModal === "function") closeMemberDetailsModal();
    if (typeof closeFarmerAnimalModal === "function") closeFarmerAnimalModal();
    if (typeof closeExportFormatModal === "function") closeExportFormatModal();
  }
});
"""

if "closeMemberDetailsModal" in escape_listener and "Global ESC key listener" not in script_js:
    script_js = script_js.rstrip() + "\n" + escape_listener + "\n"
    with open("frontend/script.js", "w", encoding="utf-8") as f:
        f.write(script_js)
    print("Added global ESC key listener to script.js!")

print("=== CLOSE BUTTON PATCH COMPLETED ===")
