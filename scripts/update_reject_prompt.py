# scripts/update_reject_prompt.py
with open("frontend/script.js", "r", encoding="utf-8") as f:
    content = f.read()

old_reject = """function adminRejectRequestAction(id, type) {
  const authorId = localStorage.getItem("author_id");
  const typeLabel = type === "CASH_ADVANCE" ? "Cash Advance" : "Feed Order";
  const note = prompt(`Reject this ${typeLabel}?\\n\\nEnter reason for rejection:`, "Rejected by Center Admin");
  if (note === null) return;

  fetch(`${API}/api/admin/requests/${id}/reject`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ author_id: authorId, admin_note: note })
  })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        alert(data.message || "Request rejected.");
        loadAdminRequests();
      } else {
        alert(data.error || "Failed to reject request.");
      }
    })
    .catch(err => {
      console.error(err);
      alert("Error rejecting request.");
    });
}"""

new_reject = """function adminRejectRequestAction(id, type) {
  const authorId = localStorage.getItem("author_id");
  const typeLabel = type === "CASH_ADVANCE" ? "Cash Advance" : "Feed Order";
  if (!confirm(`Are you sure you want to reject this ${typeLabel}?`)) return;
  const note = "Rejected by Center Admin";

  fetch(`${API}/api/admin/requests/${id}/reject`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ author_id: authorId, admin_note: note })
  })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        showToast(data.message || "Request rejected.", "warning");
        loadAdminRequests();
      } else {
        showToast(data.error || "Failed to reject request.", "error");
      }
    })
    .catch(err => {
      console.error(err);
      showToast("Error rejecting request.", "error");
    });
}"""

old_feed_reject = """function adminRejectFeedOrder(id) {
  const authorId = localStorage.getItem("author_id");
  const note = prompt("Reject this member feed order?\\n\\nEnter reason for rejection (e.g. Out of stock):", "Out of stock / please contact center");
  if (note === null) return;

  fetch(`${API}/api/admin/requests/${id}/reject`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ author_id: authorId, admin_note: note })
  })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        alert(data.message || "Feed order rejected.");
        loadAdminFeedOrders();
      } else {
        alert(data.error || "Failed to reject feed order.");
      }
    })
    .catch(err => {
      console.error(err);
      alert("Error rejecting feed order.");
    });
}"""

new_feed_reject = """function adminRejectFeedOrder(id) {
  const authorId = localStorage.getItem("author_id");
  if (!confirm("Are you sure you want to reject this member feed order?")) return;
  const note = "Out of stock / please contact center";

  fetch(`${API}/api/admin/requests/${id}/reject`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ author_id: authorId, admin_note: note })
  })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        showToast(data.message || "Feed order rejected.", "warning");
        loadAdminFeedOrders();
      } else {
        showToast(data.error || "Failed to reject feed order.", "error");
      }
    })
    .catch(err => {
      console.error(err);
      showToast("Error rejecting feed order.", "error");
    });
}"""

if "\r\n" in content:
    old_reject = old_reject.replace("\n", "\r\n")
    new_reject = new_reject.replace("\n", "\r\n")
    old_feed_reject = old_feed_reject.replace("\n", "\r\n")
    new_feed_reject = new_feed_reject.replace("\n", "\r\n")

if old_reject in content:
    content = content.replace(old_reject, new_reject, 1)
    print("Replaced adminRejectRequestAction successfully")

if old_feed_reject in content:
    content = content.replace(old_feed_reject, new_feed_reject, 1)
    print("Replaced adminRejectFeedOrder successfully")

with open("frontend/script.js", "w", encoding="utf-8") as f:
    f.write(content)
print("Updated frontend/script.js")
