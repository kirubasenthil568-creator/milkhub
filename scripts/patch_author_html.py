import sys
sys.stdout.reconfigure(encoding='utf-8')

with open('frontend/author.html', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Add payoutSettlementBarOption next to member selector
target_member_select = """                  <div class="passbook-member-select-clean">
                    <i class="fa-solid fa-user" style="color: var(--primary);"></i>
                    <select id="authorPassbookSupplierSelect" title="Select supplier member" aria-label="Select supplier member" onchange="onPassbookMemberChange()">
                      <option value="">-- Choose Member --</option>
                    </select>
                  </div>"""

replacement_member_select = """                  <div class="passbook-member-select-clean">
                    <i class="fa-solid fa-user" style="color: var(--primary);"></i>
                    <select id="authorPassbookSupplierSelect" title="Select supplier member" aria-label="Select supplier member" onchange="onPassbookMemberChange()">
                      <option value="">-- Choose Member --</option>
                    </select>
                  </div>
                  <!-- Payment Settled Option (Visible when member is selected) -->
                  <div id="payoutSettlementBarOption" style="display: none; align-items: center; gap: 8px;">
                    <span id="payoutSettlementBadge" class="badge" style="font-size: 0.8rem; font-weight: 700; padding: 5px 12px; border-radius: 6px; display: inline-flex; align-items: center; gap: 6px; background: #fef3c7; color: #b45309; border: 1px solid #fde68a;">
                      <i class="fa-solid fa-clock"></i> Payment: Not Settled
                    </span>
                    <button id="btnTogglePayoutSettlement" type="button" class="btn-outline" onclick="toggleCurrentMemberSettlement()" style="height: 38px; border-radius: 8px; font-size: 0.82rem; font-weight: 600; padding: 0 12px; display: inline-flex; align-items: center; gap: 6px; border-color: #cbd5e1; background: #ffffff;">
                      <i class="fa-solid fa-circle-check" style="color: #10b981;"></i> Mark as Settled
                    </button>
                  </div>"""

# 2. Add payoutStatusBanner inside portalTabLedger
target_tab_ledger = """            <!-- TAB 1: PASSBOOK LEDGER (RUNNING-BALANCE TABLE) -->
            <div id="portalTabLedger" class="portal-tab-content">
              <div class="pb-table-card">"""

replacement_tab_ledger = """            <!-- TAB 1: PASSBOOK LEDGER (RUNNING-BALANCE TABLE) -->
            <div id="portalTabLedger" class="portal-tab-content">
              <!-- Payment Settled or Not Status Banner for Selected Member -->
              <div id="payoutStatusBanner" style="display: none; margin-bottom: 14px; padding: 12px 18px; border-radius: 8px; background: #ffffff; border: 1px solid #e2e8f0; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; box-shadow: 0 1px 3px rgba(0,0,0,0.03);">
                <div style="display: flex; align-items: center; gap: 10px; flex-wrap: wrap;">
                  <span style="font-size: 0.88rem; font-weight: 700; color: #334155;"><i class="fa-solid fa-file-invoice-dollar" style="color: #0284c7; margin-right: 4px;"></i> Payment Settlement Status:</span>
                  <span id="payoutStatusBannerBadge" class="badge" style="font-size: 0.84rem; font-weight: 700; padding: 4px 12px; border-radius: 6px; background: #fef3c7; color: #b45309; border: 1px solid #fde68a; display: inline-flex; align-items: center; gap: 5px;">
                    <i class="fa-solid fa-clock"></i> Not Settled (Pending)
                  </span>
                  <span id="payoutStatusSubText" style="font-size: 0.82rem; color: #64748b;">(Milk records pending payout)</span>
                </div>
                <div style="display: flex; gap: 10px; align-items: center;">
                  <label for="payoutStatusSelect" style="font-size: 0.82rem; font-weight: 700; color: #475569;">Settlement Option:</label>
                  <select id="payoutStatusSelect" onchange="onPayoutStatusSelectChange(this.value)" style="height: 36px; padding: 4px 12px; border-radius: 6px; border: 1px solid #cbd5e1; font-size: 0.84rem; background: #fff; font-weight: 600; cursor: pointer;">
                    <option value="NOT_SETTLED">⏳ Not Settled (Pending)</option>
                    <option value="SETTLED">✓ Settled (Paid)</option>
                  </select>
                  <button type="button" id="btnSettleInBanner" onclick="toggleCurrentMemberSettlement()" class="btn-success" style="height: 36px; padding: 0 14px; font-size: 0.82rem; border-radius: 6px; display: inline-flex; align-items: center; gap: 6px;">
                    <i class="fa-solid fa-check"></i> Settle Payment
                  </button>
                </div>
              </div>

              <div class="pb-table-card">"""

# 3. Add Settlement Status card to Overall Report KPI cards
target_ov_kpis = """                <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 14px; box-shadow: 0 1px 3px rgba(0,0,0,0.03); border-left: 3px solid #2563eb;">
                  <div style="font-size: 0.75rem; font-weight: 700; color: #64748b; text-transform: uppercase;"><i class="fa-solid fa-scale-balanced" style="color: #2563eb;"></i> Net Payable Balance</div>
                  <div id="ovReportNetPayable" style="font-size: 1.45rem; font-weight: 800; color: #1d4ed8; margin-top: 4px;">₹0.00</div>
                  <small style="color: #1e40af;">Total cash payout</small>
                </div>
              </div>"""

replacement_ov_kpis = """                <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 14px; box-shadow: 0 1px 3px rgba(0,0,0,0.03); border-left: 3px solid #2563eb;">
                  <div style="font-size: 0.75rem; font-weight: 700; color: #64748b; text-transform: uppercase;"><i class="fa-solid fa-scale-balanced" style="color: #2563eb;"></i> Net Payable Balance</div>
                  <div id="ovReportNetPayable" style="font-size: 1.45rem; font-weight: 800; color: #1d4ed8; margin-top: 4px;">₹0.00</div>
                  <small style="color: #1e40af;">Total cash payout</small>
                </div>
                <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 14px; box-shadow: 0 1px 3px rgba(0,0,0,0.03); border-left: 3px solid #10b981;">
                  <div style="font-size: 0.75rem; font-weight: 700; color: #64748b; text-transform: uppercase;"><i class="fa-solid fa-check-double" style="color: #10b981;"></i> Settlement Status</div>
                  <div id="ovReportSettledRatio" style="font-size: 1.35rem; font-weight: 800; color: #15803d; margin-top: 4px;">0 / 0 Settled</div>
                  <small id="ovReportSettledSub" style="color: #64748b;">Payment tracking</small>
                </div>
              </div>"""

# 4. Add SETTLED and NOT_SETTLED to ovReportFilterSelect
target_ov_filter = """                <select id="ovReportFilterSelect" onchange="filterOverallReportTable()" style="height: 38px; padding: 0 12px; border: 1px solid #cbd5e1; border-radius: 8px; font-size: 0.88rem; background: #fff; outline: none;" title="Filter overall members">
                  <option value="ALL">All Members</option>
                  <option value="PAYABLE">Net Payable (> ₹0)</option>
                  <option value="ADVANCE">With Open Advance</option>
                  <option value="NO_BANK">Missing Bank Details</option>
                </select>"""

replacement_ov_filter = """                <select id="ovReportFilterSelect" onchange="filterOverallReportTable()" style="height: 38px; padding: 0 12px; border: 1px solid #cbd5e1; border-radius: 8px; font-size: 0.88rem; background: #fff; outline: none;" title="Filter overall members">
                  <option value="ALL">All Members</option>
                  <option value="SETTLED">✓ Payment Settled</option>
                  <option value="NOT_SETTLED">⏳ Payment Not Settled</option>
                  <option value="PAYABLE">Net Payable (> ₹0)</option>
                  <option value="ADVANCE">With Open Advance</option>
                  <option value="NO_BANK">Missing Bank Details</option>
                </select>"""

# 5. Add Payment Status to ovReportThead
target_ov_thead = """                  <thead id="ovReportThead">
                    <tr class="pb-th-row">
                      <th class="pb-th" style="width: 80px;">ID</th>
                      <th class="pb-th" style="min-width: 140px;">Name</th>
                      <th class="pb-th" style="text-align: right; width: 110px;">Total Litres</th>
                      <th class="pb-th" style="min-width: 140px;">Feed Details</th>
                      <th class="pb-th-debit" style="text-align: right; width: 130px;">Feed Deduction (₹)</th>
                      <th class="pb-th-debit" style="text-align: right; width: 150px;">Advances &amp; Payouts (-)</th>
                      <th class="pb-th-balance" style="text-align: right; width: 130px;">Total Amount (₹)</th>
                      <th class="pb-th" style="text-align: center; width: 90px;">Action</th>
                    </tr>
                  </thead>
                  <tbody id="ovReportTableBody">
                    <tr><td colspan="8" class="pb-loading-cell"><i class="fa-solid fa-spinner fa-spin"></i> Loading overall member records...</td></tr>
                  </tbody>"""

replacement_ov_thead = """                  <thead id="ovReportThead">
                    <tr class="pb-th-row">
                      <th class="pb-th" style="width: 80px;">ID</th>
                      <th class="pb-th" style="min-width: 140px;">Name</th>
                      <th class="pb-th" style="text-align: right; width: 110px;">Total Litres</th>
                      <th class="pb-th" style="min-width: 140px;">Feed Details</th>
                      <th class="pb-th-debit" style="text-align: right; width: 130px;">Feed Deduction (₹)</th>
                      <th class="pb-th-debit" style="text-align: right; width: 150px;">Advances &amp; Payouts (-)</th>
                      <th class="pb-th-balance" style="text-align: right; width: 130px;">Total Amount (₹)</th>
                      <th class="pb-th" style="text-align: center; width: 140px;">Payment Status</th>
                      <th class="pb-th" style="text-align: center; width: 90px;">Action</th>
                    </tr>
                  </thead>
                  <tbody id="ovReportTableBody">
                    <tr><td colspan="9" class="pb-loading-cell"><i class="fa-solid fa-spinner fa-spin"></i> Loading overall member records...</td></tr>
                  </tbody>"""

replacements = [
    (target_member_select, replacement_member_select, "member select bar option"),
    (target_tab_ledger, replacement_tab_ledger, "tab ledger status banner"),
    (target_ov_kpis, replacement_ov_kpis, "overall report settlement KPI card"),
    (target_ov_filter, replacement_ov_filter, "overall report filter options"),
    (target_ov_thead, replacement_ov_thead, "overall report table headers (9 cols)")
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
    with open('frontend/author.html', 'w', encoding='utf-8') as f:
        f.write(content)
    print("All frontend/author.html replacements succeeded!")
else:
    print("Aborting author.html write due to failures.")
