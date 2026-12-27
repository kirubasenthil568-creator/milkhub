import sys
sys.stdout.reconfigure(encoding='utf-8')

with open('frontend/script.js', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update loadAuthorPassbook to handle payout settlement status
target_passbook_reset = """    // Reset Record Payout Form
    const badge = document.getElementById("recordPayoutMemberBadge");
    if (badge) badge.innerText = "No Member Selected";
    const payoutAmt = document.getElementById("recordPayoutAmount");
    if (payoutAmt) payoutAmt.value = "";
    return;"""

replacement_passbook_reset = """    // Reset Record Payout Form & Settlement Option
    const badge = document.getElementById("recordPayoutMemberBadge");
    if (badge) badge.innerText = "No Member Selected";
    const payoutAmt = document.getElementById("recordPayoutAmount");
    if (payoutAmt) payoutAmt.value = "";
    const pBar = document.getElementById("payoutSettlementBarOption");
    if (pBar) pBar.style.display = "none";
    const pBanner = document.getElementById("payoutStatusBanner");
    if (pBanner) pBanner.style.display = "none";
    return;"""

target_passbook_success = """      const recBadge = document.getElementById("recordPayoutMemberBadge");
      const selectedText = select.options[select.selectedIndex] ? select.options[select.selectedIndex].text : userId;
      if (recBadge) {
        recBadge.innerText = `Member: ${selectedText}`;
      }"""

functions_to_add = """

/* ============================================================
   MEMBER PAYOUT SETTLEMENT (SETTLED / NOT SETTLED)
============================================================ */
let _currentMemberSettled = false;

function toggleCurrentMemberSettlement() {
  const sel = document.getElementById("authorPassbookSupplierSelect");
  const userId = sel ? sel.value.trim() : "";
  if (!userId || userId === "OVERALL") {
    alert("Please select a specific individual member from the dropdown first.");
    if (sel) sel.focus();
    return;
  }
  const targetStatus = _currentMemberSettled ? "NOT_SETTLED" : "SETTLED";
  setMemberSettlementStatus(userId, targetStatus);
}

function onPayoutStatusSelectChange(val) {
  const sel = document.getElementById("authorPassbookSupplierSelect");
  const userId = sel ? sel.value.trim() : "";
  if (!userId || userId === "OVERALL") {
    alert("Please select a specific individual member from the dropdown first.");
    if (sel) sel.focus();
    return;
  }
  setMemberSettlementStatus(userId, val);
}

function quickToggleSettlement(userId, targetSettled) {
  if (!userId) return;
  const targetStatus = targetSettled ? "SETTLED" : "NOT_SETTLED";
  setMemberSettlementStatus(userId, targetStatus);
}

function setMemberSettlementStatus(userId, status) {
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
}
"""

replacement_passbook_success = """      const recBadge = document.getElementById("recordPayoutMemberBadge");
      const selectedText = select.options[select.selectedIndex] ? select.options[select.selectedIndex].text : userId;
      if (recBadge) {
        recBadge.innerText = `Member: ${selectedText}`;
      }

      // Update Settlement Option in Payout Page
      _currentMemberSettled = Boolean(data.is_settled || data.payment_status === "SETTLED");
      const pBar = document.getElementById("payoutSettlementBarOption");
      const pBanner = document.getElementById("payoutStatusBanner");
      const pBadge = document.getElementById("payoutSettlementBadge");
      const pBtn = document.getElementById("btnTogglePayoutSettlement");
      const pBannerBadge = document.getElementById("payoutStatusBannerBadge");
      const pSub = document.getElementById("payoutStatusSubText");
      const pSelect = document.getElementById("payoutStatusSelect");
      const pBannerBtn = document.getElementById("btnSettleInBanner");

      if (userId && userId !== "OVERALL") {
        if (pBar) pBar.style.display = "inline-flex";
        if (pBanner) pBanner.style.display = "flex";

        if (_currentMemberSettled) {
          if (pBadge) {
            pBadge.innerHTML = `<i class=\"fa-solid fa-circle-check\"></i> Payment: Settled`;
            pBadge.style.background = "#dcfce7";
            pBadge.style.color = "#15803d";
            pBadge.style.borderColor = "#bbf7d0";
          }
          if (pBtn) {
            pBtn.innerHTML = `<i class=\"fa-solid fa-rotate-left\"></i> Mark as Not Settled`;
            pBtn.className = "btn-outline";
            pBtn.title = "Reopen payment settlement for this period";
          }
          if (pBannerBadge) {
            pBannerBadge.innerHTML = `<i class=\"fa-solid fa-circle-check\"></i> Settled (Paid)`;
            pBannerBadge.style.background = "#dcfce7";
            pBannerBadge.style.color = "#15803d";
            pBannerBadge.style.borderColor = "#bbf7d0";
          }
          if (pSub) pSub.innerText = "All milk collection records in this period have been settled.";
          if (pSelect) pSelect.value = "SETTLED";
          if (pBannerBtn) {
            pBannerBtn.innerHTML = `<i class=\"fa-solid fa-rotate-left\"></i> Reopen Payment`;
            pBannerBtn.className = "btn-outline";
          }
        } else {
          if (pBadge) {
            pBadge.innerHTML = `<i class=\"fa-solid fa-clock\"></i> Payment: Not Settled`;
            pBadge.style.background = "#fef3c7";
            pBadge.style.color = "#b45309";
            pBadge.style.borderColor = "#fde68a";
          }
          if (pBtn) {
            pBtn.innerHTML = `<i class=\"fa-solid fa-circle-check\" style=\"color: #10b981;\"></i> Mark as Settled`;
            pBtn.className = "btn-outline";
            pBtn.title = "Mark member payment as settled";
          }
          if (pBannerBadge) {
            pBannerBadge.innerHTML = `<i class=\"fa-solid fa-clock\"></i> Not Settled (Pending)`;
            pBannerBadge.style.background = "#fef3c7";
            pBannerBadge.style.color = "#b45309";
            pBannerBadge.style.borderColor = "#fde68a";
          }
          if (pSub) pSub.innerText = `Net balance payable for selected date range (Cash to hand over: ₹${cashHandover.toFixed(2)})`;
          if (pSelect) pSelect.value = "NOT_SETTLED";
          if (pBannerBtn) {
            pBannerBtn.innerHTML = `<i class=\"fa-solid fa-check\"></i> Settle Payment`;
            pBannerBtn.className = "btn-success";
          }
        }
      } else {
        if (pBar) pBar.style.display = "none";
        if (pBanner) pBanner.style.display = "none";
      }""" + functions_to_add

# 2. Update loadAuthorOverallReport to calculate settled/pending counts
target_ov_load = """      if (mCountEl) mCountEl.innerText = totalMembers;
      if (milkEl) milkEl.innerText = `₹${totalMilk.toFixed(2)}`;
      if (feedEl) feedEl.innerText = `₹${totalFeed.toFixed(2)}`;
      if (advEl) advEl.innerText = `₹${totalAdvPay.toFixed(2)}`;
      if (netEl) {
        netEl.innerText = `₹${totalNet.toFixed(2)}`;
        netEl.style.color = totalNet >= 0 ? "#1d4ed8" : "#dc2626";
      }

      renderOverallReportTable(_overallReportCache);"""

replacement_ov_load = """      let settledCount = 0;
      let pendingCount = 0;
      data.overall_members.forEach(m => {
        if (m.is_settled || m.payment_status === "SETTLED") {
          settledCount++;
        } else {
          pendingCount++;
        }
      });

      const setRatioEl = document.getElementById("ovReportSettledRatio");
      const setSubEl = document.getElementById("ovReportSettledSub");

      if (mCountEl) mCountEl.innerText = totalMembers;
      if (milkEl) milkEl.innerText = `₹${totalMilk.toFixed(2)}`;
      if (feedEl) feedEl.innerText = `₹${totalFeed.toFixed(2)}`;
      if (advEl) advEl.innerText = `₹${totalAdvPay.toFixed(2)}`;
      if (netEl) {
        netEl.innerText = `₹${totalNet.toFixed(2)}`;
        netEl.style.color = totalNet >= 0 ? "#1d4ed8" : "#dc2626";
      }
      if (setRatioEl) setRatioEl.innerText = `${settledCount} / ${totalMembers} Settled`;
      if (setSubEl) setSubEl.innerText = `${pendingCount} Pending settlement`;

      renderOverallReportTable(_overallReportCache);"""

# 3. Update renderOverallReportTable to render the Payment Status column
target_ov_render = """    const balColor = totAmt >= 0 ? "#15803d" : "#dc2626";

    html += `
      <tr style="${rowBg} border-bottom:1px solid #f1f5f9;">
        <td style="padding:10px 14px; font-weight:700;"><span class="badge" style="background:#e0f2fe; color:#0369a1; font-weight:700; font-size:0.8rem; padding:3px 8px; border-radius:4px; border:1px solid #bae6fd;">#${safeText(m.id || m.user_id)}</span></td>
        <td style="padding:10px 14px; font-weight:600; color:#1e293b;">${safeText(m.name || m.user_name)}</td>
        <td style="padding:10px 14px; text-align:right; font-weight:700; color:#0284c7;">${ltr.toFixed(2)} L</td>
        <td style="padding:10px 14px; color:#475569; font-size:0.85rem;">${safeText(m.feed_details || '-')}</td>
        <td style="padding:10px 14px; text-align:right; font-weight:600; color:${feedAmt > 0 ? '#b91c1c' : '#94a3b8'};">₹${feedAmt.toFixed(2)}</td>
        <td style="padding:10px 14px; text-align:right; font-weight:600; color:${advPayAmt > 0 ? '#d97706' : '#94a3b8'};">₹${advPayAmt.toFixed(2)}</td>
        <td style="padding:10px 14px; text-align:right; font-weight:700; color:${balColor};">₹${totAmt.toFixed(2)}</td>
        <td style="padding:10px 14px; text-align:center;">
          <button type="button" onclick="viewMemberInPassbook('${safeText(m.id || m.user_id)}')" style="background:#2563eb; color:#ffffff; border:none; padding:5px 10px; border-radius:6px; cursor:pointer; font-size:0.76rem; font-weight:600; display:inline-flex; align-items:center; gap:4px;" title="View passbook ledger for this member">
            <i class="fa-solid fa-address-book"></i> View
          </button>
        </td>
      </tr>
    `;
  });
  tbody.innerHTML = html;

  if (tfoot) {
    tfoot.innerHTML = `
      <tr style="background:#f8fafc; font-weight:800; border-top:2px solid #cbd5e1;">
        <td style="padding:12px 14px;" colspan="2">Center Total (${members.length} Members)</td>
        <td style="padding:12px 14px; text-align:right; color:#0284c7; font-weight:800;">${grandLitres.toFixed(2)} L</td>
        <td style="padding:12px 14px; color:#64748b;">-</td>
        <td style="padding:12px 14px; text-align:right; color:#b91c1c; font-weight:800;">₹${grandFeed.toFixed(2)}</td>
        <td style="padding:12px 14px; text-align:right; color:#d97706; font-weight:800;">₹${grandAdvPay.toFixed(2)}</td>
        <td style="padding:12px 14px; text-align:right; color:${grandTotal >= 0 ? '#15803d' : '#dc2626'}; font-weight:800; font-size:1.05rem;">₹${grandTotal.toFixed(2)}</td>
        <td></td>
      </tr>
    `;
  }"""

replacement_ov_render = """    const balColor = totAmt >= 0 ? "#15803d" : "#dc2626";
    const isSettled = Boolean(m.is_settled || m.payment_status === "SETTLED");
    const statusBadge = isSettled
      ? `<button type="button" onclick="quickToggleSettlement('${safeText(m.id || m.user_id)}', false)" class="badge" style="background:#dcfce7; color:#15803d; font-weight:700; font-size:0.78rem; padding:4px 10px; border-radius:6px; border:1px solid #bbf7d0; cursor:pointer; display:inline-flex; align-items:center; gap:5px;" title="Payment is Settled. Click to mark as Not Settled."><i class=\"fa-solid fa-circle-check\"></i> Settled</button>`
      : `<button type="button" onclick="quickToggleSettlement('${safeText(m.id || m.user_id)}', true)" class="badge" style="background:#fef3c7; color:#b45309; font-weight:700; font-size:0.78rem; padding:4px 10px; border-radius:6px; border:1px solid #fde68a; cursor:pointer; display:inline-flex; align-items:center; gap:5px;" title="Payment is Pending. Click to mark as Settled."><i class=\"fa-solid fa-clock\"></i> Not Settled</button>`;

    html += `
      <tr style="${rowBg} border-bottom:1px solid #f1f5f9;">
        <td style="padding:10px 14px; font-weight:700;"><span class="badge" style="background:#e0f2fe; color:#0369a1; font-weight:700; font-size:0.8rem; padding:3px 8px; border-radius:4px; border:1px solid #bae6fd;">#${safeText(m.id || m.user_id)}</span></td>
        <td style="padding:10px 14px; font-weight:600; color:#1e293b;">${safeText(m.name || m.user_name)}</td>
        <td style="padding:10px 14px; text-align:right; font-weight:700; color:#0284c7;">${ltr.toFixed(2)} L</td>
        <td style="padding:10px 14px; color:#475569; font-size:0.85rem;">${safeText(m.feed_details || '-')}</td>
        <td style="padding:10px 14px; text-align:right; font-weight:600; color:${feedAmt > 0 ? '#b91c1c' : '#94a3b8'};">₹${feedAmt.toFixed(2)}</td>
        <td style="padding:10px 14px; text-align:right; font-weight:600; color:${advPayAmt > 0 ? '#d97706' : '#94a3b8'};">₹${advPayAmt.toFixed(2)}</td>
        <td style="padding:10px 14px; text-align:right; font-weight:700; color:${balColor};">₹${totAmt.toFixed(2)}</td>
        <td style="padding:10px 14px; text-align:center;">${statusBadge}</td>
        <td style="padding:10px 14px; text-align:center;">
          <button type="button" onclick="viewMemberInPassbook('${safeText(m.id || m.user_id)}')" style="background:#2563eb; color:#ffffff; border:none; padding:5px 10px; border-radius:6px; cursor:pointer; font-size:0.76rem; font-weight:600; display:inline-flex; align-items:center; gap:4px;" title="View passbook ledger for this member">
            <i class="fa-solid fa-address-book"></i> View
          </button>
        </td>
      </tr>
    `;
  });
  tbody.innerHTML = html;

  if (tfoot) {
    tfoot.innerHTML = `
      <tr style="background:#f8fafc; font-weight:800; border-top:2px solid #cbd5e1;">
        <td style="padding:12px 14px;" colspan="2">Center Total (${members.length} Members)</td>
        <td style="padding:12px 14px; text-align:right; color:#0284c7; font-weight:800;">${grandLitres.toFixed(2)} L</td>
        <td style="padding:12px 14px; color:#64748b;">-</td>
        <td style="padding:12px 14px; text-align:right; color:#b91c1c; font-weight:800;">₹${grandFeed.toFixed(2)}</td>
        <td style="padding:12px 14px; text-align:right; color:#d97706; font-weight:800;">₹${grandAdvPay.toFixed(2)}</td>
        <td style="padding:12px 14px; text-align:right; color:${grandTotal >= 0 ? '#15803d' : '#dc2626'}; font-weight:800; font-size:1.05rem;">₹${grandTotal.toFixed(2)}</td>
        <td style="padding:12px 14px; text-align:center; color:#64748b;">—</td>
        <td></td>
      </tr>
    `;
  }"""

# 4. Update filterOverallReportTable to support SETTLED and NOT_SETTLED
target_ov_filter_fn = """    if (filterVal === "PAYABLE") return tot > 0;
    if (filterVal === "ADVANCE") return adv > 0;
    if (filterVal === "NO_BANK") return !m.bank_name || m.bank_name === "Not Configured" || m.bank_name === "-" || m.bank_account_no === "--";

    return true;"""

replacement_ov_filter_fn = """    if (filterVal === "SETTLED") return Boolean(m.is_settled || m.payment_status === "SETTLED");
    if (filterVal === "NOT_SETTLED") return !Boolean(m.is_settled || m.payment_status === "SETTLED");
    if (filterVal === "PAYABLE") return tot > 0;
    if (filterVal === "ADVANCE") return adv > 0;
    if (filterVal === "NO_BANK") return !m.bank_name || m.bank_name === "Not Configured" || m.bank_name === "-" || m.bank_account_no === "--";

    return true;"""

# 5. Update exportOverallReportCSV to include Payment Status
target_ov_csv = """  let csv = "ID,Name,Total Litres,Feed Details,Feed Deduction (INR),Advances and Payouts (INR),Total Amount (INR)\\n";
  _overallReportCache.forEach(m => {
    const id = `"${(m.id || m.user_id || '').toString().replace(/"/g, '""')}"`;
    const name = `"${(m.name || m.user_name || '').toString().replace(/"/g, '""')}"`;
    const ltr = Number(m.total_litres || 0).toFixed(2);
    const fdesc = `"${(m.feed_details || '-').toString().replace(/"/g, '""')}"`;
    const fded = Number(m.feed_deduction || 0).toFixed(2);
    const advpay = Number(m.advances_and_payouts || 0).toFixed(2);
    const tot = Number(m.total_amount !== undefined ? m.total_amount : m.net_balance || 0).toFixed(2);
    csv += `${id},${name},${ltr},${fdesc},${fded},${advpay},${tot}\\n`;
  });"""

replacement_ov_csv = """  let csv = "ID,Name,Total Litres,Feed Details,Feed Deduction (INR),Advances and Payouts (INR),Total Amount (INR),Payment Status\\n";
  _overallReportCache.forEach(m => {
    const id = `"${(m.id || m.user_id || '').toString().replace(/"/g, '""')}"`;
    const name = `"${(m.name || m.user_name || '').toString().replace(/"/g, '""')}"`;
    const ltr = Number(m.total_litres || 0).toFixed(2);
    const fdesc = `"${(m.feed_details || '-').toString().replace(/"/g, '""')}"`;
    const fded = Number(m.feed_deduction || 0).toFixed(2);
    const advpay = Number(m.advances_and_payouts || 0).toFixed(2);
    const tot = Number(m.total_amount !== undefined ? m.total_amount : m.net_balance || 0).toFixed(2);
    const status = (m.is_settled || m.payment_status === "SETTLED") ? "Settled" : "Not Settled";
    csv += `${id},${name},${ltr},${fdesc},${fded},${advpay},${tot},"${status}"\\n`;
  });"""

replacements = [
    (target_passbook_reset, replacement_passbook_reset, "passbook reset with settlement UI elements"),
    (target_passbook_success, replacement_passbook_success, "passbook success with settlement UI update and helper functions"),
    (target_ov_load, replacement_ov_load, "overall report settlement counters"),
    (target_ov_render, replacement_ov_render, "overall report table with 9 columns and payment status badge"),
    (target_ov_filter_fn, replacement_ov_filter_fn, "overall report filter by SETTLED / NOT_SETTLED"),
    (target_ov_csv, replacement_ov_csv, "overall report CSV with Payment Status column")
]

all_ok = True
for target, replacement, desc in replacements:
    if target in content:
        content = content.replace(target, replacement, 1)
        print(f"[OK] Replaced {desc} (LF)")
    elif target.replace("\n", "\r\n") in content:
        content = content.replace(target.replace("\n", "\r\n"), replacement.replace("\n", "\r\n"), 1)
        print(f"[OK] Replaced {desc} (CRLF)")
    else:
        print(f"[FAIL] Could not find target for {desc}")
        all_ok = False

if all_ok:
    with open('frontend/script.js', 'w', encoding='utf-8') as f:
        f.write(content)
    print("All frontend/script.js replacements succeeded!")
else:
    print("Aborting script.js write due to failures.")
