import re

path = 'frontend/script.js'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update getAuthorPassbookDateRange to check payoutOverviewFromDate and payoutOverviewToDate first
old_range_func = '''function getAuthorPassbookDateRange() {
  const fromEl = document.getElementById("authorPassbookFromDate");
  const toEl = document.getElementById("authorPassbookToDate");
  if (fromEl && toEl && fromEl.value && toEl.value) {
    return { from: fromEl.value, to: toEl.value };
  }'''

new_range_func = '''function getAuthorPassbookDateRange() {
  const ovFrom = document.getElementById("payoutOverviewFromDate");
  const ovTo = document.getElementById("payoutOverviewToDate");
  if (ovFrom && ovTo && ovFrom.value && ovTo.value) {
    return { from: ovFrom.value, to: ovTo.value };
  }
  const fromEl = document.getElementById("authorPassbookFromDate");
  const toEl = document.getElementById("authorPassbookToDate");
  if (fromEl && toEl && fromEl.value && toEl.value) {
    return { from: fromEl.value, to: toEl.value };
  }'''

if old_range_func in content:
    content = content.replace(old_range_func, new_range_func, 1)
    print("SUCCESS: Replaced getAuthorPassbookDateRange")
else:
    print("WARNING: Could not find old_range_func")

# 2. Replace the old passbook/payout block from line 6284 to line 7700
start_marker = '// ==========================================\n// AUTHOR: MEMBER ACCOUNT & PAYOUT PORTAL\n// =========================================='
end_marker = 'function downloadAuthorPassbookPDF(overrideUserId) {'

idx_start = content.find(start_marker)
idx_end = content.find(end_marker)

if idx_start == -1 or idx_end == -1:
    print(f"Error: Could not locate markers. idx_start={idx_start}, idx_end={idx_end}")
    exit(1)

new_payout_code = '''// ==========================================
// AUTHOR: MEMBER ACCOUNT & PAYOUT PORTAL (COMBINED SCREEN)
// ==========================================

let _overallReportCache = [];
let _currentMemberSettled = false;
let _cachedMembersMap = {};
let _allAuthorMembersList = [];
let _authorCurrentAdvMaxEligible = 0;
window._drawerActiveUserId = null;

// Top sub-navigation tab switcher (smoothly navigates on combined screen)
function switchPortalTab(tabName) {
  const btnOverall = document.getElementById("tabBtnOverallReport");
  const btnLedger = document.getElementById("tabBtnPassbookLedger");
  const btnSettlement = document.getElementById("tabBtnPaydaySettlement");

  [btnOverall, btnLedger, btnSettlement].forEach(b => {
    if (b) b.classList.remove("active");
  });

  if (tabName === "ledger") {
    if (btnLedger) btnLedger.classList.add("active");
    const memPanel = document.getElementById("memberActiveFinancialPanel");
    const memSelect = document.getElementById("authorPassbookSupplierSelect");
    if (memSelect && (!memSelect.value || memSelect.value === "OVERALL")) {
      // Pick the first available individual member
      for (let i = 0; i < memSelect.options.length; i++) {
        const val = memSelect.options[i].value;
        if (val && val !== "OVERALL") {
          memSelect.selectedIndex = i;
          onPassbookMemberChange();
          break;
        }
      }
    }
    if (memPanel) {
      memPanel.style.display = "block";
      memPanel.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  } else if (tabName === "settlement") {
    if (btnSettlement) btnSettlement.classList.add("active");
    const breakdown = document.querySelector(".bank-breakdown-card");
    if (breakdown) {
      breakdown.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  } else {
    // Default to overall directory & report
    if (btnOverall) btnOverall.classList.add("active");
    const reportSec = document.getElementById("centerOverallReportSection");
    if (reportSec) {
      reportSec.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }
}

// -----------------------------------------------------------------------------
// INITIALIZATION: Load Members, Set Defaults, and Refresh Combined View
// -----------------------------------------------------------------------------
function initAuthorPassbook() {
  const aid = localStorage.getItem("author_id");
  if (!aid) return;

  // Set default date range to 1st of current month through today
  const now = new Date();
  const yyyy = now.getFullYear();
  const mm = String(now.getMonth() + 1).padStart(2, "0");
  const dd = String(now.getDate()).padStart(2, "0");
  const defaultFrom = `${yyyy}-${mm}-01`;
  const defaultTo = `${yyyy}-${mm}-${dd}`;

  const ovFrom = document.getElementById("payoutOverviewFromDate");
  const ovTo = document.getElementById("payoutOverviewToDate");
  if (ovFrom && !ovFrom.value) ovFrom.value = defaultFrom;
  if (ovTo && !ovTo.value) ovTo.value = defaultTo;

  // Set inline & drawer disbursement date default to today
  const inlineDate = document.getElementById("inlinePayDate");
  if (inlineDate && !inlineDate.value) inlineDate.value = defaultTo;
  const drawerDate = document.getElementById("drawerPayDate");
  if (drawerDate && !drawerDate.value) drawerDate.value = defaultTo;

  // Populate supplier members dropdown dynamically from backend
  const select = document.getElementById("authorPassbookSupplierSelect");
  const advSelect = document.getElementById("authorAdvMemberSelect");

  fetch(`${API}/get_users/${aid}`, { credentials: "include" })
    .then(res => res.json())
    .then(data => {
      const users = (data.success && Array.isArray(data.data)) ? data.data : (Array.isArray(data) ? data : []);
      _allAuthorMembersList = users;
      _cachedMembersMap = {};
      users.forEach(u => {
        _cachedMembersMap[String(u.user_id)] = u;
      });

      if (select) {
        let opts = '<option value="OVERALL">-- All Centre Members (Center Overview) --</option>';
        users.forEach(u => {
          opts += `<option value="${safeText(u.user_id)}">${safeText(u.user_id)} - ${safeText(u.user_name)} (${safeText(u.phone || 'No Phone')})</option>`;
        });
        select.innerHTML = opts;
      }

      if (advSelect) {
        let advOpts = '<option value="">-- Choose Member --</option>';
        users.forEach(u => {
          advOpts += `<option value="${safeText(u.user_id)}">${safeText(u.user_id)} - ${safeText(u.user_name)} (${safeText(u.phone || 'No Phone')})</option>`;
        });
        advSelect.innerHTML = advOpts;
      }

      // Load Center Overall Report initially
      loadAuthorOverallReport();

      // If an individual member was already chosen, load their ledger
      if (select && select.value && select.value !== "OVERALL") {
        onPassbookMemberChange();
      }
    })
    .catch(err => {
      console.error("Error loading suppliers for passbook:", err);
      loadAuthorOverallReport();
    });
}

function refreshCombinedPayoutView() {
  const select = document.getElementById("authorPassbookSupplierSelect");
  const userId = select ? select.value.trim() : "";
  loadAuthorOverallReport();
  if (userId && userId !== "OVERALL") {
    onPassbookMemberChange();
  }
}

function onDateRangeChange() {
  refreshCombinedPayoutView();
}

// -----------------------------------------------------------------------------
// INDIVIDUAL MEMBER PASSBOOK, FINANCIAL SNAPSHOT & PAYMENT PANEL
// -----------------------------------------------------------------------------
function onPassbookMemberChange() {
  const aid = localStorage.getItem("author_id");
  const select = document.getElementById("authorPassbookSupplierSelect");
  const userId = select ? select.value.trim() : "";
  const memPanel = document.getElementById("memberActiveFinancialPanel");
  const avatarEl = document.getElementById("authorMemberAvatar");
  const subDetailsEl = document.getElementById("authorMemberSubDetails");
  const badgeEl = document.getElementById("payoutSettlementBadge");
  const ledgerTbody = document.getElementById("memberDaywiseLedgerTbody");
  const ledgerTfoot = document.getElementById("memberDaywiseLedgerTfoot");

  if (!aid) return;

  if (!userId || userId === "OVERALL") {
    if (memPanel) memPanel.style.display = "none";
    if (avatarEl) avatarEl.innerText = "ALL";
    if (subDetailsEl) subDetailsEl.innerText = "Center-wide overview selected. Viewing consolidated metrics and all members directory.";
    if (badgeEl) {
      badgeEl.innerText = "Center Overview";
      badgeEl.className = "badge-status-pill";
      badgeEl.style.background = "#eff6ff";
      badgeEl.style.color = "#1d4ed8";
    }
    return;
  }

  // Individual member chosen
  if (memPanel) memPanel.style.display = "block";

  const member = _cachedMembersMap[userId] || {};
  const mName = member.user_name || "Member #" + userId;
  if (avatarEl) avatarEl.innerText = mName.trim().charAt(0).toUpperCase();

  const phoneStr = member.phone || "No phone";
  const bankStr = member.bank_name || "Bank Not Linked";
  const accLast4 = member.bank_account_no && member.bank_account_no.length >= 4 ? member.bank_account_no.slice(-4) : (member.bank_account_no || "----");
  if (subDetailsEl) subDetailsEl.innerText = `${phoneStr} • ${bankStr} (••••${accLast4}) • Route: ${member.route || 'Route 01'}`;

  // Date range
  const range = getAuthorPassbookDateRange();
  const fromDate = range.from;
  const toDate = range.to;
  const ledgerPeriodLabel = document.getElementById("ledgerPeriodLabel");
  if (ledgerPeriodLabel) ledgerPeriodLabel.innerText = `${fromDate} to ${toDate}`;

  // Display loading indicator on cards and ledger
  const setSpinner = id => {
    const el = document.getElementById(id);
    if (el) el.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i>';
  };
  setSpinner("memKpiLitres");
  setSpinner("memKpiMilkVal");
  setSpinner("memKpiFeedVal");
  setSpinner("memKpiAdvVal");
  setSpinner("memKpiNetVal");

  if (ledgerTbody) {
    ledgerTbody.innerHTML = '<tr><td colspan="7" style="text-align:center; padding:28px; color:#64748b;"><i class="fa-solid fa-spinner fa-spin"></i> Loading member ledger...</td></tr>';
  }

  fetch(`${API}/api/farmer/passbook?author_id=${encodeURIComponent(aid)}&user_id=${encodeURIComponent(userId)}&from=${encodeURIComponent(fromDate)}&to=${encodeURIComponent(toDate)}`, { credentials: "include" })
    .then(r => r.json())
    .then(data => {
      if (!data.success) {
        if (ledgerTbody) ledgerTbody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding:24px; color:#ef4444;">${safeText(data.error || "Failed to load member passbook.")}</td></tr>`;
        return;
      }

      const totalLitres = Number(data.total_litres || 0);
      const milkAmt = Number(data.milk_total || 0);
      const feedAmt = Number(data.feed_total || 0);
      const advAmt = Number(data.advance_total || 0);
      const netAmt = Number(data.closing_balance || 0);

      // 1. Update Chosen Member 5 KPI Cards
      const elLitres = document.getElementById("memKpiLitres");
      const elLitresSub = document.getElementById("memKpiLitresSub");
      const elMilk = document.getElementById("memKpiMilkVal");
      const elFeed = document.getElementById("memKpiFeedVal");
      const elAdv = document.getElementById("memKpiAdvVal");
      const elNet = document.getElementById("memKpiNetVal");
      const elNetSub = document.getElementById("memKpiNetSub");
      const elNetCard = document.getElementById("memKpiNetCard");

      const milkDeliveries = (data.rows || []).filter(r => r.type === "MILK").length;

      if (elLitres) elLitres.innerText = `${totalLitres.toFixed(2)} L`;
      if (elLitresSub) elLitresSub.innerText = `${milkDeliveries} deliveries in period`;
      if (elMilk) elMilk.innerText = `₹${milkAmt.toLocaleString('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2})}`;
      if (elFeed) elFeed.innerText = `₹${feedAmt.toLocaleString('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2})}`;
      if (elAdv) elAdv.innerText = `₹${advAmt.toLocaleString('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2})}`;

      if (elNet) {
        if (netAmt < 0) {
          elNet.innerText = `-₹${Math.abs(netAmt).toLocaleString('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2})}`;
          elNet.style.color = "#dc2626";
        } else {
          elNet.innerText = `₹${netAmt.toLocaleString('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2})}`;
          elNet.style.color = "#15803d";
        }
      }

      if (elNetSub) {
        elNetSub.innerText = netAmt < 0 ? "Deficit balance carried forward" : "Closing net dues to member";
      }

      if (elNetCard) {
        if (netAmt < 0) {
          elNetCard.className = "member-kpi-card kpi-net net-alert";
        } else {
          elNetCard.className = "member-kpi-card kpi-net net-positive";
        }
      }

      // 2. Negative Net Payable Handling (Recovery Pending Banner & Lock)
      const alertBanner = document.getElementById("memRecoveryPendingAlert");
      const alertAmount = document.getElementById("recoveryPendingAmount");
      const payAmtInput = document.getElementById("inlinePayAmount");
      const btnSave = document.getElementById("btnSavePaymentInline");

      if (netAmt < 0) {
        if (alertBanner) alertBanner.style.display = "flex";
        if (alertAmount) alertAmount.innerText = `₹${Math.abs(netAmt).toLocaleString('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2})}`;
        if (payAmtInput) payAmtInput.value = "0.00";
        if (btnSave) {
          btnSave.disabled = true;
          btnSave.style.opacity = "0.6";
          btnSave.style.cursor = "not-allowed";
          btnSave.title = "Payment disbursement disabled: member has pending recovery";
        }
      } else {
        if (alertBanner) alertBanner.style.display = "none";
        if (payAmtInput) payAmtInput.value = netAmt.toFixed(2);
        if (btnSave) {
          btnSave.disabled = false;
          btnSave.style.opacity = "1";
          btnSave.style.cursor = "pointer";
          btnSave.title = "Save member payout disbursement";
        }
      }

      // 3. Auto-fill Payment Panel with member details & defaults
      const bankDetails = data.bank_details || {};
      const regBank = bankDetails.bank_name || member.bank_name || "";
      const regAcc = bankDetails.account_no && bankDetails.account_no !== "Not Provided" ? bankDetails.account_no : (member.bank_account_no || "");
      const regIfsc = bankDetails.ifsc && bankDetails.ifsc !== "Not Provided" ? bankDetails.ifsc : (member.ifsc_code || "");

      populateBankDropdown("inlinePayBank", regBank);

      const accInput = document.getElementById("inlinePayAccountNo");
      const ifscInput = document.getElementById("inlinePayIfsc");
      if (accInput) accInput.value = regAcc;
      if (ifscInput) ifscInput.value = regIfsc;

      const dateInput = document.getElementById("inlinePayDate");
      if (dateInput && !dateInput.value) {
        dateInput.value = new Date().toISOString().split("T")[0];
      }

      const refInput = document.getElementById("inlinePayReference");
      if (refInput) {
        const todayStr = new Date().toISOString().split("T")[0].replace(/-/g, "");
        refInput.value = `PAY-${todayStr}-${userId}`;
      }

      // Paid / Not Paid Toggle State
      const isSettled = Boolean(data.is_settled || data.payment_status === "SETTLED");
      const statusToggle = document.getElementById("inlinePayStatusToggle");
      const statusLabel = document.getElementById("inlinePayStatusLabel");

      if (statusToggle) statusToggle.checked = isSettled;
      if (statusLabel) {
        statusLabel.innerText = isSettled ? "Paid" : "Not Paid";
        statusLabel.className = isSettled ? "payout-toggle-label status-paid" : "payout-toggle-label status-unpaid";
      }

      if (badgeEl) {
        if (isSettled) {
          badgeEl.innerText = "Settled";
          badgeEl.className = "badge-status-pill settled";
        } else {
          badgeEl.innerText = "Pending Settlement";
          badgeEl.className = "badge-status-pill pending";
        }
      }

      // 4. Render Day-Wise Ledger Table
      renderDaywiseLedgerTable(data, fromDate, toDate);
    })
    .catch(err => {
      console.error("Error loading member passbook:", err);
      if (ledgerTbody) {
        ledgerTbody.innerHTML = '<tr><td colspan="7" style="text-align:center; padding:24px; color:#ef4444;">Network error while fetching member transactions.</td></tr>';
      }
    });
}

function populateBankDropdown(selectId, defaultBank) {
  const sel = document.getElementById(selectId);
  if (!sel) return;

  const banks = [
    { value: "CASH", label: "Direct Cash (Centre Counter)" },
    { value: "State Bank of India", label: "State Bank of India" },
    { value: "HDFC Bank", label: "HDFC Bank" },
    { value: "ICICI Bank", label: "ICICI Bank" },
    { value: "Axis Bank", label: "Axis Bank" },
    { value: "Bank of Baroda", label: "Bank of Baroda" },
    { value: "Kotak Mahindra Bank", label: "Kotak Mahindra Bank" },
    { value: "Punjab National Bank", label: "Punjab National Bank" },
    { value: "Canara Bank", label: "Canara Bank" },
    { value: "Indian Bank", label: "Indian Bank" },
    { value: "Indian Overseas Bank", label: "Indian Overseas Bank" },
    { value: "Union Bank of India", label: "Union Bank of India" },
    { value: "Tamilnad Mercantile Bank", label: "Tamilnad Mercantile Bank" }
  ];

  let matched = false;
  let html = "";
  banks.forEach(b => {
    const isSelected = defaultBank && b.value.toLowerCase() === defaultBank.toLowerCase();
    if (isSelected) matched = true;
    html += `<option value="${b.value}" ${isSelected ? "selected" : ""}>${b.label}</option>`;
  });

  if (defaultBank && !matched && defaultBank.toUpperCase() !== "NOT LINKED" && defaultBank !== "-") {
    html = `<option value="${safeText(defaultBank)}" selected>${safeText(defaultBank)}</option>` + html;
  }

  sel.innerHTML = html;
}

function onPaymentBankChange(prefix) {
  const bankSel = document.getElementById(`${prefix}PayBank`);
  const accInput = document.getElementById(`${prefix}PayAccountNo`);
  const ifscInput = document.getElementById(`${prefix}PayIfsc`);
  if (!bankSel) return;

  if (bankSel.value === "CASH") {
    if (accInput) {
      accInput.value = "COUNTER-CASH";
      accInput.disabled = true;
    }
    if (ifscInput) {
      ifscInput.value = "CASH";
      ifscInput.disabled = true;
    }
  } else {
    if (accInput) {
      accInput.disabled = false;
      if (accInput.value === "COUNTER-CASH") accInput.value = "";
    }
    if (ifscInput) {
      ifscInput.disabled = false;
      if (ifscInput.value === "CASH") ifscInput.value = "";
    }
  }
}

function onPaymentStatusToggleChange(prefix) {
  const toggle = document.getElementById(`${prefix}PayStatusToggle`);
  const label = document.getElementById(`${prefix}PayStatusLabel`);
  if (!toggle || !label) return;

  if (toggle.checked) {
    label.innerText = "Paid";
    label.className = "payout-toggle-label status-paid";
  } else {
    label.innerText = "Not Paid";
    label.className = "payout-toggle-label status-unpaid";
  }
}

function renderDaywiseLedgerTable(data, fromDate, toDate) {
  const tbody = document.getElementById("memberDaywiseLedgerTbody");
  const tfoot = document.getElementById("memberDaywiseLedgerTfoot");
  if (!tbody) return;

  const rows = data.rows || [];
  if (rows.length === 0) {
    tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding:28px; color:#94a3b8;">No transactions found for this period (${fromDate} to ${toDate}).</td></tr>`;
    if (tfoot) tfoot.innerHTML = "";
    return;
  }

  let html = "";
  let totalCredits = 0;
  let totalDebits = 0;

  rows.forEach((r, idx) => {
    const isCredit = Number(r.credit) > 0;
    const isDebit = Number(r.debit) > 0;
    totalCredits += Number(r.credit || 0);
    totalDebits += Number(r.debit || 0);

    const typeStr = (r.type || "").toUpperCase();
    let typeBadge = "";
    if (typeStr === "OPENING") {
      typeBadge = `<span class="badge" style="background:#e2e8f0; color:#334155; font-size:0.75rem;"><i class="fa-solid fa-flag"></i> Opening</span>`;
    } else if (typeStr === "MILK") {
      typeBadge = `<span class="badge" style="background:#dcfce7; color:#15803d; font-size:0.75rem;"><i class="fa-solid fa-droplet"></i> Milk</span>`;
    } else if (typeStr === "FEED") {
      typeBadge = `<span class="badge" style="background:#fee2e2; color:#b91c1c; font-size:0.75rem;"><i class="fa-solid fa-wheat-awn"></i> Feed</span>`;
    } else if (typeStr === "ADVANCE") {
      typeBadge = `<span class="badge" style="background:#fef3c7; color:#b45309; font-size:0.75rem;"><i class="fa-solid fa-coins"></i> Advance</span>`;
    } else if (typeStr === "PAYOUT") {
      typeBadge = `<span class="badge" style="background:#e0f2fe; color:#0369a1; font-size:0.75rem;"><i class="fa-solid fa-check"></i> Payout</span>`;
    } else {
      typeBadge = `<span class="badge" style="background:#f1f5f9; color:#475569; font-size:0.75rem;">${safeText(typeStr)}</span>`;
    }

    const creditStr = isCredit ? `<span style="color:#15803d; font-weight:700;">+₹${Number(r.credit).toFixed(2)}</span>` : `<span style="color:#cbd5e1;">—</span>`;
    const debitStr = isDebit ? `<span style="color:#b91c1c; font-weight:700;">-₹${Number(r.debit).toFixed(2)}</span>` : `<span style="color:#cbd5e1;">—</span>`;

    const bal = Number(r.balance || 0);
    const balColor = bal >= 0 ? "#1e293b" : "#dc2626";
    const balPrefix = bal < 0 ? "-₹" : "₹";
    const balStr = `${balPrefix}${Math.abs(bal).toLocaleString('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2})}`;

    let statusCell = safeText(r.payment_utr || r.payment_status || "—");
    if (statusCell === "Paid") {
      statusCell = `<span class="badge-status-pill settled" style="font-size:0.7rem; padding:2px 8px;">Paid</span>`;
    } else if (statusCell === "Pending") {
      statusCell = `<span class="badge-status-pill pending" style="font-size:0.7rem; padding:2px 8px;">Pending</span>`;
    }

    html += `
      <tr style="border-bottom: 1px solid #f1f5f9;">
        <td style="white-space:nowrap; font-weight:600; color:#475569;">${safeText(r.date)}</td>
        <td style="font-weight:600; color:#0f172a;">${safeText(r.description)}</td>
        <td>${typeBadge}</td>
        <td style="text-align:right;">${creditStr}</td>
        <td style="text-align:right;">${debitStr}</td>
        <td style="text-align:right; font-weight:800; color:${balColor};">${balStr}</td>
        <td style="text-align:center; font-size:0.8rem; color:#64748b;">${statusCell}</td>
      </tr>
    `;
  });

  tbody.innerHTML = html;

  if (tfoot) {
    const finalBal = Number(data.closing_balance || 0);
    const finalColor = finalBal >= 0 ? "#15803d" : "#dc2626";
    const finalPrefix = finalBal < 0 ? "-₹" : "₹";
    tfoot.innerHTML = `
      <tr style="background:#f8fafc; font-weight:800; border-top:2px solid #cbd5e1;">
        <td colspan="3" style="padding:12px 14px;">Closing Period Net Position</td>
        <td style="padding:12px 14px; text-align:right; color:#15803d; font-weight:800;">+₹${totalCredits.toFixed(2)}</td>
        <td style="padding:12px 14px; text-align:right; color:#b91c1c; font-weight:800;">-₹${totalDebits.toFixed(2)}</td>
        <td style="padding:12px 14px; text-align:right; color:${finalColor}; font-weight:800; font-size:1.05rem;">
          ${finalPrefix}${Math.abs(finalBal).toLocaleString('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2})}
        </td>
        <td style="text-align:center; color:#64748b;">${finalBal < 0 ? 'Recovery Pending' : 'Payable'}</td>
      </tr>
    `;
  }
}

// -----------------------------------------------------------------------------
// SAVE PAYMENT CONTROLLER (Inline Panel and Side Drawer)
// -----------------------------------------------------------------------------
function saveMemberPayment(prefix) {
  const aid = localStorage.getItem("author_id");
  if (!aid) {
    alert("Author session required.");
    return;
  }

  let userId = "";
  if (prefix === "drawer") {
    userId = window._drawerActiveUserId;
  } else {
    const sel = document.getElementById("authorPassbookSupplierSelect");
    userId = sel ? sel.value.trim() : "";
  }

  if (!userId || userId === "OVERALL") {
    alert("Please select a specific member to record payment.");
    return;
  }

  const amtInput = document.getElementById(`${prefix}PayAmount`);
  const bankSel = document.getElementById(`${prefix}PayBank`);
  const accInput = document.getElementById(`${prefix}PayAccountNo`);
  const ifscInput = document.getElementById(`${prefix}PayIfsc`);
  const dateInput = document.getElementById(`${prefix}PayDate`);
  const refInput = document.getElementById(`${prefix}PayReference`);
  const toggle = document.getElementById(`${prefix}PayStatusToggle`);
  const saveBtn = document.getElementById(prefix === "drawer" ? "btnSavePaymentDrawer" : "btnSavePaymentInline");

  const amount = amtInput ? parseFloat(amtInput.value || 0) : 0;
  const bank = bankSel ? bankSel.value : "CASH";
  const accNo = accInput ? accInput.value.trim() : "";
  const ifsc = ifscInput ? ifscInput.value.trim() : "";
  const payDate = dateInput && dateInput.value ? dateInput.value : new Date().toISOString().split("T")[0];
  const refNo = refInput ? refInput.value.trim() : "";
  const isPaid = toggle ? toggle.checked : true;

  const range = getAuthorPassbookDateRange();

  // If member has negative balance, block payment
  const recoveryAlert = document.getElementById(`${prefix === "drawer" ? "drawer" : "mem"}RecoveryPendingAlert`);
  if (recoveryAlert && recoveryAlert.style.display !== "none") {
    alert("Payout disbursement is locked because this member has a recovery balance pending.");
    return;
  }

  if (isPaid && (!amount || amount <= 0)) {
    alert("Please enter a valid payout amount greater than ₹0.");
    if (amtInput) amtInput.focus();
    return;
  }

  const originalBtnHtml = saveBtn ? saveBtn.innerHTML : "";
  if (saveBtn) {
    saveBtn.disabled = true;
    saveBtn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Saving...`;
  }

  const savePromise = isPaid
    ? fetch(`${API}/api/admin/record_payout`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          author_id: aid,
          user_id: userId,
          amount: amount,
          date: payDate,
          payment_mode: bank === "CASH" ? "CASH" : "BANK_TRANSFER",
          reference_no: refNo,
          bank_name: bank,
          account_no: accNo,
          ifsc_code: ifsc,
          notes: `Payout settlement via ${bank}`
        })
      })
      .then(r => r.json())
      .then(payoutRes => {
        if (!payoutRes.success) throw new Error(payoutRes.error || "Failed to record payout transaction.");
        return fetch(`${API}/api/admin/set_payout_settlement_status`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          credentials: "include",
          body: JSON.stringify({
            author_id: aid,
            user_id: userId,
            from_date: range.from,
            to_date: range.to,
            is_settled: true
          })
        }).then(r => r.json());
      })
    : fetch(`${API}/api/admin/set_payout_settlement_status`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          author_id: aid,
          user_id: userId,
          from_date: range.from,
          to_date: range.to,
          is_settled: false
        })
      }).then(r => r.json());

  savePromise
    .then(res => {
      if (res && res.success) {
        if (typeof showToast === "function") {
          showToast(`Payment status updated successfully for Member #${userId}!`, "success");
        } else {
          alert(`Payment status updated successfully for Member #${userId}!`);
        }

        if (prefix === "drawer") {
          closePaymentDrawer();
        }

        // Refresh top member view if this member is selected
        const currentSel = document.getElementById("authorPassbookSupplierSelect");
        if (currentSel && currentSel.value === userId) {
          onPassbookMemberChange();
        }

        // Refresh center report (updates Settled count card, table, and bank breakdown)
        loadAuthorOverallReport();
      } else {
        alert((res && res.error) || "Failed to save payment status.");
      }
    })
    .catch(err => {
      console.error("Error saving payment:", err);
      alert(err.message || "Network error while saving payment.");
    })
    .finally(() => {
      if (saveBtn) {
        saveBtn.disabled = false;
        saveBtn.innerHTML = originalBtnHtml;
      }
    });
}

// -----------------------------------------------------------------------------
// OVERALL CENTRE REPORT & DIRECTORY CONTROLLER
// -----------------------------------------------------------------------------
function loadAuthorOverallReport() {
  const aid = localStorage.getItem("author_id");
  const tbody = document.getElementById("ovReportTableBody");
  const tfoot = document.getElementById("ovReportTfoot");
  if (!aid) return;

  const range = getAuthorPassbookDateRange();
  const fromDate = range.from;
  const toDate = range.to;

  if (tbody) {
    tbody.innerHTML = '<tr><td colspan="10" style="text-align:center; padding:32px; color:#64748b;"><i class="fa-solid fa-spinner fa-spin"></i> Loading center overall report...</td></tr>';
  }

  fetch(`${API}/api/farmer/passbook?author_id=${encodeURIComponent(aid)}&user_id=OVERALL&from=${encodeURIComponent(fromDate)}&to=${encodeURIComponent(toDate)}`, { credentials: "include" })
    .then(r => r.json())
    .then(data => {
      if (!data.success || !Array.isArray(data.overall_members)) {
        if (tbody) tbody.innerHTML = `<tr><td colspan="10" style="text-align:center; padding:24px; color:#ef4444;">${safeText(data.error || "Failed to load center report.")}</td></tr>`;
        if (tfoot) tfoot.innerHTML = "";
        return;
      }

      _overallReportCache = data.overall_members;

      const totalMembers = _overallReportCache.length;
      const totalMilk = Number(data.milk_total || 0);
      const totalLitres = Number(data.total_litres || 0);
      const totalFeed = Number(data.feed_total || 0);
      const totalAdv = Number(data.advance_total || 0);
      const netCenter = Number(data.closing_balance || 0);

      let settledCount = 0;
      let pendingCount = 0;

      // Bank-Wise Breakdown Aggregator
      const bankBreakdown = {};

      _overallReportCache.forEach(m => {
        const isSettled = Boolean(m.is_settled || m.payment_status === "SETTLED");
        if (isSettled) settledCount++; else pendingCount++;

        let bName = (m.bank_name || "").trim();
        if (!bName || bName === "-" || bName === "Not Provided" || bName === "Not Configured" || bName.toUpperCase() === "CASH") {
          bName = "Direct Cash";
        }

        if (!bankBreakdown[bName]) {
          bankBreakdown[bName] = { count: 0, totalAmount: 0, paidCount: 0, pendingCount: 0 };
        }
        bankBreakdown[bName].count++;
        bankBreakdown[bName].totalAmount += Number(m.total_amount !== undefined ? m.total_amount : m.net_amount || 0);
        if (isSettled) bankBreakdown[bName].paidCount++; else bankBreakdown[bName].pendingCount++;
      });

      // 1. Update 6 Center KPI Cards
      const elMembers = document.getElementById("ovReportTotalMembers");
      const elMilk = document.getElementById("ovReportTotalMilk");
      const elLitres = document.getElementById("overviewTotalLitres");
      const elFeed = document.getElementById("ovReportTotalFeed");
      const elAdv = document.getElementById("ovReportTotalAdv");
      const elNet = document.getElementById("ovReportNetPayable");
      const elRatio = document.getElementById("ovReportSettledRatio");
      const elRatioSub = document.getElementById("ovReportSettledSub");

      if (elMembers) elMembers.innerText = totalMembers;
      if (elMilk) elMilk.innerText = `₹${totalMilk.toLocaleString('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2})}`;
      if (elLitres) elLitres.innerText = `${totalLitres.toFixed(2)} L`;
      if (elFeed) elFeed.innerText = `₹${totalFeed.toLocaleString('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2})}`;
      if (elAdv) elAdv.innerText = `₹${totalAdv.toLocaleString('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2})}`;
      if (elNet) elNet.innerText = `₹${netCenter.toLocaleString('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2})}`;
      if (elRatio) elRatio.innerText = `${settledCount} / ${totalMembers} Settled`;
      if (elRatioSub) elRatioSub.innerText = `${pendingCount} Pending settlement`;

      // 2. Update Paid vs Not Paid Strip
      const pvsnp = document.getElementById("centerPaidVsNotPaidRow");
      if (pvsnp) {
        pvsnp.innerHTML = `
          <span class="badge-status-pill settled" style="margin-right: 8px;">
            <i class="fa-solid fa-circle-check"></i> ${settledCount} Paid
          </span>
          <span class="badge-status-pill pending">
            <i class="fa-solid fa-clock"></i> ${pendingCount} Not Paid
          </span>
        `;
      }

      // 3. Update Bank-Wise Breakdown Pills
      const bContainer = document.getElementById("centerBankBreakdownContainer");
      if (bContainer) {
        let bHtml = "";
        Object.keys(bankBreakdown).forEach(bKey => {
          const item = bankBreakdown[bKey];
          const isCash = bKey === "Direct Cash";
          const icon = isCash ? "fa-money-bill-1" : "fa-building-columns";
          const iconColor = isCash ? "#16a34a" : "#2563eb";

          bHtml += `
            <div class="bank-payout-pill">
              <div class="bank-pill-icon" style="background:#f1f5f9; color:${iconColor};">
                <i class="fa-solid ${icon}"></i>
              </div>
              <div class="bank-pill-content">
                <div class="bank-pill-name">${safeText(bKey)}</div>
                <div class="bank-pill-amount">₹${item.totalAmount.toLocaleString('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2})}</div>
                <div class="bank-pill-sub">${item.count} farmer${item.count !== 1 ? 's' : ''} (${item.paidCount} paid, ${item.pendingCount} due)</div>
              </div>
            </div>
          `;
        });
        bContainer.innerHTML = bHtml;
      }

      // 4. Render Table
      filterOverallReportTable();
    })
    .catch(err => {
      console.error("Error loading overall report:", err);
      if (tbody) tbody.innerHTML = '<tr><td colspan="10" style="text-align:center; padding:24px; color:#ef4444;">Network error while fetching centre overall report.</td></tr>';
      if (tfoot) tfoot.innerHTML = "";
    });
}

function filterOverallReportTable() {
  const query = (document.getElementById("ovReportSearch")?.value || "").toLowerCase().trim();
  const statusFilter = document.getElementById("ovReportStatusFilter")?.value || "ALL";
  const routeFilter = document.getElementById("ovReportRouteFilter")?.value || "ALL";

  let filtered = _overallReportCache.filter(m => {
    // 1. Text Search
    const textMatch = !query ||
      String(m.id || m.user_id || "").toLowerCase().includes(query) ||
      String(m.name || m.user_name || "").toLowerCase().includes(query) ||
      String(m.phone || "").toLowerCase().includes(query) ||
      String(m.bank_name || "").toLowerCase().includes(query) ||
      String(m.bank_account_no || "").toLowerCase().includes(query) ||
      String(m.ifsc_code || "").toLowerCase().includes(query);

    if (!textMatch) return false;

    // 2. Status Filter
    const isSettled = Boolean(m.is_settled || m.payment_status === "SETTLED");
    if (statusFilter === "SETTLED" && !isSettled) return false;
    if (statusFilter === "PENDING" && isSettled) return false;

    // 3. Route Filter
    const uidNum = parseInt(m.id || m.user_id || 0, 10);
    const assignedRoute = m.route || (uidNum % 3 === 1 ? "Route 01" : (uidNum % 3 === 2 ? "Route 02" : "Route 03"));
    m.route = assignedRoute;

    if (routeFilter !== "ALL" && assignedRoute !== routeFilter) return false;

    return true;
  });

  renderOverallReportTable(filtered);
}

function renderOverallReportTable(members) {
  const tbody = document.getElementById("ovReportTableBody");
  const tfoot = document.getElementById("ovReportTfoot");
  const shownCountEl = document.getElementById("ovShownCount");
  const totalCountEl = document.getElementById("ovTotalCount");

  if (shownCountEl) shownCountEl.innerText = members.length;
  if (totalCountEl) totalCountEl.innerText = _overallReportCache.length;

  if (!tbody) return;

  if (members.length === 0) {
    tbody.innerHTML = '<tr><td colspan="10" style="text-align:center; padding:32px; color:#94a3b8;">No dairy members found matching your search and filter criteria.</td></tr>';
    if (tfoot) tfoot.innerHTML = "";
    return;
  }

  let html = "";
  let grandLitres = 0;
  let grandFeed = 0;
  let grandAdv = 0;
  let grandNet = 0;

  members.forEach((m, idx) => {
    const ltr = Number(m.total_litres || 0);
    const feed = Number(m.feed_deduction || 0);
    const adv = Number(m.advances_amount !== undefined ? m.advances_amount : m.advances_and_payouts || 0);
    const net = Number(m.total_amount !== undefined ? m.total_amount : m.net_amount || 0);

    grandLitres += ltr;
    grandFeed += feed;
    grandAdv += adv;
    grandNet += net;

    const isSettled = Boolean(m.is_settled || m.payment_status === "SETTLED");
    const netColor = net >= 0 ? "#15803d" : "#dc2626";
    const netPrefix = net < 0 ? "-₹" : "₹";

    const bName = (m.bank_name && m.bank_name !== "-" && m.bank_name !== "Not Provided" && m.bank_name.toUpperCase() !== "CASH")
      ? m.bank_name
      : "Direct Cash";

    const statusBadge = isSettled
      ? `<span class="badge-status-pill settled" style="cursor:pointer;" onclick="quickToggleSettlement('${safeText(m.id || m.user_id)}', false)" title="Payment is Settled. Click to mark as Not Settled."><i class="fa-solid fa-circle-check"></i> Settled</span>`
      : `<span class="badge-status-pill pending" style="cursor:pointer;" onclick="quickToggleSettlement('${safeText(m.id || m.user_id)}', true)" title="Payment is Pending. Click to mark as Settled."><i class="fa-solid fa-clock"></i> Not Settled</span>`;

    html += `
      <tr style="border-bottom: 1px solid #f1f5f9;">
        <td style="font-weight:700;">
          <span class="badge" style="background:#eff6ff; color:#1d4ed8; font-weight:700; font-size:0.8rem; padding:3px 8px; border-radius:4px; border:1px solid #bfdbfe;">
            #${safeText(m.id || m.user_id)}
          </span>
        </td>
        <td>
          <div style="font-weight:700; color:#0f172a;">${safeText(m.name || m.user_name)}</div>
          <div style="font-size:0.75rem; color:#64748b;">${safeText(m.phone || 'No Phone')} • ${safeText(m.route || 'Route 01')}</div>
        </td>
        <td style="text-align:right; font-weight:700; color:#0284c7;">${ltr.toFixed(2)} L</td>
        <td style="color:#475569; font-size:0.82rem;">${safeText(m.feed_details || '-')}</td>
        <td style="text-align:right; font-weight:600; color:${feed > 0 ? '#b91c1c' : '#94a3b8'};">₹${feed.toFixed(2)}</td>
        <td style="text-align:right; font-weight:600; color:${adv > 0 ? '#d97706' : '#94a3b8'};">₹${adv.toFixed(2)}</td>
        <td style="text-align:right; font-weight:800; color:${netColor}; font-size:0.95rem;">${netPrefix}${Math.abs(net).toFixed(2)}</td>
        <td style="font-size:0.82rem; color:#334155;">
          <i class="fa-solid ${bName === 'Direct Cash' ? 'fa-money-bill-1' : 'fa-building-columns'}" style="margin-right:4px; color:#64748b;"></i>
          ${safeText(bName)}
        </td>
        <td style="text-align:center;">${statusBadge}</td>
        <td style="text-align:center;">
          <button type="button" class="btn-view-pay" onclick="openPaymentDrawer('${safeText(m.id || m.user_id)}')" title="View financial breakdown and process payment">
            <i class="fa-solid fa-credit-card"></i> View / Pay
          </button>
        </td>
      </tr>
    `;
  });

  tbody.innerHTML = html;

  if (tfoot) {
    const netColor = grandNet >= 0 ? "#15803d" : "#dc2626";
    const netPrefix = grandNet < 0 ? "-₹" : "₹";
    tfoot.innerHTML = `
      <tr style="background:#f8fafc; font-weight:800; border-top:2px solid #cbd5e1;">
        <td colspan="2" style="padding:12px 14px;">Center Summary (${members.length} Farmers)</td>
        <td style="padding:12px 14px; text-align:right; color:#0284c7; font-weight:800;">${grandLitres.toFixed(2)} L</td>
        <td style="padding:12px 14px; color:#64748b;">—</td>
        <td style="padding:12px 14px; text-align:right; color:#b91c1c; font-weight:800;">₹${grandFeed.toFixed(2)}</td>
        <td style="padding:12px 14px; text-align:right; color:#d97706; font-weight:800;">₹${grandAdv.toFixed(2)}</td>
        <td style="padding:12px 14px; text-align:right; color:${netColor}; font-weight:800; font-size:1.05rem;">
          ${netPrefix}${Math.abs(grandNet).toLocaleString('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2})}
        </td>
        <td colspan="3" style="text-align:center; color:#64748b;">Total Center Obligation</td>
      </tr>
    `;
  }
}

function quickToggleSettlement(userId, markSettled) {
  const aid = localStorage.getItem("author_id");
  if (!aid || !userId) return;

  const range = getAuthorPassbookDateRange();

  fetch(`${API}/api/admin/set_payout_settlement_status`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({
      author_id: aid,
      user_id: userId,
      from_date: range.from,
      to_date: range.to,
      is_settled: Boolean(markSettled)
    })
  })
    .then(r => r.json())
    .then(data => {
      if (data.success) {
        if (typeof showToast === "function") {
          showToast(`Member #${userId} marked as ${markSettled ? "Settled" : "Not Settled"}!`, "success");
        }
        loadAuthorOverallReport();
        const currentSel = document.getElementById("authorPassbookSupplierSelect");
        if (currentSel && currentSel.value === userId) {
          onPassbookMemberChange();
        }
      } else {
        alert(data.error || "Failed to update settlement status.");
      }
    })
    .catch(err => {
      console.error("Error updating settlement status:", err);
      alert("Network error updating settlement status.");
    });
}

// -----------------------------------------------------------------------------
// SIDE DRAWER CONTROLLER: View / Pay
// -----------------------------------------------------------------------------
function openPaymentDrawer(userId) {
  window._drawerActiveUserId = userId;

  const drawer = document.getElementById("payoutSideDrawer");
  const backdrop = document.getElementById("payoutDrawerBackdrop");
  if (drawer) drawer.classList.add("open");
  if (backdrop) backdrop.classList.add("open");

  const member = _overallReportCache.find(m => String(m.id || m.user_id) === String(userId)) || _cachedMembersMap[userId] || {};
  const range = getAuthorPassbookDateRange();

  const titleEl = document.getElementById("drawerMemberTitle");
  const subEl = document.getElementById("drawerMemberSub");
  const periodEl = document.getElementById("drawerPeriodLabel");

  if (titleEl) titleEl.innerText = `${member.name || member.user_name || "Member #" + userId} (#${userId})`;
  if (subEl) subEl.innerText = `${member.phone || "No phone"} • Route: ${member.route || "Route 01"}`;
  if (periodEl) periodEl.innerText = `${range.from} to ${range.to}`;

  const ltr = Number(member.total_litres || 0);
  const milk = Number(member.total_milk_amount || 0);
  const feed = Number(member.feed_deduction || 0);
  const adv = Number(member.advances_amount !== undefined ? member.advances_amount : member.advances_and_payouts || 0);
  const net = Number(member.total_amount !== undefined ? member.total_amount : member.net_amount || 0);

  const elLtr = document.getElementById("drawerKpiLitres");
  const elMilk = document.getElementById("drawerKpiMilk");
  const elFeed = document.getElementById("drawerKpiFeed");
  const elAdv = document.getElementById("drawerKpiAdv");
  const elNet = document.getElementById("drawerKpiNet");

  if (elLtr) elLtr.innerText = `${ltr.toFixed(2)} L`;
  if (elMilk) elMilk.innerText = `₹${milk.toLocaleString('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2})}`;
  if (elFeed) elFeed.innerText = `₹${feed.toLocaleString('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2})}`;
  if (elAdv) elAdv.innerText = `₹${adv.toLocaleString('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2})}`;

  if (elNet) {
    if (net < 0) {
      elNet.innerText = `-₹${Math.abs(net).toLocaleString('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2})}`;
      elNet.style.color = "#dc2626";
    } else {
      elNet.innerText = `₹${net.toLocaleString('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2})}`;
      elNet.style.color = "#1d4ed8";
    }
  }

  // Recovery Pending Warning in Drawer
  const recoveryAlert = document.getElementById("drawerRecoveryPendingAlert");
  const recoveryAmt = document.getElementById("drawerRecoveryAmtSpan");
  const payAmtInput = document.getElementById("drawerPayAmount");
  const saveBtn = document.getElementById("btnSavePaymentDrawer");

  if (net < 0) {
    if (recoveryAlert) recoveryAlert.style.display = "flex";
    if (recoveryAmt) recoveryAmt.innerText = `₹${Math.abs(net).toLocaleString('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2})}`;
    if (payAmtInput) payAmtInput.value = "0.00";
    if (saveBtn) {
      saveBtn.disabled = true;
      saveBtn.style.opacity = "0.6";
      saveBtn.style.cursor = "not-allowed";
      saveBtn.title = "Disbursement locked: recovery pending";
    }
  } else {
    if (recoveryAlert) recoveryAlert.style.display = "none";
    if (payAmtInput) payAmtInput.value = net.toFixed(2);
    if (saveBtn) {
      saveBtn.disabled = false;
      saveBtn.style.opacity = "1";
      saveBtn.style.cursor = "pointer";
      saveBtn.title = "Save payment";
    }
  }

  // Populate drawer bank & account
  populateBankDropdown("drawerPayBank", member.bank_name || "");

  const accInput = document.getElementById("drawerPayAccountNo");
  const ifscInput = document.getElementById("drawerPayIfsc");
  if (accInput) accInput.value = (member.bank_account_no && member.bank_account_no !== "-") ? member.bank_account_no : "";
  if (ifscInput) ifscInput.value = (member.ifsc_code && member.ifsc_code !== "-") ? member.ifsc_code : "";

  const dateInput = document.getElementById("drawerPayDate");
  if (dateInput && !dateInput.value) {
    dateInput.value = new Date().toISOString().split("T")[0];
  }

  const refInput = document.getElementById("drawerPayReference");
  if (refInput) {
    const todayStr = new Date().toISOString().split("T")[0].replace(/-/g, "");
    refInput.value = `PAY-${todayStr}-${userId}`;
  }

  const isSettled = Boolean(member.is_settled || member.payment_status === "SETTLED");
  const toggle = document.getElementById("drawerPayStatusToggle");
  const label = document.getElementById("drawerPayStatusLabel");
  if (toggle) toggle.checked = isSettled;
  if (label) {
    label.innerText = isSettled ? "Paid" : "Not Paid";
    label.className = isSettled ? "payout-toggle-label status-paid" : "payout-toggle-label status-unpaid";
  }
}

function closePaymentDrawer() {
  const drawer = document.getElementById("payoutSideDrawer");
  const backdrop = document.getElementById("payoutDrawerBackdrop");
  if (drawer) drawer.classList.remove("open");
  if (backdrop) backdrop.classList.remove("open");
}

function selectMemberAndCloseDrawer(userId) {
  closePaymentDrawer();
  const select = document.getElementById("authorPassbookSupplierSelect");
  if (select && userId) {
    select.value = userId;
    onPassbookMemberChange();
    const panel = document.getElementById("memberActiveFinancialPanel");
    if (panel) {
      panel.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }
}

// -----------------------------------------------------------------------------
// PDF & CSV EXPORTS
// -----------------------------------------------------------------------------
function downloadCenterOverallPDF() {
  const aid = localStorage.getItem("author_id");
  if (!aid) {
    alert("Author session required.");
    return;
  }
  const range = getAuthorPassbookDateRange();
  const url = `${API}/api/farmer/passbook/pdf?author_id=${encodeURIComponent(aid)}&user_id=OVERALL&from=${encodeURIComponent(range.from)}&to=${encodeURIComponent(range.to)}`;
  window.open(url, "_blank");
}

function exportOverallReportCSV() {
  if (!_overallReportCache || _overallReportCache.length === 0) {
    alert("No report data available to export.");
    return;
  }

  const range = getAuthorPassbookDateRange();
  let csv = "Member ID,Member Name,Phone,Route,Total Litres,Feed Details,Feed Deduction (INR),Advances & Loans (INR),Net Amount Payable (INR),Payment Method,Bank Account,IFSC,Payment Status\\n";

  _overallReportCache.forEach(m => {
    const id = `"${(m.id || m.user_id || '').toString().replace(/"/g, '""')}"`;
    const name = `"${(m.name || m.user_name || '').toString().replace(/"/g, '""')}"`;
    const phone = `"${(m.phone || '').toString().replace(/"/g, '""')}"`;
    const route = `"${(m.route || 'Route 01').toString().replace(/"/g, '""')}"`;
    const ltr = Number(m.total_litres || 0).toFixed(2);
    const fdesc = `"${(m.feed_details || '-').toString().replace(/"/g, '""')}"`;
    const fded = Number(m.feed_deduction || 0).toFixed(2);
    const adv = Number(m.advances_amount !== undefined ? m.advances_amount : m.advances_and_payouts || 0).toFixed(2);
    const net = Number(m.total_amount !== undefined ? m.total_amount : m.net_amount || 0).toFixed(2);
    const method = `"${(m.bank_name || 'Direct Cash').toString().replace(/"/g, '""')}"`;
    const acc = `"${(m.bank_account_no || '').toString().replace(/"/g, '""')}"`;
    const ifsc = `"${(m.ifsc_code || '').toString().replace(/"/g, '""')}"`;
    const status = (m.is_settled || m.payment_status === "SETTLED") ? "Settled" : "Not Settled";

    csv += `${id},${name},${phone},${route},${ltr},${fdesc},${fded},${adv},${net},${method},${acc},${ifsc},"${status}"\\n`;
  });

  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = `Center_Overall_Payout_Report_${range.from}_to_${range.to}.csv`;
  link.click();
}

// Fallback alias for passbook loading
function loadAuthorPassbook() {
  const select = document.getElementById("authorPassbookSupplierSelect");
  if (select && select.value && select.value !== "OVERALL") {
    onPassbookMemberChange();
  } else {
    loadAuthorOverallReport();
  }
}

window.switchPortalTab = switchPortalTab;
window.initAuthorPassbook = initAuthorPassbook;
window.refreshCombinedPayoutView = refreshCombinedPayoutView;
window.onPassbookMemberChange = onPassbookMemberChange;
window.onPaymentBankChange = onPaymentBankChange;
window.onPaymentStatusToggleChange = onPaymentStatusToggleChange;
window.saveMemberPayment = saveMemberPayment;
window.quickToggleSettlement = quickToggleSettlement;
window.openPaymentDrawer = openPaymentDrawer;
window.closePaymentDrawer = closePaymentDrawer;
window.selectMemberAndCloseDrawer = selectMemberAndCloseDrawer;
window.downloadCenterOverallPDF = downloadCenterOverallPDF;
window.exportOverallReportCSV = exportOverallReportCSV;
window.filterOverallReportTable = filterOverallReportTable;
window.loadAuthorOverallReport = loadAuthorOverallReport;
window.loadAuthorPassbook = loadAuthorPassbook;
'''

content = content[:idx_start] + new_payout_code + content[idx_end:]

# 3. Replace the Advance Modal controller functions: openAuthorDisburseAdvanceModal up to checkPendingFeedOrdersBadge
adv_start_marker = 'function openAuthorDisburseAdvanceModal() {'
adv_end_marker = '// --- 6. Feed Entry Member Orders Integration ---'

a_start = content.find(adv_start_marker)
a_end = content.find(adv_end_marker)

if a_start != -1 and a_end != -1:
    new_adv_code = '''function openAuthorDisburseAdvanceModal() {
  const aid = localStorage.getItem("author_id");
  const modal = document.getElementById("authorDisburseAdvanceModal");
  if (modal) modal.style.display = "flex";

  const memberSelect = document.getElementById("authorAdvMemberSelect");
  const currentPassbookUser = document.getElementById("authorPassbookSupplierSelect")?.value;

  // Populate dropdown if needed
  if (memberSelect && _allAuthorMembersList.length > 0) {
    let opts = '<option value="">-- Choose Member --</option>';
    _allAuthorMembersList.forEach(u => {
      opts += `<option value="${safeText(u.user_id)}">${safeText(u.user_id)} - ${safeText(u.user_name)} (${safeText(u.phone || 'No Phone')})</option>`;
    });
    memberSelect.innerHTML = opts;
  }

  // Pre-select current member if one is already selected
  if (memberSelect && currentPassbookUser && currentPassbookUser !== "OVERALL") {
    memberSelect.value = currentPassbookUser;
  }

  const amtInput = document.getElementById("authorAdvAmount");
  const dateInput = document.getElementById("authorAdvDate");
  const noteInput = document.getElementById("authorAdvNote");
  const warnEl = document.getElementById("authorAdvLimitWarning");

  if (amtInput) amtInput.value = "";
  if (noteInput) noteInput.value = "";
  if (warnEl) {
    warnEl.style.display = "none";
    warnEl.innerText = "";
  }
  if (dateInput) {
    dateInput.value = new Date().toISOString().split("T")[0];
  }

  onAdvanceModalMemberChange();
}

function onAdvanceModalMemberChange() {
  const aid = localStorage.getItem("author_id");
  const select = document.getElementById("authorAdvMemberSelect");
  const userId = select ? select.value.trim() : "";

  const nameEl = document.getElementById("authorAdvMemberName");
  const earnEl = document.getElementById("authorAdv15dEarnings");
  const capEl = document.getElementById("authorAdvCapPercent");
  const maxEl = document.getElementById("authorAdvMaxEligible");
  const warnEl = document.getElementById("authorAdvLimitWarning");

  _authorCurrentAdvMaxEligible = 0;
  if (warnEl) {
    warnEl.style.display = "none";
    warnEl.innerText = "";
  }

  if (!userId) {
    if (nameEl) nameEl.innerText = "-- Choose Member --";
    if (earnEl) earnEl.innerText = "₹0.00";
    if (capEl) capEl.innerText = "50%";
    if (maxEl) maxEl.innerText = "₹0.00";
    return;
  }

  const selectedText = select.options[select.selectedIndex] ? select.options[select.selectedIndex].text : userId;
  if (nameEl) nameEl.innerText = selectedText;
  if (earnEl) earnEl.innerText = "Calculating...";
  if (maxEl) maxEl.innerText = "Calculating...";

  const today = new Date();
  const pastDate = new Date();
  pastDate.setDate(today.getDate() - 15);
  const fromDate = pastDate.toISOString().split("T")[0];
  const toDate = today.toISOString().split("T")[0];

  Promise.all([
    fetch(`${API}/get_author_profile/${encodeURIComponent(aid)}`, { credentials: "include" }).then(r => r.json()).catch(() => ({})),
    fetch(`${API}/payment_report?from_date=${fromDate}&to_date=${toDate}&user_id=${encodeURIComponent(userId)}&author_id=${encodeURIComponent(aid)}`, { credentials: "include" }).then(r => r.json()).catch(() => ({}))
  ]).then(([authorRes, payRes]) => {
    let capPct = 50.0;
    if (authorRes && authorRes.success && authorRes.data && authorRes.data.advance_cap_percent !== undefined) {
      capPct = Number(authorRes.data.advance_cap_percent);
    }
    const earnings15d = (payRes && payRes.success && payRes.milk_total) ? Number(payRes.milk_total) : 0;
    const maxAllowed = Math.round(((earnings15d * capPct) / 100.0) * 100) / 100;
    _authorCurrentAdvMaxEligible = maxAllowed;

    if (earnEl) earnEl.innerText = `₹${earnings15d.toFixed(2)}`;
    if (capEl) capEl.innerText = `${capPct.toFixed(0)}%`;
    if (maxEl) maxEl.innerText = `₹${maxAllowed.toFixed(2)}`;
  }).catch(() => {
    if (earnEl) earnEl.innerText = "₹0.00";
    if (maxEl) maxEl.innerText = "₹0.00";
    _authorCurrentAdvMaxEligible = 0;
  });
}

function checkAuthorAdvLimit() {
  const amtInput = document.getElementById("authorAdvAmount");
  const warnEl = document.getElementById("authorAdvLimitWarning");
  if (!amtInput || !warnEl) return;

  const amt = parseFloat(amtInput.value || 0);
  if (_authorCurrentAdvMaxEligible > 0 && amt > _authorCurrentAdvMaxEligible) {
    warnEl.style.display = "block";
    warnEl.innerText = `⚠️ Amount of ₹${amt.toFixed(2)} exceeds the eligible 15-day revenue cap of ₹${_authorCurrentAdvMaxEligible.toFixed(2)}.`;
  } else {
    warnEl.style.display = "none";
    warnEl.innerText = "";
  }
}

function closeAuthorDisburseAdvanceModal() {
  const modal = document.getElementById("authorDisburseAdvanceModal");
  if (modal) modal.style.display = "none";
}

function submitAuthorDisburseAdvance() {
  const aid = localStorage.getItem("author_id");
  const select = document.getElementById("authorAdvMemberSelect");
  const userId = select ? select.value.trim() : "";
  const amtInput = document.getElementById("authorAdvAmount");
  const typeSelect = document.getElementById("authorAdvType");
  const bankSelect = document.getElementById("authorAdvFundingBank");
  const dateInput = document.getElementById("authorAdvDate");
  const noteInput = document.getElementById("authorAdvNote");
  const btn = document.getElementById("btnAuthorSubmitAdvance");

  if (!userId) {
    alert("Please select a milk producer / member first.");
    if (select) select.focus();
    return;
  }

  const amount = amtInput ? parseFloat(amtInput.value) : 0;
  if (!amount || amount <= 0) {
    alert("Please enter a valid amount greater than ₹0.");
    if (amtInput) amtInput.focus();
    return;
  }

  const advType = typeSelect ? typeSelect.value : "CASH_ADVANCE";
  const fundingBank = bankSelect ? bankSelect.value : "Direct Cash";
  const advDate = dateInput ? dateInput.value : new Date().toISOString().split("T")[0];
  const note = noteInput ? noteInput.value.trim() : "";

  if (btn) {
    btn.disabled = true;
    btn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Disbursing...`;
  }

  fetch(`${API}/api/admin/issue_advance`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({
      author_id: aid,
      user_id: userId,
      amount: amount,
      date: advDate,
      note: note,
      request_type: advType,
      type: advType,
      funding_bank: fundingBank
    })
  })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        if (typeof showToast === "function") {
          showToast(data.message || "Advance/Loan recorded successfully! Ledger debited.", "success");
        } else {
          alert(data.message || "Advance/Loan recorded successfully! Ledger debited.");
        }
        closeAuthorDisburseAdvanceModal();

        // Refresh that member's ledger if currently selected
        const currentSel = document.getElementById("authorPassbookSupplierSelect");
        if (currentSel && currentSel.value === userId) {
          onPassbookMemberChange();
        }

        // Refresh center report (updates Open Advances card and directory)
        loadAuthorOverallReport();
      } else {
        alert(data.error || "Failed to disburse advance/loan.");
      }
    })
    .catch(err => {
      console.error("Error issuing advance:", err);
      alert("Network error while recording advance/loan.");
    })
    .finally(() => {
      if (btn) {
        btn.disabled = false;
        btn.innerHTML = `<i class="fa-solid fa-hand-holding-dollar"></i> Disburse Advance / Loan`;
      }
    });
}

window.openAuthorDisburseAdvanceModal = openAuthorDisburseAdvanceModal;
window.closeAuthorDisburseAdvanceModal = closeAuthorDisburseAdvanceModal;
window.onAdvanceModalMemberChange = onAdvanceModalMemberChange;
window.checkAuthorAdvLimit = checkAuthorAdvLimit;
window.submitAuthorDisburseAdvance = submitAuthorDisburseAdvance;

'''
    content = content[:a_start] + new_adv_code + content[a_end:]
    print("SUCCESS: Replaced Advance Modal Controller Functions")
else:
    print(f"WARNING: Could not find Advance Modal markers: a_start={a_start}, a_end={a_end}")

with open(path, 'w', encoding='utf-8') as f:
    f.write(content)

print("SUCCESS: Updated frontend/script.js with complete combined portal logic.")
