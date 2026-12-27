# scripts/remove_approval_prompt.py
import re

with open("frontend/script.js", "r", encoding="utf-8") as f:
    content = f.read()

# 1. Add showToast helper if not present
if "function showToast(" not in content:
    toast_func = """
function showToast(message, type = "success") {
  let toastContainer = document.getElementById("mhGlobalToastContainer");
  if (!toastContainer) {
    toastContainer = document.createElement("div");
    toastContainer.id = "mhGlobalToastContainer";
    toastContainer.style.cssText = "position: fixed; top: 24px; right: 24px; z-index: 99999; display: flex; flex-direction: column; gap: 10px; pointer-events: none;";
    document.body.appendChild(toastContainer);
  }

  const toast = document.createElement("div");
  const bg = type === "error" ? "#ef4444" : (type === "warning" ? "#f59e0b" : "#10b981");
  const icon = type === "error" ? "fa-circle-xmark" : (type === "warning" ? "fa-triangle-exclamation" : "fa-circle-check");
  toast.style.cssText = `background: ${bg}; color: #ffffff; padding: 12px 20px; border-radius: 8px; font-size: 0.9rem; font-weight: 600; box-shadow: 0 4px 12px rgba(0,0,0,0.15); display: flex; align-items: center; gap: 10px; pointer-events: auto; opacity: 0; transform: translateY(-10px); transition: all 0.25s ease;`;
  toast.innerHTML = `<i class="fa-solid ${icon}"></i> <span>${message}</span>`;
  toastContainer.appendChild(toast);

  requestAnimationFrame(() => {
    toast.style.opacity = "1";
    toast.style.transform = "translateY(0)";
  });

  setTimeout(() => {
    toast.style.opacity = "0";
    toast.style.transform = "translateY(-10px)";
    setTimeout(() => { if (toast.parentNode) toast.remove(); }, 250);
  }, 2500);
}
window.showToast = showToast;
"""
    if "\r\n" in content:
        toast_func = toast_func.replace("\n", "\r\n")
    content = toast_func + "\n" + content
    print("Added showToast helper function to script.js")

# 2. Update adminApproveRequestAction
old_approve = """function adminApproveRequestAction(id, type) {
  const authorId = localStorage.getItem("author_id");
  const typeLabel = type === "CASH_ADVANCE" ? "Cash Advance" : "Feed Order";
  const note = prompt(`Approve this ${typeLabel}?\\n\\nEnter optional note for member:`, "Approved by Collection Center");
  if (note === null) return; // User cancelled prompt

  fetch(`${API}/api/admin/requests/${id}/approve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ author_id: authorId, admin_note: note })
  })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        alert(data.message || "Request approved and ledger record created successfully!");
        loadAdminRequests();
        if (typeof loadFeedTypes === "function") loadFeedTypes();
        // Auto-create ledger debit is handled atomically by backend, now refresh passbook ledger:
        loadAuthorPassbook();
      } else {
        alert(data.error || "Approval failed.");
      }
    })
    .catch(err => {
      console.error(err);
      alert("Error processing approval.");
    });
}"""

new_approve = """function adminApproveRequestAction(id, type) {
  const authorId = localStorage.getItem("author_id");
  const note = type === "CASH_ADVANCE" ? "Approved by Collection Center" : "Approved. Ready for collection.";

  fetch(`${API}/api/admin/requests/${id}/approve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ author_id: authorId, admin_note: note })
  })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        showToast(data.message || "Request approved and ledger record created successfully!", "success");
        loadAdminRequests();
        if (typeof loadFeedTypes === "function") loadFeedTypes();
        // Auto-create ledger debit is handled atomically by backend, now refresh passbook ledger:
        loadAuthorPassbook();
      } else {
        showToast(data.error || "Approval failed.", "error");
      }
    })
    .catch(err => {
      console.error(err);
      showToast("Error processing approval.", "error");
    });
}"""

if "\r\n" in content:
    old_approve = old_approve.replace("\n", "\r\n")
    new_approve = new_approve.replace("\n", "\r\n")

if old_approve in content:
    content = content.replace(old_approve, new_approve, 1)
    print("Replaced adminApproveRequestAction: removed prompt popup!")
else:
    print("Warning: old_approve not found directly, trying regex...")
    pattern = r'function adminApproveRequestAction\(id, type\) \{[\s\S]*?fetch\(`\$\{API\}/api/admin/requests/\$\{id\}/approve`[\s\S]*?\}\)'
    # We can inspect if needed

# 3. Update adminApproveFeedOrder
old_feed_approve = """function adminApproveFeedOrder(id) {
  const authorId = localStorage.getItem("author_id");
  const note = prompt("Approve this member cattle feed order?\\n\\nEnter optional note for member (e.g. Ready for collection):", "Approved. Ready for collection.");
  if (note === null) return;

  fetch(`${API}/api/admin/requests/${id}/approve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ author_id: authorId, admin_note: note })
  })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        alert(data.message || "Feed order approved and deducted from center inventory!");
        loadAdminFeedOrders();
        checkPendingFeedOrdersBadge();
        if (typeof loadFeedTypes === "function") loadFeedTypes();
        if (typeof loadRecentFeed === "function") loadRecentFeed();
      } else {
        alert(data.error || "Approval failed.");
      }
    })
    .catch(err => {
      console.error(err);
      alert("Error approving feed order.");
    });
}"""

new_feed_approve = """function adminApproveFeedOrder(id) {
  const authorId = localStorage.getItem("author_id");
  const note = "Approved. Ready for collection.";

  fetch(`${API}/api/admin/requests/${id}/approve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ author_id: authorId, admin_note: note })
  })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        showToast(data.message || "Feed order approved and deducted from center inventory!", "success");
        loadAdminFeedOrders();
        checkPendingFeedOrdersBadge();
        if (typeof loadFeedTypes === "function") loadFeedTypes();
        if (typeof loadRecentFeed === "function") loadRecentFeed();
      } else {
        showToast(data.error || "Approval failed.", "error");
      }
    })
    .catch(err => {
      console.error(err);
      showToast("Error approving feed order.", "error");
    });
}"""

if "\r\n" in content:
    old_feed_approve = old_feed_approve.replace("\n", "\r\n")
    new_feed_approve = new_feed_approve.replace("\n", "\r\n")

if old_feed_approve in content:
    content = content.replace(old_feed_approve, new_feed_approve, 1)
    print("Replaced adminApproveFeedOrder: removed prompt popup!")

with open("frontend/script.js", "w", encoding="utf-8") as f:
    f.write(content)
print("Updated frontend/script.js successfully.")
