import re

# 1. Update author.html
with open('frontend/author.html', 'r', encoding='utf-8') as f:
    author_html = f.read()

old_author_btn = """                  <button type="button" id="btnSettleInBanner" onclick="toggleCurrentMemberSettlement()" class="btn-success" style="height: 36px; padding: 0 14px; font-size: 0.82rem; border-radius: 6px; display: inline-flex; align-items: center; gap: 6px;">
                    <i class="fa-solid fa-check"></i> Settle Payment
                  </button>"""

new_author_btn = """                  <button type="button" id="btnSettleInBanner" onclick="submitPayoutStatusFromBanner()" class="btn-success" style="height: 36px; padding: 0 14px; font-size: 0.82rem; border-radius: 6px; display: inline-flex; align-items: center; gap: 6px;">
                    <i class="fa-solid fa-check"></i> Submit
                  </button>"""

author_norm = author_html.replace('\r\n', '\n')
if old_author_btn in author_norm:
    author_norm = author_norm.replace(old_author_btn, new_author_btn, 1)
    print("[OK] Updated button in author.html to 'Submit'")
else:
    print("[WARN] old_author_btn not found in author.html, checking regex...")
    author_norm = re.sub(
        r'<button[^>]*id="btnSettleInBanner"[^>]*>.*?Settle Payment.*?</button>',
        new_author_btn,
        author_norm,
        flags=re.DOTALL
    )
    print("[OK] Replaced with regex in author.html")

author_norm = re.sub(r'script\.js\?v=[^\"]+', 'script.js?v=20261102_11', author_norm)
author_norm = re.sub(r'style\.css\?v=[^\"]+', 'style.css?v=20261102_11', author_norm)

with open('frontend/author.html', 'w', encoding='utf-8') as f:
    f.write(author_norm)

# 2. Update script.js
with open('frontend/script.js', 'r', encoding='utf-8') as f:
    script_js = f.read()

script_norm = script_js.replace('\r\n', '\n')

old_p_banner1 = """          if (pBannerBtn) {
            pBannerBtn.innerHTML = `<i class="fa-solid fa-rotate-left"></i> Reopen Payment`;
            pBannerBtn.className = "btn-outline";
          }"""

new_p_banner1 = """          if (pBannerBtn) {
            pBannerBtn.innerHTML = `<i class="fa-solid fa-check"></i> Submit`;
            pBannerBtn.className = "btn-success";
          }"""

old_p_banner2 = """          if (pBannerBtn) {
            pBannerBtn.innerHTML = `<i class="fa-solid fa-check"></i> Settle Payment`;
            pBannerBtn.className = "btn-success";
          }"""

new_p_banner2 = """          if (pBannerBtn) {
            pBannerBtn.innerHTML = `<i class="fa-solid fa-check"></i> Submit`;
            pBannerBtn.className = "btn-success";
          }"""

if old_p_banner1 in script_norm:
    script_norm = script_norm.replace(old_p_banner1, new_p_banner1, 1)
    print("[OK] Updated Reopen Payment to Submit in script.js")

if old_p_banner2 in script_norm:
    script_norm = script_norm.replace(old_p_banner2, new_p_banner2, 1)
    print("[OK] Updated Settle Payment to Submit in script.js")

# Add submitPayoutStatusFromBanner
target_fn_loc = """function toggleCurrentMemberSettlement() {"""

submit_fn_code = """function submitPayoutStatusFromBanner() {
  const sel = document.getElementById("authorPassbookSupplierSelect");
  const userId = sel ? sel.value.trim() : "";
  if (!userId || userId === "OVERALL") {
    if (typeof showToast === "function") {
      showToast("Please select a specific member first.", "warning");
    } else {
      alert("Please select a specific individual member from the dropdown first.");
    }
    if (sel) sel.focus();
    return;
  }

  const pSelect = document.getElementById("payoutStatusSelect");
  let targetStatus;
  if (pSelect && pSelect.value) {
    const isCurrentSettled = Boolean(_currentMemberSettled);
    const isDropdownSettled = pSelect.value === "SETTLED";
    if (isDropdownSettled !== isCurrentSettled) {
      targetStatus = pSelect.value;
    } else {
      targetStatus = isCurrentSettled ? "NOT_SETTLED" : "SETTLED";
    }
  } else {
    targetStatus = _currentMemberSettled ? "NOT_SETTLED" : "SETTLED";
  }

  setMemberSettlementStatus(userId, targetStatus);
}
window.submitPayoutStatusFromBanner = submitPayoutStatusFromBanner;

function toggleCurrentMemberSettlement() {"""

if target_fn_loc in script_norm and "function submitPayoutStatusFromBanner" not in script_norm:
    script_norm = script_norm.replace(target_fn_loc, submit_fn_code, 1)
    print("[OK] Injected submitPayoutStatusFromBanner into script.js")

with open('frontend/script.js', 'w', encoding='utf-8') as f:
    f.write(script_norm)

# 3. Bump cache busters in user.html and index.html
for path in ['frontend/user.html', 'frontend/index.html']:
    with open(path, 'r', encoding='utf-8') as f:
        html = f.read()
    html = re.sub(r'script\.js\?v=[^\"]+', 'script.js?v=20261102_11', html)
    html = re.sub(r'style\.css\?v=[^\"]+', 'style.css?v=20261102_11', html)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(html)

print("SUCCESS: All frontend files patched with 'Submit' button name and cache buster bumped!")
