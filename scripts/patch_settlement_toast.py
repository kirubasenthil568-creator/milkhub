with open('frontend/script.js', 'r', encoding='utf-8') as f:
    js = f.read()

target = """function setMemberSettlementStatus(userId, status) {
  const aid = localStorage.getItem("author_id");
  if (!aid) {
    alert("Center Admin session required.");
    return;
  }
  const range = getAuthorPassbookDateRange();
  const fromDate = range.from;
  const toDate = range.to;

  const btn = document.getElementById("btnTogglePayoutSettlement");
  const bannerBtn = document.getElementById("btnSettleInBanner");
  if (btn) btn.disabled = true;
  if (bannerBtn) bannerBtn.disabled = true;

  fetch(`${API}/api/admin/set_payout_settlement_status`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({
      author_id: aid,
      user_id: userId,
      from_date: fromDate,
      to_date: toDate,
      status: status
    })
  })
    .then(r => r.json())
    .then(res => {
      if (btn) btn.disabled = false;
      if (bannerBtn) bannerBtn.disabled = false;
      if (!res.success) {
        alert(res.error || "Failed to update settlement status.");
        return;
      }
      
      // Reload both passbook and overall report so that both reflect the new status
      loadAuthorPassbook();
      const ovTab = document.getElementById("portalTabOverallReport");
      if (ovTab && ovTab.style.display !== "none" && !ovTab.classList.contains("is-hidden")) {
        loadAuthorOverallReport();
      } else {
        // Silently refresh overall report cache in background
        fetch(`${API}/api/farmer/passbook?author_id=${encodeURIComponent(aid)}&user_id=OVERALL&from=${encodeURIComponent(fromDate)}&to=${encodeURIComponent(toDate)}`, { credentials: "include" })
          .then(r => r.json())
          .then(d => {
            if (d.success && Array.isArray(d.overall_members)) {
              _overallReportCache = d.overall_members;
            }
          }).catch(() => {});
      }
    })
    .catch(() => {
      if (btn) btn.disabled = false;
      if (bannerBtn) bannerBtn.disabled = false;
      alert("Error connecting to server to update settlement status.");
    });
}"""

replacement = """function setMemberSettlementStatus(userId, status) {
  const aid = localStorage.getItem("author_id");
  if (!aid) {
    if (typeof showToast === "function") {
      showToast("Center Admin session required.", "danger");
    } else {
      alert("Center Admin session required.");
    }
    return;
  }
  const range = getAuthorPassbookDateRange();
  const fromDate = range.from;
  const toDate = range.to;

  const btn = document.getElementById("btnTogglePayoutSettlement");
  const bannerBtn = document.getElementById("btnSettleInBanner");
  if (btn) btn.disabled = true;
  if (bannerBtn) bannerBtn.disabled = true;

  fetch(`${API}/api/admin/set_payout_settlement_status`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({
      author_id: aid,
      user_id: userId,
      from_date: fromDate,
      to_date: toDate,
      status: status
    })
  })
    .then(r => r.json())
    .then(res => {
      if (btn) btn.disabled = false;
      if (bannerBtn) bannerBtn.disabled = false;
      if (!res.success) {
        if (typeof showToast === "function") {
          showToast(res.error || "Failed to update settlement status.", "danger");
        } else {
          alert(res.error || "Failed to update settlement status.");
        }
        return;
      }
      
      if (typeof showToast === "function") {
        showToast(res.message || "Settlement status updated successfully.", "success");
      }
      
      // Reload both passbook and overall report so that both reflect the new status
      loadAuthorPassbook();
      const ovTab = document.getElementById("portalTabOverallReport");
      if (ovTab && ovTab.style.display !== "none" && !ovTab.classList.contains("is-hidden")) {
        loadAuthorOverallReport();
      } else {
        // Silently refresh overall report cache in background
        fetch(`${API}/api/farmer/passbook?author_id=${encodeURIComponent(aid)}&user_id=OVERALL&from=${encodeURIComponent(fromDate)}&to=${encodeURIComponent(toDate)}`, { credentials: "include" })
          .then(r => r.json())
          .then(d => {
            if (d.success && Array.isArray(d.overall_members)) {
              _overallReportCache = d.overall_members;
            }
          }).catch(() => {});
      }
    })
    .catch((err) => {
      console.error("Settlement update error:", err);
      if (btn) btn.disabled = false;
      if (bannerBtn) bannerBtn.disabled = false;
      if (typeof showToast === "function") {
        showToast("Error connecting to server to update settlement status.", "danger");
      } else {
        alert("Error connecting to server to update settlement status.");
      }
    });
}"""

js_norm = js.replace('\r\n', '\n')
if target in js_norm:
    js_norm = js_norm.replace(target, replacement, 1)
    with open('frontend/script.js', 'w', encoding='utf-8') as f:
        f.write(js_norm)
    print("SUCCESS: Updated setMemberSettlementStatus in script.js")
else:
    print("ERROR: target not found in script.js")
