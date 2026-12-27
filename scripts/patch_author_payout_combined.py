import re

path = 'frontend/author.html'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Replace authorPassbookSection
start_marker = '<div id="authorPassbookSection" class="section auto-style-93b8ea">'
end_marker = '<div id="disputesSection" class="section auto-style-93b8ea">'

idx_start = content.find(start_marker)
idx_end = content.find(end_marker)

if idx_start == -1 or idx_end == -1:
    print(f"Error: Could not locate markers. idx_start={idx_start}, idx_end={idx_end}")
    exit(1)

new_passbook_section = '''<div id="authorPassbookSection" class="section auto-style-93b8ea">
            <!-- 1. TOP-LEVEL ACTION & NAVIGATION BAR -->
            <div class="payout-top-subnav">
              <div class="payout-subnav-left">
                <button id="tabBtnOverallReport" type="button" class="payout-subnav-tab active" onclick="switchPortalTab('overallReport')">
                  <i class="fa-solid fa-users"></i> All Members Directory &amp; Center Report
                </button>
                <button id="tabBtnPassbookLedger" type="button" class="payout-subnav-tab" onclick="switchPortalTab('ledger')">
                  <i class="fa-solid fa-book"></i> Member Ledger &amp; Payout
                </button>
                <button id="tabBtnPaydaySettlement" type="button" class="payout-subnav-tab" onclick="switchPortalTab('settlement')">
                  <i class="fa-solid fa-calculator"></i> Bank &amp; Settlement Summary
                </button>
              </div>
              <div class="payout-subnav-right">
                <button type="button" class="btn-payout-green" onclick="openAuthorDisburseAdvanceModal()">
                  <i class="fa-solid fa-plus"></i> Record Advance / Loan
                </button>
                <button type="button" class="btn-outline-subnav" style="background: #10b981; color: #ffffff; border-color: #10b981;" onclick="downloadCenterOverallPDF()">
                  <i class="fa-solid fa-file-pdf"></i> Download Center PDF
                </button>
                <button type="button" class="btn-outline-subnav" style="background: #2563eb; color: #ffffff; border-color: #2563eb;" onclick="exportOverallReportCSV()">
                  <i class="fa-solid fa-file-csv"></i> Export Tally / CSV
                </button>
              </div>
            </div>

            <!-- 2. UNIFIED TOP FILTER / MEMBER SELECTOR & BILLING PERIOD -->
            <div class="payout-member-selector-card">
              <div class="payout-member-left">
                <div id="authorMemberAvatar" class="payout-member-avatar">M</div>
                <div class="payout-member-select-box">
                  <select id="authorPassbookSupplierSelect" class="payout-member-dropdown" onchange="onPassbookMemberChange()" title="Select supplier member">
                    <option value="OVERALL">-- All Centre Members (Center Overview) --</option>
                  </select>
                  <span id="authorMemberSubDetails" class="payout-member-caption">Select a member to view their deliveries, deductions, net dues, and process immediate payout.</span>
                </div>
                <span id="payoutSettlementBadge" class="badge-status-pill pending" style="margin-left: 10px;">Pending Settlement</span>
              </div>

              <div class="payout-period-right">
                <span style="font-weight: 600;">Period:</span>
                <div class="payout-period-box">
                  <input type="date" id="payoutOverviewFromDate" onchange="onDateRangeChange()" />
                  <span>to</span>
                  <input type="date" id="payoutOverviewToDate" onchange="onDateRangeChange()" />
                </div>
                <button type="button" class="btn-dir-refresh" onclick="refreshCombinedPayoutView()" title="Refresh Payout Ledger">
                  <i class="fa-solid fa-rotate-right"></i> Refresh
                </button>
              </div>
            </div>

            <!-- 3. SELECTED MEMBER FINANCIAL SNAPSHOT & PAYMENT PANEL (Shown when a member is chosen) -->
            <div id="memberActiveFinancialPanel" style="display: none; margin-bottom: 24px;">
              <!-- 5 KPI Cards for Chosen Member -->
              <div class="member-kpi-5grid">
                <!-- 1. Total Litres -->
                <div class="member-kpi-card kpi-litres">
                  <div class="member-kpi-title"><i class="fa-solid fa-droplet text-primary"></i> Total Milk Litres</div>
                  <div id="memKpiLitres" class="member-kpi-val">0.00 L</div>
                  <div id="memKpiLitresSub" class="member-kpi-sub">0 deliveries in period</div>
                </div>

                <!-- 2. Milk Value -->
                <div class="member-kpi-card kpi-milk">
                  <div class="member-kpi-title"><i class="fa-solid fa-indian-rupee-sign text-success"></i> Milk Value</div>
                  <div id="memKpiMilkVal" class="member-kpi-val text-success">₹0.00</div>
                  <div class="member-kpi-sub">Gross milk earnings</div>
                </div>

                <!-- 3. Feed Deductions -->
                <div class="member-kpi-card kpi-feed">
                  <div class="member-kpi-title"><i class="fa-solid fa-wheat-awn text-danger"></i> Feed Deductions</div>
                  <div id="memKpiFeedVal" class="member-kpi-val text-danger">₹0.00</div>
                  <div class="member-kpi-sub">Cattle feed &amp; mineral mix</div>
                </div>

                <!-- 4. Advances & Loans -->
                <div class="member-kpi-card kpi-advances">
                  <div class="member-kpi-title"><i class="fa-solid fa-coins text-warning"></i> Advances / Loans</div>
                  <div id="memKpiAdvVal" class="member-kpi-val text-warning">₹0.00</div>
                  <div class="member-kpi-sub">Cash advances disbursed</div>
                </div>

                <!-- 5. Net Payable -->
                <div id="memKpiNetCard" class="member-kpi-card kpi-net">
                  <div class="member-kpi-title"><i class="fa-solid fa-scale-balanced text-primary"></i> Net Payable</div>
                  <div id="memKpiNetVal" class="member-kpi-val text-primary">₹0.00</div>
                  <div id="memKpiNetSub" class="member-kpi-sub">Closing net dues</div>
                </div>
              </div>

              <!-- Negative Net Payable Warning Alert Banner -->
              <div id="memRecoveryPendingAlert" class="recovery-pending-alert" style="display: none;">
                <i class="fa-solid fa-triangle-exclamation"></i>
                <div style="flex: 1;">
                  <div><strong>Recovery pending <span id="recoveryPendingAmount">₹0.00</span> (carried forward)</strong></div>
                  <div style="font-size: 0.8rem; font-weight: 500; margin-top: 2px;">
                    Member's feed deductions and cash advance dues exceed earned milk revenue for this period. Payout payment is disabled until balance is cleared.
                  </div>
                </div>
              </div>

              <!-- Combined Payment Panel -->
              <div class="combined-payment-panel">
                <div class="payment-panel-header">
                  <div class="payment-panel-title">
                    <i class="fa-solid fa-credit-card text-primary"></i>
                    <span>Member Payout &amp; Banking Disbursement</span>
                  </div>
                  <div style="font-size: 0.8rem; color: #64748b;">
                    Center Settlement ID: <strong id="inlinePayoutCenterId">AMCU-04</strong>
                  </div>
                </div>

                <div class="payment-form-grid">
                  <!-- Net Amount -->
                  <div class="payment-field-group">
                    <label class="payment-field-label" for="inlinePayAmount">Net Payable Amount (₹) *</label>
                    <input type="number" id="inlinePayAmount" class="reg-input-field" placeholder="0.00" step="0.01" readonly />
                  </div>

                  <!-- Bank Dropdown -->
                  <div class="payment-field-group">
                    <label class="payment-field-label" for="inlinePayBank">Disbursement Bank / Mode *</label>
                    <select id="inlinePayBank" class="reg-input-field" onchange="onPaymentBankChange('inline')">
                      <option value="CASH">Direct Cash (Centre Counter)</option>
                      <option value="State Bank of India" selected>State Bank of India</option>
                      <option value="HDFC Bank">HDFC Bank</option>
                      <option value="ICICI Bank">ICICI Bank</option>
                      <option value="Axis Bank">Axis Bank</option>
                      <option value="Bank of Baroda">Bank of Baroda</option>
                      <option value="Kotak Mahindra Bank">Kotak Mahindra Bank</option>
                      <option value="Punjab National Bank">Punjab National Bank</option>
                      <option value="Canara Bank">Canara Bank</option>
                      <option value="Indian Bank">Indian Bank</option>
                      <option value="Indian Overseas Bank">Indian Overseas Bank</option>
                      <option value="Union Bank of India">Union Bank of India</option>
                      <option value="Tamilnad Mercantile Bank">Tamilnad Mercantile Bank</option>
                    </select>
                  </div>

                  <!-- Account Number -->
                  <div class="payment-field-group">
                    <label class="payment-field-label" for="inlinePayAccountNo">Account Number</label>
                    <input type="text" id="inlinePayAccountNo" class="reg-input-field" placeholder="Bank Account Number" />
                  </div>

                  <!-- IFSC Code -->
                  <div class="payment-field-group">
                    <label class="payment-field-label" for="inlinePayIfsc">IFSC Code</label>
                    <input type="text" id="inlinePayIfsc" class="reg-input-field text-uppercase" placeholder="IFSC Code" />
                  </div>

                  <!-- Payment Date -->
                  <div class="payment-field-group">
                    <label class="payment-field-label" for="inlinePayDate">Disbursement Date *</label>
                    <input type="date" id="inlinePayDate" class="reg-input-field" />
                  </div>

                  <!-- Reference / UTR -->
                  <div class="payment-field-group">
                    <label class="payment-field-label" for="inlinePayReference">Reference / UTR Number</label>
                    <input type="text" id="inlinePayReference" class="reg-input-field" placeholder="e.g. PAY-20261112-9842" />
                  </div>

                  <!-- Paid / Not Paid Toggle -->
                  <div class="payment-field-group">
                    <label class="payment-field-label">Payment Status</label>
                    <div class="payout-status-toggle-wrap">
                      <label class="switch" style="margin: 0;">
                        <input type="checkbox" id="inlinePayStatusToggle" checked onchange="onPaymentStatusToggleChange('inline')" />
                        <span class="slider round"></span>
                      </label>
                      <span id="inlinePayStatusLabel" class="payout-toggle-label status-paid">Paid</span>
                    </div>
                  </div>

                  <!-- Save Payment Button -->
                  <div class="payment-field-group">
                    <label class="payment-field-label">&nbsp;</label>
                    <button type="button" id="btnSavePaymentInline" class="btn-save-payment" onclick="saveMemberPayment('inline')">
                      <i class="fa-solid fa-floppy-disk"></i> Save Payment
                    </button>
                  </div>
                </div>
              </div>

              <!-- Day-Wise Transaction Ledger Table -->
              <div class="member-directory-card" id="authorPassbookLedgerCard">
                <div class="directory-card-header">
                  <div style="display: flex; align-items: center; gap: 8px;">
                    <i class="fa-solid fa-book text-primary"></i>
                    <strong class="dir-title">Detailed Day-Wise Transaction Ledger</strong>
                    <span style="font-size: 0.8rem; color: #64748b; font-weight: 500;">(<span id="ledgerPeriodLabel">Selected Period</span>)</span>
                  </div>
                  <div class="directory-toolbar-right">
                    <button type="button" class="btn-outline-subnav" onclick="onPassbookMemberChange()">
                      <i class="fa-solid fa-rotate-right"></i> Refresh Ledger
                    </button>
                  </div>
                </div>

                <div class="table-wrap">
                  <table class="enterprise-members-table">
                    <thead>
                      <tr>
                        <th style="width: 110px;">DATE</th>
                        <th style="min-width: 200px;">DESCRIPTION / SHIFT</th>
                        <th style="width: 120px;">TYPE</th>
                        <th style="width: 130px; text-align: right;">CREDIT (₹)</th>
                        <th style="width: 130px; text-align: right;">DEBIT (₹)</th>
                        <th style="width: 140px; text-align: right;">BALANCE (₹)</th>
                        <th style="width: 140px; text-align: center;">STATUS / UTR</th>
                      </tr>
                    </thead>
                    <tbody id="memberDaywiseLedgerTbody">
                      <tr><td colspan="7" style="text-align: center; padding: 24px; color: #94a3b8;">Select a member to load transactions.</td></tr>
                    </tbody>
                    <tfoot id="memberDaywiseLedgerTfoot"></tfoot>
                  </table>
                </div>
              </div>
            </div>

            <!-- 4. OVERALL CENTRE REPORT & DIRECTORY -->
            <div id="centerOverallReportSection">
              <!-- Center Header Title -->
              <div class="profiles-page-header" style="margin-bottom: 14px;">
                <div class="profiles-title-group">
                  <div class="profiles-title-icon-box" style="background: #eff6ff; color: #2563eb;">
                    <i class="fa-solid fa-building-columns"></i>
                  </div>
                  <div>
                    <h3 class="profiles-main-title">Center-Wide Overall Payout &amp; Settlement Report</h3>
                    <p class="profiles-sub-text">Comprehensive cycle summary of all registered dairy farmers, intake earnings, feed deductions &amp; net center obligations</p>
                  </div>
                </div>
                <div style="display: flex; gap: 8px;">
                  <button type="button" class="btn-outline-subnav" style="background: #10b981; color: #ffffff; border-color: #10b981;" onclick="downloadCenterOverallPDF()">
                    <i class="fa-solid fa-file-pdf"></i> Download Center PDF
                  </button>
                  <button type="button" class="btn-outline-subnav" style="background: #2563eb; color: #ffffff; border-color: #2563eb;" onclick="exportOverallReportCSV()">
                    <i class="fa-solid fa-file-csv"></i> Export Tally / CSV
                  </button>
                </div>
              </div>

              <!-- 6 Center KPI Cards Grid -->
              <div class="payout-kpi-6grid">
                <!-- KPI 1: TOTAL MEMBERS -->
                <div class="payout-kpi-box kpi-total-members">
                  <div class="payout-kpi-title"><i class="fa-solid fa-users text-primary"></i> TOTAL MEMBERS</div>
                  <div id="ovReportTotalMembers" class="payout-kpi-number text-navy">--</div>
                  <div class="payout-kpi-sub">Registered farmers</div>
                </div>

                <!-- KPI 2: TOTAL MILK VALUE -->
                <div class="payout-kpi-box kpi-milk-credits">
                  <div class="payout-kpi-title"><i class="fa-solid fa-droplet text-success"></i> TOTAL MILK VALUE</div>
                  <div id="ovReportTotalMilk" class="payout-kpi-number text-success">₹0.00</div>
                  <div class="payout-kpi-sub"><span id="overviewTotalLitres">0.00 L</span> delivered</div>
                </div>

                <!-- KPI 3: FEED DEDUCTIONS -->
                <div class="payout-kpi-box kpi-feed-deductions">
                  <div class="payout-kpi-title"><i class="fa-solid fa-wheat-awn text-danger"></i> FEED DEDUCTIONS</div>
                  <div id="ovReportTotalFeed" class="payout-kpi-number text-danger">₹0.00</div>
                  <div class="payout-kpi-sub">Store purchases deducted</div>
                </div>

                <!-- KPI 4: OPEN ADVANCES -->
                <div class="payout-kpi-box kpi-open-advances">
                  <div class="payout-kpi-title"><i class="fa-solid fa-coins text-warning"></i> OPEN ADVANCES</div>
                  <div id="ovReportTotalAdv" class="payout-kpi-number text-warning">₹0.00</div>
                  <div class="payout-kpi-sub">Pending recovery</div>
                </div>

                <!-- KPI 5: NET CENTER PAYABLE -->
                <div class="payout-kpi-box kpi-net-payable">
                  <div class="payout-kpi-title"><i class="fa-solid fa-scale-balanced text-primary"></i> NET CENTER PAYABLE</div>
                  <div id="ovReportNetPayable" class="payout-kpi-number text-primary">₹0.00</div>
                  <div class="payout-kpi-sub">Total cash payout</div>
                </div>

                <!-- KPI 6: SETTLEMENT STATUS -->
                <div class="payout-kpi-box kpi-settled-ratio">
                  <div class="payout-kpi-title"><i class="fa-regular fa-circle-check text-success"></i> SETTLEMENT STATUS</div>
                  <div id="ovReportSettledRatio" class="payout-kpi-number text-success">0 / 0 Settled</div>
                  <div id="ovReportSettledSub" class="payout-kpi-sub">0 Pending settlements</div>
                </div>
              </div>

              <!-- Bank-Wise Payout Breakdown & Paid vs Not Paid Strip -->
              <div class="bank-breakdown-card">
                <div class="bank-breakdown-title">
                  <span><i class="fa-solid fa-building-columns text-primary"></i> Bank-Wise Payout Breakdown &amp; Disbursement Scope</span>
                  <div id="centerPaidVsNotPaidRow">
                    <!-- Populated dynamically: X Paid vs Y Not Paid -->
                  </div>
                </div>
                <div id="centerBankBreakdownContainer" class="bank-breakdown-grid">
                  <!-- Populated dynamically with bank pills (SBI, HDFC, Direct Cash, etc.) -->
                </div>
              </div>

              <!-- Search & Filter Toolbar -->
              <div class="directory-card-header" style="background: #ffffff; padding: 12px 16px; border: 1px solid #e2e8f0; border-radius: 10px; margin-bottom: 14px;">
                <div style="flex: 1; max-width: 450px;">
                  <input type="text" id="ovReportSearch" class="dir-search-input" style="width: 100%;" placeholder="🔍 Search by Member Name, ID, Phone, Bank, Account, or IFSC..." onkeyup="filterOverallReportTable()" />
                </div>
                <div style="display: flex; gap: 10px; align-items: center;">
                  <select id="ovReportStatusFilter" class="dir-status-select" onchange="filterOverallReportTable()">
                    <option value="ALL">All Settlement Statuses</option>
                    <option value="SETTLED">Settled (Paid) Only</option>
                    <option value="PENDING">Pending Settlement</option>
                  </select>
                  <select id="ovReportRouteFilter" class="dir-status-select" onchange="filterOverallReportTable()">
                    <option value="ALL">All Routes (01, 02, 03)</option>
                    <option value="Route 01">Route 01</option>
                    <option value="Route 02">Route 02</option>
                    <option value="Route 03">Route 03</option>
                  </select>
                </div>
              </div>

              <!-- All-Members Directory Table -->
              <div class="member-directory-card">
                <div class="table-wrap">
                  <table class="enterprise-members-table" id="ovReportTable">
                    <thead>
                      <tr>
                        <th style="width: 85px;">ID</th>
                        <th style="min-width: 170px;">FARMER NAME &amp; ROUTE</th>
                        <th style="width: 100px; text-align: right;">TOTAL LITRES</th>
                        <th style="min-width: 180px;">FEED / STORE DETAILS</th>
                        <th style="width: 130px; text-align: right;">FEED DEDUCTION (₹)</th>
                        <th style="width: 140px; text-align: right;">ADVANCES &amp; LOANS (-)</th>
                        <th style="width: 130px; text-align: right;">TOTAL AMOUNT (₹)</th>
                        <th style="min-width: 170px;">PAYMENT METHOD</th>
                        <th style="width: 120px; text-align: center;">PAYMENT STATUS</th>
                        <th style="width: 130px; text-align: center;">ACTION</th>
                      </tr>
                    </thead>
                    <tbody id="ovReportTableBody">
                      <tr>
                        <td colspan="10" style="text-align: center; padding: 28px; color: #94a3b8;">
                          <i class="fa-solid fa-spinner fa-spin"></i> Loading overall payout records...
                        </td>
                      </tr>
                    </tbody>
                    <tfoot id="ovReportTfoot"></tfoot>
                  </table>
                </div>

                <!-- Footer Summary & Pagination -->
                <div class="directory-card-footer">
                  <div class="dir-footer-counts">
                    Showing <span id="ovShownCount">0</span> of <span id="ovTotalCount">0</span> dairy farmers
                  </div>
                </div>
              </div>

              <!-- Fast Keys Footer -->
              <div class="enterprise-hotkeys-footer">
                <div class="hotkeys-list">
                  <strong class="hk-title">FAST KEYS:</strong>
                  <span><kbd>F1</kbd> Member Lookup</span>
                  <span><kbd>F2</kbd> Record Advance</span>
                  <span><kbd>F7</kbd> Filter Date</span>
                  <span><kbd>F9</kbd> Print Settlement Slip</span>
                  <span><kbd>F10</kbd> Close &amp; Settle Shift</span>
                </div>
                <div class="hotkeys-status-right">
                  <span>Terminal: <strong>POS-PAY-01</strong></span>
                  <span>•</span>
                  <span>Center: <strong>AMCU-04</strong></span>
                  <span>•</span>
                  <span><i class="fa-solid fa-circle text-success" style="font-size: 0.6rem;"></i> LIVE CONNECTED</span>
                </div>
              </div>
            </div>

            <!-- 5. SIDE DRAWER FOR VIEW/PAY -->
            <div id="payoutDrawerBackdrop" class="payout-drawer-backdrop" onclick="closePaymentDrawer()"></div>
            <div id="payoutSideDrawer" class="payout-side-drawer">
              <div class="payout-drawer-header">
                <div>
                  <h4 id="drawerMemberTitle" class="payout-drawer-title">Member Payout Settlement</h4>
                  <div id="drawerMemberSub" style="font-size: 0.78rem; color: #64748b; margin-top: 2px;">--</div>
                </div>
                <button type="button" class="payout-drawer-close" onclick="closePaymentDrawer()">&times;</button>
              </div>

              <div class="payout-drawer-body">
                <!-- Period Pill -->
                <div style="background: #f1f5f9; border-radius: 8px; padding: 8px 12px; font-size: 0.8rem; color: #334155; margin-bottom: 14px; display: flex; justify-content: space-between;">
                  <span>Billing Period:</span>
                  <strong id="drawerPeriodLabel">--</strong>
                </div>

                <!-- 4 Quick Snapshot Metrics -->
                <div style="display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; margin-bottom: 16px;">
                  <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 8px 10px;">
                    <div style="font-size: 0.7rem; color: #64748b; font-weight: 700;">DELIVERED MILK</div>
                    <div id="drawerKpiLitres" style="font-size: 1.1rem; font-weight: 800; color: #0f172a;">0.00 L</div>
                  </div>
                  <div style="background: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 8px; padding: 8px 10px;">
                    <div style="font-size: 0.7rem; color: #166534; font-weight: 700;">MILK VALUE</div>
                    <div id="drawerKpiMilk" style="font-size: 1.1rem; font-weight: 800; color: #15803d;">₹0.00</div>
                  </div>
                  <div style="background: #fef2f2; border: 1px solid #fecaca; border-radius: 8px; padding: 8px 10px;">
                    <div style="font-size: 0.7rem; color: #991b1b; font-weight: 700;">FEED DEDUCTIONS</div>
                    <div id="drawerKpiFeed" style="font-size: 1.1rem; font-weight: 800; color: #b91c1c;">₹0.00</div>
                  </div>
                  <div style="background: #fffbeb; border: 1px solid #fde68a; border-radius: 8px; padding: 8px 10px;">
                    <div style="font-size: 0.7rem; color: #92400e; font-weight: 700;">ADVANCES / LOANS</div>
                    <div id="drawerKpiAdv" style="font-size: 1.1rem; font-weight: 800; color: #d97706;">₹0.00</div>
                  </div>
                </div>

                <!-- Net Payable Display -->
                <div style="background: #eff6ff; border: 1.5px solid #bfdbfe; border-radius: 10px; padding: 12px 14px; margin-bottom: 16px; display: flex; justify-content: space-between; align-items: center;">
                  <div>
                    <div style="font-size: 0.72rem; font-weight: 700; color: #1e40af; text-transform: uppercase;">Net Closing Payable</div>
                    <div id="drawerKpiNet" style="font-size: 1.4rem; font-weight: 800; color: #1d4ed8;">₹0.00</div>
                  </div>
                  <a href="javascript:void(0)" onclick="selectMemberAndCloseDrawer(window._drawerActiveUserId)" style="font-size: 0.8rem; font-weight: 600; color: #2563eb; text-decoration: none;">
                    View Full Ledger &rarr;
                  </a>
                </div>

                <!-- Recovery Pending Alert in Drawer -->
                <div id="drawerRecoveryPendingAlert" class="recovery-pending-alert" style="display: none;">
                  <i class="fa-solid fa-triangle-exclamation"></i>
                  <div>
                    <strong>Recovery pending <span id="drawerRecoveryAmtSpan">₹0.00</span></strong>
                    <div style="font-size: 0.75rem; font-weight: 500; margin-top: 2px;">Dues exceed milk value. Payout disbursement is locked.</div>
                  </div>
                </div>

                <!-- Drawer Payment Form -->
                <div style="display: flex; flex-direction: column; gap: 12px;">
                  <div class="payment-field-group">
                    <label class="payment-field-label" for="drawerPayAmount">Disbursement Amount (₹) *</label>
                    <input type="number" id="drawerPayAmount" class="reg-input-field" placeholder="0.00" step="0.01" readonly />
                  </div>

                  <div class="payment-field-group">
                    <label class="payment-field-label" for="drawerPayBank">Bank / Payment Mode *</label>
                    <select id="drawerPayBank" class="reg-input-field" onchange="onPaymentBankChange('drawer')">
                      <option value="CASH">Direct Cash (Centre Counter)</option>
                      <option value="State Bank of India" selected>State Bank of India</option>
                      <option value="HDFC Bank">HDFC Bank</option>
                      <option value="ICICI Bank">ICICI Bank</option>
                      <option value="Axis Bank">Axis Bank</option>
                      <option value="Bank of Baroda">Bank of Baroda</option>
                      <option value="Kotak Mahindra Bank">Kotak Mahindra Bank</option>
                      <option value="Punjab National Bank">Punjab National Bank</option>
                      <option value="Canara Bank">Canara Bank</option>
                      <option value="Indian Bank">Indian Bank</option>
                      <option value="Indian Overseas Bank">Indian Overseas Bank</option>
                      <option value="Union Bank of India">Union Bank of India</option>
                      <option value="Tamilnad Mercantile Bank">Tamilnad Mercantile Bank</option>
                    </select>
                  </div>

                  <div class="payment-field-group">
                    <label class="payment-field-label" for="drawerPayAccountNo">Account Number</label>
                    <input type="text" id="drawerPayAccountNo" class="reg-input-field" placeholder="Bank Account Number" />
                  </div>

                  <div class="payment-field-group">
                    <label class="payment-field-label" for="drawerPayIfsc">IFSC Code</label>
                    <input type="text" id="drawerPayIfsc" class="reg-input-field text-uppercase" placeholder="IFSC Code" />
                  </div>

                  <div class="payment-field-group">
                    <label class="payment-field-label" for="drawerPayDate">Payment Date *</label>
                    <input type="date" id="drawerPayDate" class="reg-input-field" />
                  </div>

                  <div class="payment-field-group">
                    <label class="payment-field-label" for="drawerPayReference">Reference / UTR Number</label>
                    <input type="text" id="drawerPayReference" class="reg-input-field" placeholder="e.g. PAY-20261112-9842" />
                  </div>

                  <div class="payment-field-group">
                    <label class="payment-field-label">Payment Status</label>
                    <div class="payout-status-toggle-wrap">
                      <label class="switch" style="margin: 0;">
                        <input type="checkbox" id="drawerPayStatusToggle" checked onchange="onPaymentStatusToggleChange('drawer')" />
                        <span class="slider round"></span>
                      </label>
                      <span id="drawerPayStatusLabel" class="payout-toggle-label status-paid">Paid</span>
                    </div>
                  </div>

                  <div style="margin-top: 10px;">
                    <button type="button" id="btnSavePaymentDrawer" class="btn-save-payment" style="width: 100%;" onclick="saveMemberPayment('drawer')">
                      <i class="fa-solid fa-floppy-disk"></i> Save Payment
                    </button>
                  </div>
                </div>
              </div>
            </div>
          </div>

          '''

content = content[:idx_start] + new_passbook_section + content[idx_end:]

# 2. Update authorDisburseAdvanceModal
old_modal_start = '<div id="authorDisburseAdvanceModal" class="modal cert-modal-backdrop">'
old_modal_end = '<div id="analyzerProfileModal"'
m_start = content.find(old_modal_start)
m_end = content.find(old_modal_end)

if m_start != -1 and m_end != -1:
    new_adv_modal = '''<div id="authorDisburseAdvanceModal" class="modal cert-modal-backdrop">
              <div class="modal-content erp-card cert-modal-card auto-style-2e5101">
                <span onclick="closeAuthorDisburseAdvanceModal()" class="cert-modal-close">&times;</span>
                <h3 class="cert-modal-heading auto-style-e04aed">
                  <i class="fa-solid fa-hand-holding-dollar auto-style-953f8f"></i> Record Member Advance / Loan
                </h3>
                <p class="cert-modal-description">
                  Disburse an instant cash advance or term loan to this milk producer. The amount will be debited into their digital passbook ledger and tracked under Open Advances.
                </p>

                <!-- Member Picker -->
                <div class="auto-style-53463d">
                  <label for="authorAdvMemberSelect" class="auto-style-42b06a">
                    Select Member / Milk Producer *
                  </label>
                  <select id="authorAdvMemberSelect" class="input-field auto-style-8588e4" onchange="onAdvanceModalMemberChange()">
                    <option value="">-- Choose Member --</option>
                  </select>
                </div>

                <!-- Type Selector (Advance vs Loan) -->
                <div class="auto-style-53463d">
                  <label for="authorAdvType" class="auto-style-42b06a">
                    Disbursement Type *
                  </label>
                  <select id="authorAdvType" class="input-field auto-style-8588e4">
                    <option value="CASH_ADVANCE" selected>Cash Advance (Pre-payment against milk)</option>
                    <option value="LOAN">Cattle / Feed Loan (Term assistance)</option>
                  </select>
                </div>

                <!-- Funding / Payment Mode -->
                <div class="auto-style-53463d">
                  <label for="authorAdvFundingBank" class="auto-style-42b06a">
                    Disbursement / Funding Mode
                  </label>
                  <select id="authorAdvFundingBank" class="input-field auto-style-8588e4">
                    <option value="Direct Cash" selected>Direct Cash (Centre Counter)</option>
                    <option value="State Bank of India">State Bank of India (AMCU Account)</option>
                    <option value="HDFC Bank">HDFC Bank</option>
                    <option value="Bank of Baroda">Bank of Baroda</option>
                    <option value="ICICI Bank">ICICI Bank</option>
                  </select>
                </div>

                <!-- Member & Eligibility Snapshot -->
                <div id="authorAdvEligibilityCard" class="auto-style-91b248">
                  <div class="auto-style-7904c9">
                    <span class="auto-style-e62254">Selected Supplier:</span>
                    <strong id="authorAdvMemberName" class="auto-style-3dc09f">--</strong>
                  </div>
                  <div class="auto-style-7904c9">
                    <span class="auto-style-e62254">15-Day Milk Revenue:</span>
                    <strong id="authorAdv15dEarnings" class="auto-style-3dc09f">₹0.00</strong>
                  </div>
                  <div class="auto-style-7904c9">
                    <span class="auto-style-e62254">Center Advance Cap:</span>
                    <strong id="authorAdvCapPercent" class="auto-style-3dc09f">50%</strong>
                  </div>
                  <div class="auto-style-1aa7b8">
                    <span class="auto-style-500363">Eligible Cap Limit:</span>
                    <strong id="authorAdvMaxEligible" class="auto-style-ecc4e1">₹0.00</strong>
                  </div>
                </div>

                <div class="auto-style-53463d">
                  <label for="authorAdvAmount" class="auto-style-42b06a">
                    Disbursement Amount (₹) *
                  </label>
                  <input type="number" id="authorAdvAmount" class="input-field auto-style-1f8ec3" title="Advance Amount in Rupees" aria-label="Advance Amount in Rupees" placeholder="Enter amount to disburse (e.g. 2000)" min="1" step="0.01" oninput="checkAuthorAdvLimit()" />
                  <div id="authorAdvLimitWarning" class="author-adv-limit-warning"></div>
                </div>

                <div class="auto-style-53463d">
                  <label for="authorAdvDate" class="auto-style-42b06a">
                    Disbursement Date
                  </label>
                  <input type="date" id="authorAdvDate" class="input-field auto-style-8588e4" title="Disbursement Date" aria-label="Disbursement Date" />
                </div>

                <div class="auto-style-5534b3">
                  <label for="authorAdvNote" class="auto-style-42b06a">
                    Disbursement Note / Reason (Optional)
                  </label>
                  <input type="text" id="authorAdvNote" class="input-field auto-style-8588e4" title="Disbursement Note or Reason" aria-label="Disbursement Note or Reason" placeholder="e.g. Cattle feed purchase / emergency assistance" maxlength="255" />
                </div>

                <div class="cert-modal-actions">
                  <button type="button" class="btn-outline" onclick="closeAuthorDisburseAdvanceModal()">Cancel</button>
                  <button type="button" id="btnAuthorSubmitAdvance" class="btn-warning auto-style-263677" onclick="submitAuthorDisburseAdvance()">
                    <i class="fa-solid fa-hand-holding-dollar"></i> Disburse Advance / Loan
                  </button>
                </div>
              </div>
            </div>

          '''
    content = content[:m_start] + new_adv_modal + content[m_end:]

content = content.replace('script.js?v=20261112_01', 'script.js?v=20261112_02')
content = content.replace('style.css?v=20261112_01', 'style.css?v=20261112_02')

with open(path, 'w', encoding='utf-8') as f:
    f.write(content)

print("SUCCESS: Updated author.html with combined screen and advance modal.")
