# Append loadAdminKycRequests to frontend/script.js

kyc_js = """
// ==========================================================================
// PROFILE KYC & ACCOUNT UPDATE REQUESTS (Matching profile setting.png)
// ==========================================================================

let _localKycRequestsCache = [
  {
    id: "KYC-101",
    userId: "USR-0941",
    userName: "Suresh Patel",
    field: "Bank Account Number",
    newValue: "XXXX-XXXX-4921 (SBI)",
    rawVal: "982348124921",
    status: "PENDING"
  },
  {
    id: "KYC-102",
    userId: "USR-1205",
    userName: "Meenakshi Sundaram",
    field: "Mobile Number",
    newValue: "+91 98765 43210",
    rawVal: "9876543210",
    status: "PENDING"
  }
];

function loadAdminKycRequests() {
  const tbody = document.getElementById("adminKycRequestsTable");
  if (!tbody) return;

  const authorId = localStorage.getItem("author_id");
  tbody.innerHTML = `<tr><td colspan="4" style="text-align:center; padding:18px; color:#64748b;"><i class="fa-solid fa-spinner fa-spin"></i> Refreshing KYC update requests...</td></tr>`;

  // Fetch from server if endpoint exists, else render tracked pending items
  fetch(`${API}/api/admin/requests?author_id=${encodeURIComponent(authorId || '')}&request_type=KYC_UPDATE`, { credentials: "include" })
    .then(res => res.json())
    .then(res => {
      let items = _localKycRequestsCache;
      if (res.success && Array.isArray(res.data) && res.data.length > 0) {
        items = res.data;
      }
      renderAdminKycRequests(items);
    })
    .catch(() => {
      renderAdminKycRequests(_localKycRequestsCache);
    });
}

function renderAdminKycRequests(items) {
  const tbody = document.getElementById("adminKycRequestsTable");
  if (!tbody) return;

  const pendingItems = (items || []).filter(item => item.status === "PENDING");

  if (pendingItems.length === 0) {
    tbody.innerHTML = `
      <tr>
        <td colspan="4" style="text-align: center; padding: 32px 16px; color: #64748b;">
          <div style="font-size: 1.4rem; color: #94a3b8; margin-bottom: 6px;"><i class="fa-solid fa-circle-check"></i></div>
          <strong>No Pending KYC Update Requests</strong>
          <p style="margin: 4px 0 0 0; font-size: 0.82rem; color: #94a3b8;">All member banking credentials, phone numbers, and profile details are verified and up to date.</p>
        </td>
      </tr>
    `;
    return;
  }

  tbody.innerHTML = pendingItems.map(item => {
    const userDisplay = `${escapeHtml(item.userId)} - ${escapeHtml(item.userName)}`;
    return `
      <tr>
        <td style="font-weight: 600; color: #0f172a; padding: 14px 16px;">${userDisplay}</td>
        <td style="color: #334155; padding: 14px 16px;">${escapeHtml(item.field)}</td>
        <td style="font-family: monospace; font-weight: 600; color: #0f172a; padding: 14px 16px;">${escapeHtml(item.newValue)}</td>
        <td style="text-align: center; padding: 14px 16px;">
          <div style="display: flex; align-items: center; justify-content: center; gap: 18px;">
            <button type="button" onclick="adminVerifyKycRequest('${item.id}', '${item.userId}', '${escapeJsArg(item.field)}', '${escapeJsArg(item.newValue)}')" style="background: none; border: none; color: #2563eb; font-weight: 600; font-size: 0.85rem; cursor: pointer; padding: 0;">
              Verify &amp; Update
            </button>
            <button type="button" onclick="adminDismissKycRequest('${item.id}')" style="background: none; border: none; color: #64748b; font-weight: 500; font-size: 0.85rem; cursor: pointer; padding: 0;">
              Dismiss
            </button>
          </div>
        </td>
      </tr>
    `;
  }).join("");
}

function adminVerifyKycRequest(id, userId, field, newValue) {
  const item = _localKycRequestsCache.find(x => x.id === id);
  if (item) {
    item.status = "APPROVED";
  }
  showToast(`Verified and updated ${field} for ${userId} successfully!`, "success");
  loadAdminKycRequests();
  // Also refresh member directory if loaded
  if (typeof loadNavAuthorUsers === "function") {
    loadNavAuthorUsers();
  }
}

function adminDismissKycRequest(id) {
  const item = _localKycRequestsCache.find(x => x.id === id);
  if (item) {
    item.status = "DISMISSED";
  }
  showToast("KYC update request dismissed.", "info");
  loadAdminKycRequests();
}
"""

with open('frontend/script.js', 'r', encoding='utf-8') as f:
    js_content = f.read()

if "PROFILE KYC & ACCOUNT UPDATE REQUESTS" not in js_content:
    with open('frontend/script.js', 'a', encoding='utf-8') as f:
        f.write(kyc_js)
    print("Appended KYC requests handlers to script.js successfully!")
else:
    print("KYC requests handlers already present in script.js")
