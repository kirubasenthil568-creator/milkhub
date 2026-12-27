script_path = "frontend/script.js"
content = open(script_path, "r", encoding="utf-8").read()

# 1. Update initAuthorPassbook
old_init_block = '''  if (fromEl && !fromEl.value) {
    fromEl.value = `${yyyy}-${mm}-01`;
  }
  if (toEl && !toEl.value) {
    toEl.value = `${yyyy}-${mm}-${dd}`;
  }'''

new_init_block = '''  if (fromEl && !fromEl.value) {
    fromEl.value = `${yyyy}-${mm}-01`;
  }
  if (toEl && !toEl.value) {
    toEl.value = `${yyyy}-${mm}-${dd}`;
  }

  const ovFrom = document.getElementById("payoutOverviewFromDate");
  const ovTo = document.getElementById("payoutOverviewToDate");
  if (ovFrom && !ovFrom.value) ovFrom.value = `${yyyy}-${mm}-01`;
  if (ovTo && !ovTo.value) ovTo.value = `${yyyy}-${mm}-${dd}`;
  if (typeof loadCenterFinancialOverview === "function") loadCenterFinancialOverview();
  if (typeof loadRecentPayoutActivity === "function") loadRecentPayoutActivity();'''

if old_init_block in content and "loadCenterFinancialOverview()" not in content:
    content = content.replace(old_init_block, new_init_block)
    print("Updated initAuthorPassbook to invoke overview & activity!")

# 2. Append Javascript Handlers for Payout & Advance Workflows
js_handlers = '''
/* ============================================================
   MEMBER ACCOUNT & PAYOUT: OVERVIEW & INTERACTIVE WORKFLOWS
   ============================================================ */

let _centerPaymentMembers = [];
let _activePaySelectedMember = null;
let _activePayBillData = null;
let _activeAdvanceMembers = [];
let _activeAdvSelectedMember = null;
let _activeAdvDetails = null;

// --- A. Center-Wide Financial Overview ---
function loadCenterFinancialOverview() {
  const aid = localStorage.getItem("author_id");
  if (!aid) return;

  const fromEl = document.getElementById("payoutOverviewFromDate");
  const toEl = document.getElementById("payoutOverviewToDate");
  const fromDate = fromEl ? fromEl.value : "";
  const toDate = toEl ? toEl.value : "";

  let url = `${API}/api/admin/center_financial_overview?author_id=${encodeURIComponent(aid)}`;
  if (fromDate) url += `&from_date=${encodeURIComponent(fromDate)}`;
  if (toDate) url += `&to_date=${encodeURIComponent(toDate)}`;

  fetch(url, { credentials: "include" })
    .then(res => res.json())
    .then(res => {
      if (res.success && res.kpis) {
        const k = res.kpis;
        const mcEl = document.getElementById("overviewMilkCredits");
        const fdEl = document.getElementById("overviewFeedDeductions");
        const oaEl = document.getElementById("overviewOpenAdvances");
        const tpEl = document.getElementById("overviewTotalPayable");
        const prEl = document.getElementById("overviewPaidRatio");
        const prsEl = document.getElementById("overviewPaidRatioSub");

        if (mcEl) mcEl.textContent = `+₹${Number(k.milk_credits || 0).toFixed(2)}`;
        if (fdEl) fdEl.textContent = `-₹${Number(k.feed_deductions || 0).toFixed(2)}`;
        if (oaEl) oaEl.textContent = `-₹${Number(k.open_advances || 0).toFixed(2)}`;
        if (tpEl) tpEl.textContent = `₹${Number(k.total_payable || 0).toFixed(2)}`;
        if (prEl) prEl.textContent = k.paid_ratio || `${k.paid_count || 0} / ${k.total_members_with_dues || 0} Paid`;
        if (prsEl) prsEl.textContent = `${k.paid_count || 0} settled vs ${k.total_members_with_dues || 0} members with dues`;
      }
    })
    .catch(err => console.error("Error loading center financial overview:", err));
}
window.loadCenterFinancialOverview = loadCenterFinancialOverview;

// --- B. Recent Payout & Advance Activity Stream ---
function loadRecentPayoutActivity() {
  const aid = localStorage.getItem("author_id");
  if (!aid) return;

  const tbody = document.getElementById("recentPayoutActivityBody");
  if (!tbody) return;

  fetch(`${API}/api/admin/payout_activity?author_id=${encodeURIComponent(aid)}`, { credentials: "include" })
    .then(res => res.json())
    .then(res => {
      if (res.success && Array.isArray(res.activities) && res.activities.length > 0) {
        tbody.innerHTML = res.activities.map(a => {
          const isSettled = a.status === "Settled";
          const badgeClass = isSettled ? "status-pill-paid" : "status-pill-not-paid";
          const typeIcon = a.type === "PAYOUT" ? "fa-credit-card" : "fa-hand-holding-dollar";
          const typeColor = a.type === "PAYOUT" ? "#2563eb" : "#d97706";
          const typeName = a.type === "PAYOUT" ? "Member Payout" : "Cash Advance";
          return `
            <tr>
              <td><strong>${escapeHtml(a.date || "--")}</strong></td>
              <td>
                <div style="font-weight: 600; color: #0f172a;">${escapeHtml(a.user_name || "--")}</div>
                <small style="color: #64748b;">ID: ${escapeHtml(a.user_id || "--")}</small>
              </td>
              <td>
                <span style="display: inline-flex; align-items: center; gap: 6px; font-weight: 500; color: ${typeColor};">
                  <i class="fa-solid ${typeIcon}"></i> ${typeName}
                </span>
              </td>
              <td style="text-align: right; font-weight: 700; color: #0f172a;">
                ₹${Number(a.amount || 0).toFixed(2)}
              </td>
              <td>
                <div style="font-weight: 500;">${escapeHtml(a.payment_mode || "CASH")}</div>
                <small style="color: #94a3b8; font-family: monospace;">${escapeHtml(a.reference_no || "--")}</small>
              </td>
              <td style="text-align: center;">
                <span class="${badgeClass}">
                  <i class="fa-solid ${isSettled ? 'fa-check' : 'fa-clock'}"></i> ${escapeHtml(a.status || "Pending")}
                </span>
              </td>
            </tr>
          `;
        }).join("");
      } else {
        tbody.innerHTML = `<tr><td colspan="6" style="text-align:center; padding:16px; color:#94a3b8;">No settlement activity recorded yet for this center.</td></tr>`;
      }
    })
    .catch(err => {
      console.error("Error loading payout activity:", err);
      if (tbody) {
        tbody.innerHTML = `<tr><td colspan="6" style="text-align:center; padding:16px; color:#ef4444;">Error loading recent settlement records.</td></tr>`;
      }
    });
}
window.loadRecentPayoutActivity = loadRecentPayoutActivity;

// --- C. Make Payment Wizard (5 Steps) ---
function openMakePaymentModal() {
  const modal = document.getElementById("makePaymentModal");
  if (!modal) return;
  modal.style.display = "flex";
  goToPayStep(1);

  // Load members for payment
  const aid = localStorage.getItem("author_id");
  const container = document.getElementById("payMemberListContainer");
  if (container) container.innerHTML = `<div style="text-align:center; padding:24px; color:#94a3b8;">Loading members & dues...</div>`;

  fetch(`${API}/api/admin/members_payment_details?author_id=${encodeURIComponent(aid)}`, { credentials: "include" })
    .then(res => res.json())
    .then(res => {
      if (res.success && Array.isArray(res.members)) {
        _centerPaymentMembers = res.members;
        renderPaymentMembersList(_centerPaymentMembers);
      } else {
        if (container) container.innerHTML = `<div style="text-align:center; padding:24px; color:#ef4444;">No member accounts found.</div>`;
      }
    })
    .catch(err => {
      console.error("Error loading payment members:", err);
      if (container) container.innerHTML = `<div style="text-align:center; padding:24px; color:#ef4444;">Error loading member accounts.</div>`;
    });
}
window.openMakePaymentModal = openMakePaymentModal;

function closeMakePaymentModal() {
  const modal = document.getElementById("makePaymentModal");
  if (modal) modal.style.display = "none";
  _activePaySelectedMember = null;
  _activePayBillData = null;
}
window.closeMakePaymentModal = closeMakePaymentModal;

function goToPayStep(stepNumber) {
  for (let i = 1; i <= 5; i++) {
    const stepEl = document.getElementById(`payWizardStep${i}`);
    const indEl = document.getElementById(`payStepInd${i}`);
    if (stepEl) stepEl.style.display = (i === stepNumber) ? "block" : "none";
    if (indEl) {
      indEl.classList.remove("active", "completed");
      if (i === stepNumber) indEl.classList.add("active");
      else if (i < stepNumber) indEl.classList.add("completed");
    }
  }
}
window.goToPayStep = goToPayStep;

function renderPaymentMembersList(members) {
  const container = document.getElementById("payMemberListContainer");
  if (!container) return;

  if (!members || members.length === 0) {
    container.innerHTML = `<div style="text-align:center; padding:20px; color:#94a3b8;">No members matching your search.</div>`;
    return;
  }

  container.innerHTML = members.map(m => {
    const net = Number(m.net_balance || 0);
    let statusText = "Not paid";
    let statusClass = "status-pill-not-paid";
    if (net <= 0) {
      if ((m.total_milk || 0) > 0 || (m.settled_payout || 0) > 0) {
        statusText = "Paid";
        statusClass = "status-pill-paid";
      } else {
        statusText = "No dues";
        statusClass = "status-pill-no-dues";
      }
    }

    const initial = (m.user_name || "M").charAt(0).toUpperCase();
    return `
      <div class="member-search-card" onclick="selectPaymentMember('${escapeHtml(m.user_id)}')">
        <div style="display: flex; align-items: center;">
          <div class="member-search-avatar">${escapeHtml(initial)}</div>
          <div>
            <div style="font-weight: 700; color: #0f172a; font-size: 0.95rem;">${escapeHtml(m.user_name || "--")}</div>
            <div style="font-size: 0.8rem; color: #64748b;">ID: <strong>${escapeHtml(m.user_id)}</strong> | Phone: ${escapeHtml(m.phone || "--")}</div>
          </div>
        </div>
        <div style="text-align: right;">
          <div style="font-weight: 800; font-size: 1rem; color: ${net > 0 ? '#1d4ed8' : '#64748b'};">
            ₹${net.toFixed(2)}
          </div>
          <span class="${statusClass}">${statusText}</span>
        </div>
      </div>
    `;
  }).join("");
}

function filterPaymentMembers() {
  const q = (document.getElementById("payMemberSearchInput")?.value || "").toLowerCase().trim();
  if (!q) {
    renderPaymentMembersList(_centerPaymentMembers);
    return;
  }
  const filtered = _centerPaymentMembers.filter(m => 
    String(m.user_id || "").toLowerCase().includes(q) ||
    String(m.user_name || "").toLowerCase().includes(q) ||
    String(m.phone || "").toLowerCase().includes(q)
  );
  renderPaymentMembersList(filtered);
}
window.filterPaymentMembers = filterPaymentMembers;

function selectPaymentMember(userId) {
  const member = _centerPaymentMembers.find(m => String(m.user_id) === String(userId));
  if (!member) return;
  _activePaySelectedMember = member;

  // Fetch itemized bill from /api/admin/member_bill/<user_id>
  const aid = localStorage.getItem("author_id");
  const fromEl = document.getElementById("payoutOverviewFromDate");
  const toEl = document.getElementById("payoutOverviewToDate");
  const fromDate = fromEl ? fromEl.value : "";
  const toDate = toEl ? toEl.value : "";

  let url = `${API}/api/admin/member_bill/${encodeURIComponent(userId)}?author_id=${encodeURIComponent(aid)}`;
  if (fromDate) url += `&from_date=${encodeURIComponent(fromDate)}`;
  if (toDate) url += `&to_date=${encodeURIComponent(toDate)}`;

  fetch(url, { credentials: "include" })
    .then(res => res.json())
    .then(res => {
      if (res.success) {
        _activePayBillData = res;
        populatePayBillStep(res);
        goToPayStep(2);
      } else {
        alert(res.error || "Failed to load member bill details.");
      }
    })
    .catch(err => {
      console.error("Error loading member bill:", err);
      alert("Error loading member bill statement.");
    });
}
window.selectPaymentMember = selectPaymentMember;

function populatePayBillStep(b) {
  document.getElementById("payBillMemberName").textContent = `${b.user_name} (${b.user_id})`;
  document.getElementById("payBillMemberSub").textContent = `Phone: ${b.phone || '--'} | Bank: ${b.bank_name || 'Not Configured'} (${b.bank_account_no || '--'})`;

  const badge = document.getElementById("payBillStatusBadge");
  const statusTxt = document.getElementById("payBillPaymentStatusText");
  if (badge) {
    badge.className = b.payment_status === "Paid" ? "status-pill-paid" : (b.payment_status === "Not paid" ? "status-pill-not-paid" : "status-pill-no-dues");
    badge.textContent = b.payment_status;
  }
  if (statusTxt) {
    statusTxt.textContent = b.payment_status;
    statusTxt.style.color = b.payment_status === "Paid" ? "#15803d" : (b.payment_status === "Not paid" ? "#b45309" : "#64748b");
  }

  document.getElementById("payBillOpeningBal").textContent = `₹${Number(b.opening_balance || 0).toFixed(2)}`;
  document.getElementById("payBillMilkAmt").textContent = `+₹${Number(b.total_milk_amount || 0).toFixed(2)}`;
  document.getElementById("payBillFeedDeduction").textContent = `-₹${Number(b.feed_deduction || 0).toFixed(2)}`;
  document.getElementById("payBillAdvanceRecovered").textContent = `-₹${Number(b.advance_cash_recovered || 0).toFixed(2)}`;

  const finalAmt = Number(b.final_amount_to_pay || 0);
  document.getElementById("payBillFinalAmount").textContent = `₹${finalAmt.toFixed(2)}`;
  document.getElementById("payBtnAmountText").textContent = `₹${finalAmt.toFixed(2)}`;

  // Safety Lockout Check
  const alertEl = document.getElementById("payBillLockoutAlert");
  const continueBtn = document.getElementById("btnPayContinueToBank");

  if (!b.can_disburse || finalAmt <= 0) {
    if (alertEl) {
      alertEl.style.display = "block";
      const msgSpan = document.getElementById("payBillLockoutMessage");
      if (msgSpan) msgSpan.textContent = b.lockout_reason || "Member has no dues or owes money to the center. Payout cannot be disbursed.";
    }
    if (continueBtn) {
      continueBtn.disabled = true;
      continueBtn.style.opacity = "0.5";
      continueBtn.style.cursor = "not-allowed";
    }
  } else {
    if (alertEl) alertEl.style.display = "none";
    if (continueBtn) {
      continueBtn.disabled = false;
      continueBtn.style.opacity = "1";
      continueBtn.style.cursor = "pointer";
    }
  }
}

function selectPayoutBank(cardEl) {
  document.querySelectorAll("#payoutBankGrid .payout-bank-card").forEach(c => c.classList.remove("selected"));
  cardEl.classList.add("selected");
  const bankName = cardEl.getAttribute("data-bank") || "State Bank of India";
  const redirectBank = document.getElementById("redirectBankName");
  if (redirectBank) redirectBank.textContent = bankName;
}
window.selectPayoutBank = selectPayoutBank;

function onPayoutModeChange() {
  const mode = document.getElementById("payoutPaymentModeSelect")?.value || "NET_BANKING";
  const grid = document.getElementById("payoutBankGrid");
  if (grid) grid.style.display = (mode === "NET_BANKING") ? "grid" : "none";
}
window.onPayoutModeChange = onPayoutModeChange;

function initiateBankTransfer() {
  if (!_activePaySelectedMember || !_activePayBillData) return;
  const finalAmt = Number(_activePayBillData.final_amount_to_pay || 0);
  if (finalAmt <= 0) {
    alert("Member has no dues or owes money to the center. Payout cannot be disbursed.");
    return;
  }

  const selectedBankCard = document.querySelector("#payoutBankGrid .payout-bank-card.selected");
  const bankName = selectedBankCard ? selectedBankCard.getAttribute("data-bank") : "State Bank of India";
  const mode = document.getElementById("payoutPaymentModeSelect")?.value || "NET_BANKING";

  // Step 4: Simulated "Taking you to your bank" screen
  goToPayStep(4);
  const redirectBankEl = document.getElementById("redirectBankName");
  if (redirectBankEl) redirectBankEl.textContent = bankName;

  setTimeout(() => {
    // Execute API payout
    const aid = localStorage.getItem("author_id");
    const payload = {
      author_id: aid,
      user_id: _activePaySelectedMember.user_id,
      payment_mode: mode,
      bank_name: bankName,
      amount: finalAmt,
      start_date: _activePayBillData.start_date,
      end_date: _activePayBillData.end_date,
      notes: `Disbursed via ${bankName} (${mode})`
    };

    fetch(`${API}/api/admin/execute_payout`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify(payload)
    })
      .then(res => res.json())
      .then(res => {
        if (res.success) {
          // Step 5: Success screen
          goToPayStep(5);
          const refNo = res.reference_no || res.reference_code || `PAY-${new Date().toISOString().slice(0,10).replace(/-/g,"")}-${Math.floor(1000+Math.random()*9000)}`;
          document.getElementById("paySuccessRefNumber").textContent = refNo;
          document.getElementById("paySuccessMember").textContent = `${_activePaySelectedMember.user_name} (${_activePaySelectedMember.user_id})`;
          document.getElementById("paySuccessAmount").textContent = `₹${finalAmt.toFixed(2)}`;
          document.getElementById("paySuccessBank").textContent = bankName;
          document.getElementById("paySuccessTimestamp").textContent = new Date().toLocaleString();

          // Refresh center financial overview & recent activity
          loadCenterFinancialOverview();
          loadRecentPayoutActivity();
          if (typeof loadAuthorPassbook === "function") loadAuthorPassbook();
        } else {
          alert(res.error || res.message || "Payout execution failed.");
          goToPayStep(2);
        }
      })
      .catch(err => {
        console.error("Error executing payout:", err);
        alert("Error connecting to server to record payout.");
        goToPayStep(2);
      });
  }, 1600);
}
window.initiateBankTransfer = initiateBankTransfer;

function copyPayRefNumber() {
  const ref = document.getElementById("paySuccessRefNumber")?.textContent || "";
  if (ref) {
    navigator.clipboard.writeText(ref).then(() => {
      showToast("Reference number copied to clipboard!", "success");
    }).catch(() => {
      showToast("Copied: " + ref, "info");
    });
  }
}
window.copyPayRefNumber = copyPayRefNumber;

function downloadPayoutReceipt() {
  if (!_activePaySelectedMember) return;
  const uid = _activePaySelectedMember.user_id;
  const aid = localStorage.getItem("author_id");
  const fromEl = document.getElementById("payoutOverviewFromDate");
  const toEl = document.getElementById("payoutOverviewToDate");
  const fromDate = fromEl ? fromEl.value : "";
  const toDate = toEl ? toEl.value : "";

  window.open(`${API}/api/farmer/passbook/pdf?user_id=${encodeURIComponent(uid)}&author_id=${encodeURIComponent(aid)}&from_date=${encodeURIComponent(fromDate)}&to_date=${encodeURIComponent(toDate)}`, "_blank");
}
window.downloadPayoutReceipt = downloadPayoutReceipt;


// --- D. Advance Cash Request Wizard (4 Steps) ---
function openAdvanceCashModal() {
  const modal = document.getElementById("advanceCashModal");
  if (!modal) return;
  modal.style.display = "flex";
  goToAdvStep(1);

  const aid = localStorage.getItem("author_id");
  const container = document.getElementById("advMemberListContainer");
  if (container) container.innerHTML = `<div style="text-align:center; padding:24px; color:#94a3b8;">Loading members...</div>`;

  fetch(`${API}/get_users/${encodeURIComponent(aid)}`, { credentials: "include" })
    .then(res => res.json())
    .then(data => {
      const users = (data.success && Array.isArray(data.data)) ? data.data : (Array.isArray(data) ? data : []);
      _activeAdvanceMembers = users;
      renderAdvanceMembersList(_activeAdvanceMembers);
    })
    .catch(err => {
      console.error("Error loading advance members:", err);
      if (container) container.innerHTML = `<div style="text-align:center; padding:24px; color:#ef4444;">Error loading members.</div>`;
    });
}
window.openAdvanceCashModal = openAdvanceCashModal;

function closeAdvanceCashModal() {
  const modal = document.getElementById("advanceCashModal");
  if (modal) modal.style.display = "none";
  _activeAdvSelectedMember = null;
  _activeAdvDetails = null;
}
window.closeAdvanceCashModal = closeAdvanceCashModal;

function goToAdvStep(stepNumber) {
  for (let i = 1; i <= 3; i++) {
    const el = document.getElementById(`advWizardStep${i}`);
    if (el) el.style.display = (i === stepNumber) ? "block" : "none";
  }
}
window.goToAdvStep = goToAdvStep;

function renderAdvanceMembersList(members) {
  const container = document.getElementById("advMemberListContainer");
  if (!container) return;

  if (!members || members.length === 0) {
    container.innerHTML = `<div style="text-align:center; padding:20px; color:#94a3b8;">No members found.</div>`;
    return;
  }

  container.innerHTML = members.map(m => {
    const initial = (m.user_name || "M").charAt(0).toUpperCase();
    return `
      <div class="member-search-card" onclick="selectAdvanceMember('${escapeHtml(m.user_id)}')">
        <div style="display: flex; align-items: center;">
          <div class="member-search-avatar" style="background: #fef3c7; color: #b45309;">${escapeHtml(initial)}</div>
          <div>
            <div style="font-weight: 700; color: #0f172a; font-size: 0.95rem;">${escapeHtml(m.user_name || "--")}</div>
            <div style="font-size: 0.8rem; color: #64748b;">ID: <strong>${escapeHtml(m.user_id)}</strong> | Phone: ${escapeHtml(m.phone || "--")}</div>
          </div>
        </div>
        <div>
          <button type="button" class="btn-outline" style="padding: 4px 10px; font-size: 0.78rem;">
            Select &rarr;
          </button>
        </div>
      </div>
    `;
  }).join("");
}

function filterAdvanceMembers() {
  const q = (document.getElementById("advMemberSearchInput")?.value || "").toLowerCase().trim();
  if (!q) {
    renderAdvanceMembersList(_activeAdvanceMembers);
    return;
  }
  const filtered = _activeAdvanceMembers.filter(m => 
    String(m.user_id || "").toLowerCase().includes(q) ||
    String(m.user_name || "").toLowerCase().includes(q) ||
    String(m.phone || "").toLowerCase().includes(q)
  );
  renderAdvanceMembersList(filtered);
}
window.filterAdvanceMembers = filterAdvanceMembers;

function selectAdvanceMember(userId) {
  const member = _activeAdvanceMembers.find(m => String(m.user_id) === String(userId));
  if (!member) return;
  _activeAdvSelectedMember = member;

  const aid = localStorage.getItem("author_id");
  fetch(`${API}/api/admin/member_advance_details/${encodeURIComponent(userId)}?author_id=${encodeURIComponent(aid)}`, { credentials: "include" })
    .then(res => res.json())
    .then(res => {
      if (res.success) {
        _activeAdvDetails = res;
        populateAdvStep2(res);
        goToAdvStep(2);
      } else {
        alert(res.error || "Failed to load member advance details.");
      }
    })
    .catch(err => {
      console.error("Error loading advance details:", err);
      alert("Error loading advance eligibility.");
    });
}
window.selectAdvanceMember = selectAdvanceMember;

function populateAdvStep2(d) {
  document.getElementById("advMemberName").textContent = `${d.user_name} (${d.user_id})`;
  document.getElementById("advMemberSub").textContent = `Phone: ${d.phone || '--'}`;

  document.getElementById("advMilkLast15d").textContent = `₹${Number(d.earnings_15d || 0).toFixed(2)}`;
  document.getElementById("advCapPercent").textContent = `${d.cap_percent || 50}%`;
  document.getElementById("advOpenAdvance").textContent = `₹${Number(d.open_advance || 0).toFixed(2)}`;

  const ceiling = Number(d.eligible_ceiling !== undefined ? d.eligible_ceiling : d.max_give || 0);
  document.getElementById("advMaxEligibleCeiling").textContent = `₹${ceiling.toFixed(2)}`;

  const inputEl = document.getElementById("advInputAmount");
  const lockedWarning = document.getElementById("advLockedWarning");
  const submitBtn = document.getElementById("btnSubmitAdvanceDisbursal");
  const errorEl = document.getElementById("advInputError");

  if (errorEl) errorEl.style.display = "none";
  if (inputEl) inputEl.value = "";

  if (d.is_locked || ceiling <= 0) {
    if (inputEl) {
      inputEl.disabled = true;
      inputEl.placeholder = "Advance limit reached";
    }
    if (lockedWarning) lockedWarning.style.display = "block";
    if (submitBtn) {
      submitBtn.disabled = true;
      submitBtn.style.opacity = "0.5";
      submitBtn.style.cursor = "not-allowed";
    }
  } else {
    if (inputEl) {
      inputEl.disabled = false;
      inputEl.placeholder = `Max ₹${ceiling.toFixed(2)}`;
    }
    if (lockedWarning) lockedWarning.style.display = "none";
    if (submitBtn) {
      submitBtn.disabled = false;
      submitBtn.style.opacity = "1";
      submitBtn.style.cursor = "pointer";
    }
  }
}

function validateAdvanceInput() {
  if (!_activeAdvDetails) return;
  const ceiling = Number(_activeAdvDetails.eligible_ceiling !== undefined ? _activeAdvDetails.eligible_ceiling : _activeAdvDetails.max_give || 0);
  const inputEl = document.getElementById("advInputAmount");
  const errorEl = document.getElementById("advInputError");
  const submitBtn = document.getElementById("btnSubmitAdvanceDisbursal");
  const val = parseFloat(inputEl?.value || "0");

  if (!inputEl.value || isNaN(val) || val <= 0) {
    if (errorEl) {
      errorEl.textContent = "Please enter an amount greater than ₹0.";
      errorEl.style.display = "block";
    }
    if (submitBtn) submitBtn.disabled = true;
    return;
  }

  if (val > ceiling) {
    if (errorEl) {
      errorEl.textContent = `Amount exceeds eligible limit of ₹${ceiling.toFixed(2)}.`;
      errorEl.style.display = "block";
    }
    if (submitBtn) submitBtn.disabled = true;
    return;
  }

  if (errorEl) errorEl.style.display = "none";
  if (submitBtn) submitBtn.disabled = false;
}
window.validateAdvanceInput = validateAdvanceInput;

function submitAdvanceRequest() {
  if (!_activeAdvSelectedMember || !_activeAdvDetails) return;
  const inputEl = document.getElementById("advInputAmount");
  const amt = parseFloat(inputEl?.value || "0");
  const ceiling = Number(_activeAdvDetails.eligible_ceiling !== undefined ? _activeAdvDetails.eligible_ceiling : _activeAdvDetails.max_give || 0);

  if (!amt || amt <= 0 || amt > ceiling) {
    alert("Please enter a valid advance amount within the member limit.");
    return;
  }

  const aid = localStorage.getItem("author_id");
  const mode = document.getElementById("advChannelSelect")?.value || "CASH";

  const payload = {
    author_id: aid,
    user_id: _activeAdvSelectedMember.user_id,
    amount: amt,
    disbursal_mode: mode,
    notes: `Advance cash request via ${mode}`
  };

  fetch(`${API}/api/admin/issue_advance`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify(payload)
  })
    .then(res => res.json())
    .then(res => {
      if (res.success) {
        goToAdvStep(3);
        const refNo = res.reference_no || `ADV-${new Date().toISOString().slice(0,10).replace(/-/g,"")}-${res.advance_id || Math.floor(100+Math.random()*900)}`;
        document.getElementById("advSuccessRefNumber").textContent = refNo;
        document.getElementById("advSuccessMember").textContent = `${_activeAdvSelectedMember.user_name} (${_activeAdvSelectedMember.user_id})`;
        document.getElementById("advSuccessAmount").textContent = `₹${amt.toFixed(2)}`;

        // Refresh overview metrics & passbook
        loadCenterFinancialOverview();
        loadRecentPayoutActivity();
        if (typeof loadAuthorPassbook === "function") loadAuthorPassbook();
      } else {
        alert(res.error || res.message || "Failed to issue advance cash.");
      }
    })
    .catch(err => {
      console.error("Error issuing advance:", err);
      alert("Error connecting to server to issue advance.");
    });
}
window.submitAdvanceRequest = submitAdvanceRequest;
'''

if "loadCenterFinancialOverview" not in content:
    content += "\n\n" + js_handlers
    open(script_path, "w", encoding="utf-8").write(content)
    print("Appended payout & advance JS handlers successfully!")
else:
    print("JS handlers already present!")
