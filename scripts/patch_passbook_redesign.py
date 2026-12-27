import re

# 1. Update frontend/author.html
with open("frontend/author.html", "r", encoding="utf-8") as f:
    html = f.read()

# Locate section start
start_marker = '<div id="authorPassbookSection" class="section auto-style-93b8ea">'
end_marker = '<!-- TAB: MEMBER REPORT (REPORT FOR EACH MEMBER) -->'

idx_start = html.find(start_marker)
idx_end = html.find(end_marker)

assert idx_start != -1, "start_marker not found in author.html"
assert idx_end != -1, "end_marker not found in author.html"

new_section_body = """          <div id="authorPassbookSection" class="section auto-style-93b8ea">
            
            <!-- MEMBER ACCOUNT & PAYOUT PORTAL — MODERN REDESIGN -->
            <div class="portal-redesign-wrap">
              
              <!-- 1. HEADER ROW: Profile & Quick Settle/Advance Actions -->
              <div class="portal-header-row">
                <div class="portal-member-profile">
                  <div id="authorMemberAvatar" class="portal-member-avatar">M</div>
                  <div class="portal-member-details">
                    <div class="portal-member-name-row">
                      <span id="authorMemberDisplayName" class="portal-member-name">-- Choose Member --</span>
                      <i class="fa-solid fa-chevron-down portal-select-arrow"></i>
                      <select id="authorPassbookSupplierSelect" class="portal-member-select-native" title="Select supplier member" aria-label="Select supplier member" onchange="onPassbookMemberChange()">
                        <option value="">-- Choose Member --</option>
                      </select>
                    </div>
                    <div id="authorMemberSubDetails" class="portal-member-sub">
                      Select a member to load account &amp; banking details
                    </div>
                  </div>
                </div>

                <div class="portal-header-actions-group">
                  <span id="payoutSettlementBadge" class="portal-status-pill status-pending">Pending</span>
                  <button id="btnTogglePayoutSettlement" type="button" class="portal-btn-dark" onclick="toggleCurrentMemberSettlement()">
                    Mark as settled
                  </button>
                  <button type="button" class="portal-btn-outline" onclick="openAuthorDisburseAdvanceModal()" title="Directly disburse cash advance to selected member">
                    + Advance
                  </button>
                  <div class="portal-more-wrap">
                    <button id="btnPortalMoreActions" type="button" class="portal-btn-more" onclick="togglePortalMoreMenu(event)" title="More options">
                      <i class="fa-solid fa-ellipsis"></i>
                    </button>
                    <div id="portalMoreDropdown" class="portal-more-dropdown" style="display: none;">
                      <button type="button" class="portal-more-item" onclick="openAuthorMemberDetailsModal(); hidePortalMoreMenu();">
                        <i class="fa-solid fa-id-card" style="color: #2563eb;"></i> Member Details &amp; KYC
                      </button>
                      <button type="button" class="portal-more-item" onclick="downloadAuthorPassbookPDF(); hidePortalMoreMenu();">
                        <i class="fa-solid fa-file-pdf" style="color: #16a34a;"></i> Download PDF Passbook
                      </button>
                      <button type="button" class="portal-more-item" onclick="switchPortalTab('memberReport'); hidePortalMoreMenu();">
                        <i class="fa-solid fa-print" style="color: #6366f1;"></i> Print Statement
                      </button>
                      <button type="button" class="portal-more-item" onclick="switchPortalTab('overallReport'); hidePortalMoreMenu();">
                        <i class="fa-solid fa-users" style="color: #0284c7;"></i> All Members Report
                      </button>
                    </div>
                  </div>
                </div>
              </div>

              <!-- 2. PERIOD BAR -->
              <div class="portal-period-row">
                <span class="portal-period-lbl">Period</span>
                <div class="portal-date-box">
                  <input type="date" id="authorPassbookFromDate" class="portal-date-input" title="Start date" onchange="loadAuthorPassbook()" />
                </div>
                <span class="portal-period-arrow">&rarr;</span>
                <div class="portal-date-box">
                  <input type="date" id="authorPassbookToDate" class="portal-date-input" title="End date" onchange="loadAuthorPassbook()" />
                </div>
                <button type="button" class="portal-btn-refresh" onclick="loadAuthorPassbook()" title="Reload data">
                  <i class="fa-solid fa-rotate-right"></i>
                </button>
              </div>

              <!-- 3. 4 MODERN FINANCIAL KPI CARDS -->
              <div class="portal-kpi-grid">
                <div class="portal-kpi-card">
                  <div class="portal-kpi-lbl">Opening</div>
                  <div id="authorPbOpeningBal" class="portal-kpi-val">₹0.00</div>
                </div>
                <div class="portal-kpi-card">
                  <div class="portal-kpi-lbl">Milk credits</div>
                  <div id="authorPbTotalCredits" class="portal-kpi-val val-credits">+₹0.00</div>
                </div>
                <div class="portal-kpi-card">
                  <div class="portal-kpi-lbl">Deductions</div>
                  <div id="authorPbTotalDebits" class="portal-kpi-val val-debits">-₹0.00</div>
                </div>
                <div id="portalKpiCardNet" class="portal-kpi-card">
                  <div class="portal-kpi-lbl">Net payable</div>
                  <div id="authorPbClosingBal" class="portal-kpi-val">₹0.00</div>
                  <small id="authorPbClosingSubtitle" style="display:none;"></small>
                </div>
              </div>

              <!-- 4. EQUATION RECONCILIATION STRIP -->
              <div class="portal-equation-strip">
                <div class="portal-eq-box">
                  <span class="portal-eq-lbl">Opening</span>
                  <span id="eqOpeningVal" class="portal-eq-val">₹0.00</span>
                </div>
                <span class="portal-eq-op">+</span>
                <div class="portal-eq-box">
                  <span class="portal-eq-lbl">Milk</span>
                  <span id="eqMilkVal" class="portal-eq-val val-credits">₹0.00</span>
                </div>
                <span class="portal-eq-op">&minus;</span>
                <div class="portal-eq-box">
                  <span class="portal-eq-lbl">Feed</span>
                  <span id="eqFeedVal" class="portal-eq-val val-debits">₹0.00</span>
                </div>
                <span class="portal-eq-op">&minus;</span>
                <div class="portal-eq-box">
                  <span class="portal-eq-lbl">Advance</span>
                  <span id="eqAdvanceVal" class="portal-eq-val val-debits">₹0.00</span>
                </div>
                <span class="portal-eq-op">=</span>
                <div class="portal-eq-box">
                  <span class="portal-eq-lbl">Net</span>
                  <span id="eqNetVal" class="portal-eq-val">₹0.00</span>
                </div>
              </div>

              <!-- 5. MINIMALIST UNDERLINE TABS -->
              <div class="portal-nav-underline">
                <button id="tabBtnPassbookLedger" type="button" class="portal-tab-underline active" onclick="switchPortalTab('ledger')">
                  Ledger
                </button>
                <button id="tabBtnMemberReport" type="button" class="portal-tab-underline" onclick="switchPortalTab('memberReport')">
                  Member report
                </button>
                <button id="tabBtnPaydaySettlement" type="button" class="portal-tab-underline" onclick="switchPortalTab('settlement')">
                  Settlement
                </button>
                <button id="tabBtnMemberRequests" type="button" class="portal-tab-underline" onclick="switchPortalTab('requests')">
                  Requests <span id="authorPortalReqBadge" class="portal-tab-badge-pill">0</span>
                </button>
                <button id="tabBtnOverallReport" type="button" class="portal-tab-underline" onclick="switchPortalTab('overallReport')">
                  All members
                </button>
              </div>

              <!-- 6. TAB 1: PASSBOOK LEDGER TABLE -->
              <div id="portalTabLedger" class="portal-tab-content">
                <div class="portal-table-container">
                  <table class="portal-minimal-table" id="authorPassbookTable">
                    <thead id="authorPassbookThead">
                      <tr>
                        <th style="width: 120px;">Date</th>
                        <th>Description</th>
                        <th style="text-align: right; width: 140px;">Credit</th>
                        <th style="text-align: right; width: 140px;">Debit</th>
                        <th style="text-align: right; width: 150px;">Balance</th>
                        <th style="text-align: center; width: 80px;">Action</th>
                      </tr>
                    </thead>
                    <tbody id="authorPassbookTableBody">
                      <tr>
                        <td colspan="6" class="pb-loading-cell">Select a supplier member to view payout details.</td>
                      </tr>
                    </tbody>
                    <tfoot id="authorPassbookTfoot"></tfoot>
                  </table>
                </div>
              </div>

            </div>
            
            """

html = html[:idx_start] + new_section_body + html[idx_end:]

with open("frontend/author.html", "w", encoding="utf-8") as f:
    f.write(html)
print("Updated frontend/author.html with modern layout")
