import re

with open('frontend/script.js', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update switchPortalTab
old_switch_portal_pattern = r'function switchPortalTab\(tabName\)\s*\{[\s\S]*?\n\}'

new_switch_portal = """function switchPortalTab(tabName) {
  const tabOverallReport = document.getElementById("portalTabOverallReport");
  const tabSettlement = document.getElementById("portalTabSettlement");
  const tabRequests = document.getElementById("portalTabRequests");
  const tabMemberPassbook = document.getElementById("portalTabMemberPassbook");

  const btnOverallReport = document.getElementById("tabBtnOverallReport");
  const btnSettlement = document.getElementById("tabBtnPaydaySettlement");
  const btnRequests = document.getElementById("tabBtnMemberRequests");
  const btnLedger = document.getElementById("tabBtnPassbookLedger");
  const btnMemberReport = document.getElementById("tabBtnMemberReport");

  // Hide all main portal tabs
  [tabOverallReport, tabSettlement, tabRequests, tabMemberPassbook].forEach(tab => {
    if (tab) {
      tab.style.display = "none";
      tab.classList.add("is-hidden");
    }
  });

  // Remove active styling from all main buttons
  [btnOverallReport, btnSettlement, btnRequests, btnLedger, btnMemberReport].forEach(btn => {
    if (btn) btn.classList.remove("active");
  });

  // Auto-select first member if dropdown is empty or OVERALL when opening member-specific views
  const memberSelect = document.getElementById("authorPassbookSupplierSelect");
  if (memberSelect && (tabName === "ledger" || tabName === "memberReport")) {
    if (!memberSelect.value || memberSelect.value === "OVERALL") {
      for (let i = 0; i < memberSelect.options.length; i++) {
        const val = memberSelect.options[i].value;
        if (val && val !== "OVERALL") {
          memberSelect.selectedIndex = i;
          break;
        }
      }
    }
  }

  if (tabName === "overallReport") {
    if (tabOverallReport) {
      tabOverallReport.style.display = "block";
      tabOverallReport.classList.remove("is-hidden");
    }
    if (btnOverallReport) btnOverallReport.classList.add("active");
    if (typeof loadCenterFinancialOverview === "function") loadCenterFinancialOverview();
    if (typeof loadRecentPayoutActivity === "function") loadRecentPayoutActivity();
    if (typeof loadAuthorOverallReport === "function") loadAuthorOverallReport();
  } else if (tabName === "settlement") {
    if (tabSettlement) {
      tabSettlement.style.display = "block";
      tabSettlement.classList.remove("is-hidden");
    }
    if (btnSettlement) btnSettlement.classList.add("active");
    loadCenterSettlementSummary();
  } else if (tabName === "requests") {
    if (tabRequests) {
      tabRequests.style.display = "block";
      tabRequests.classList.remove("is-hidden");
    }
    if (btnRequests) btnRequests.classList.add("active");
    if (typeof loadAdminRequests === "function") loadAdminRequests();
  } else if (tabName === "memberReport") {
    if (tabMemberPassbook) {
      tabMemberPassbook.style.display = "block";
      tabMemberPassbook.classList.remove("is-hidden");
    }
    if (btnMemberReport) btnMemberReport.classList.add("active");
    switchMemberSubTab("memberReport");
    if (typeof loadAuthorMemberReport === "function") loadAuthorMemberReport();
  } else {
    // Default to Member Passbook & Account (Ledger subtab)
    if (tabMemberPassbook) {
      tabMemberPassbook.style.display = "block";
      tabMemberPassbook.classList.remove("is-hidden");
    }
    if (btnLedger) btnLedger.classList.add("active");
    switchMemberSubTab("ledger");
    if (typeof loadAuthorPassbook === "function") loadAuthorPassbook();
  }
}"""

content, count_switch = re.subn(old_switch_portal_pattern, new_switch_portal, content, count=1)
print(f"Updated switchPortalTab: {count_switch} match")

# 2. Fix tbody in loadAuthorPassbook
old_pb_tbody = 'const tbody = document.getElementById("authorPassbookTableBody");'
new_pb_tbody = 'const tbody = document.getElementById("authorPassbookTableBody") || document.getElementById("authorPbTableBody");'
if old_pb_tbody in content:
    content = content.replace(old_pb_tbody, new_pb_tbody, 1)
    print("Fixed authorPassbookTableBody lookup in loadAuthorPassbook")

# Also thead and tfoot fallback in loadAuthorPassbook
old_thead_lookup = 'const thead = document.getElementById("authorPassbookThead");\n    const tfoot = document.getElementById("authorPassbookTfoot");'
new_thead_lookup = 'const thead = document.getElementById("authorPassbookThead") || (tbody ? tbody.closest("table")?.querySelector("thead") : null);\n    const tfoot = document.getElementById("authorPassbookTfoot") || (tbody ? tbody.closest("table")?.querySelector("tfoot") : null);'
if old_thead_lookup in content:
    content = content.replace(old_thead_lookup, new_thead_lookup, 1)
    print("Fixed authorPassbookThead/Tfoot lookup in loadAuthorPassbook (branch 1)")

old_thead_lookup2 = 'const thead = document.getElementById("authorPassbookThead");\n      const tfoot = document.getElementById("authorPassbookTfoot");'
new_thead_lookup2 = 'const thead = document.getElementById("authorPassbookThead") || (tbody ? tbody.closest("table")?.querySelector("thead") : null);\n      const tfoot = document.getElementById("authorPassbookTfoot") || (tbody ? tbody.closest("table")?.querySelector("tfoot") : null);'
if old_thead_lookup2 in content:
    content = content.replace(old_thead_lookup2, new_thead_lookup2, 1)
    print("Fixed authorPassbookThead/Tfoot lookup in loadAuthorPassbook (branch 2)")

# 3. Fix loadAuthorMemberReport
old_mrep_tbody = 'const tbody = document.getElementById("memberReportTableBody");'
new_mrep_tbody = 'const tbody = document.getElementById("memberReportTableBody") || document.getElementById("authorMemberReportTable");'
if old_mrep_tbody in content:
    content = content.replace(old_mrep_tbody, new_mrep_tbody, 1)
    print("Fixed memberReportTableBody lookup in loadAuthorMemberReport")

# 4. Implement loadCenterSettlementSummary if not present
settlement_fn = """
function loadCenterSettlementSummary() {
  const tbody = document.getElementById("settlementTbody");
  if (!tbody) return;

  const aid = localStorage.getItem("author_id");
  if (!aid) {
    tbody.innerHTML = '<tr><td colspan="8" style="text-align:center; padding:24px; color:#94a3b8;">Admin session required to calculate settlements.</td></tr>';
    return;
  }

  tbody.innerHTML = '<tr><td colspan="8" style="text-align:center; padding:24px; color:#64748b;"><i class="fa-solid fa-spinner fa-spin"></i> Calculating center settlement & payout summaries...</td></tr>';

  const range = (typeof getAuthorPassbookDateRange === "function") ? getAuthorPassbookDateRange() : { from: "", to: "" };
  const fromDate = range.from || "";
  const toDate = range.to || "";

  fetch(`${API}/api/farmer/passbook?author_id=${encodeURIComponent(aid)}&user_id=OVERALL&from=${encodeURIComponent(fromDate)}&to=${encodeURIComponent(toDate)}`, { credentials: "include" })
    .then(r => r.json())
    .then(data => {
      if (!data.success) {
        tbody.innerHTML = `<tr><td colspan="8" style="text-align:center; padding:24px; color:#ef4444;">${escapeHtml(data.error || "Failed to load settlement summary")}</td></tr>`;
        return;
      }

      const members = data.overall_members || [];
      if (members.length === 0) {
        tbody.innerHTML = '<tr><td colspan="8" style="text-align:center; padding:24px; color:#64748b;">No member settlement records found for this period.</td></tr>';
        return;
      }

      tbody.innerHTML = members.map((m, idx) => {
        const rowBg = idx % 2 === 0 ? "background:#ffffff;" : "background:#f8fafc;";
        const milkAmt = Number(m.total_milk_amount !== undefined ? m.total_milk_amount : m.total_amount || 0);
        const feedAmt = Number(m.feed_deduction || 0);
        const advAmt = Number(m.advances_amount !== undefined ? m.advances_amount : m.advances_and_payouts || 0);
        const netAmt = Number(m.net_amount !== undefined ? m.net_amount : (milkAmt - feedAmt - advAmt));
        const isSettled = Boolean(m.is_settled || m.payment_status === "SETTLED");
        const statusClass = isSettled ? "status-settled" : "status-pending";
        const statusLabel = isSettled ? "Settled" : "Pending";
        const netColor = netAmt >= 0 ? "#15803d" : "#dc2626";

        return `
          <tr style="${rowBg} border-bottom:1px solid #f1f5f9;">
            <td style="font-weight:700; padding:12px 14px;"><span class="badge" style="background:#e0f2fe; color:#0369a1; padding:3px 8px; border-radius:4px;">#${escapeHtml(m.id || m.user_id)}</span></td>
            <td style="font-weight:600; color:#0f172a; padding:12px 14px;">${escapeHtml(m.name || m.user_name)}</td>
            <td style="text-align:right; font-weight:600; color:#15803d; padding:12px 14px;">₹${milkAmt.toFixed(2)}</td>
            <td style="text-align:right; font-weight:600; color:#b91c1c; padding:12px 14px;">₹${feedAmt.toFixed(2)}</td>
            <td style="text-align:right; font-weight:600; color:#d97706; padding:12px 14px;">₹${advAmt.toFixed(2)}</td>
            <td style="text-align:right; font-weight:700; color:${netColor}; padding:12px 14px;">₹${netAmt.toFixed(2)}</td>
            <td style="text-align:center; padding:12px 14px;">
              <span class="badge-status-pill ${statusClass}" style="display:inline-block; padding:4px 10px; border-radius:12px; font-size:0.75rem; font-weight:700; background:${isSettled ? '#ecfdf5' : '#fef3c7'}; color:${isSettled ? '#059669' : '#b45309'}; border:1px solid ${isSettled ? '#a7f3d0' : '#fde68a'};">
                ${statusLabel}
              </span>
            </td>
            <td style="text-align:center; padding:12px 14px;">
              <button type="button" class="btn-outline-subnav" style="padding:4px 12px; font-size:0.8rem;" onclick="viewMemberInPassbook('${m.user_id}'); switchPortalTab('ledger');">
                <i class="fa-solid fa-eye"></i> View Ledger
              </button>
            </td>
          </tr>
        `;
      }).join("");
    })
    .catch(err => {
      console.error("Error loading settlement summary:", err);
      tbody.innerHTML = '<tr><td colspan="8" style="text-align:center; padding:24px; color:#ef4444;">Error calculating settlements.</td></tr>';
    });
}
"""

if "function loadCenterSettlementSummary" not in content:
    content += "\n" + settlement_fn
    print("Added loadCenterSettlementSummary function to script.js")

with open('frontend/script.js', 'w', encoding='utf-8') as f:
    f.write(content)

print("Saved script.js successfully!")
