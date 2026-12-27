import re

with open('frontend/author.html', 'r', encoding='utf-8') as f:
    content = f.read()

passbook_regex = r'<div id="authorPassbookSection" class="section[^"]*">[\s\S]*?(?=\n\s*<div id="disputesSection")'

new_passbook_html = """<div id="authorPassbookSection" class="section auto-style-93b8ea">
            <!-- 1. TOP-LEVEL SUBNAV BAR (Matching member payment.png) -->
            <div class="payout-top-subnav">
              <div class="payout-subnav-left">
                <button id="tabBtnPassbookLedger" type="button" class="payout-subnav-tab" onclick="switchPortalTab('ledger')">
                  <i class="fa-solid fa-book"></i> Ledger
                </button>
                <button id="tabBtnMemberReport" type="button" class="payout-subnav-tab" onclick="switchPortalTab('memberReport')">
                  <i class="fa-solid fa-file-invoice"></i> Member Report
                </button>
                <button id="tabBtnPaydaySettlement" type="button" class="payout-subnav-tab" onclick="switchPortalTab('settlement')">
                  <i class="fa-solid fa-calculator"></i> Settlement &amp; Billing
                </button>
                <button id="tabBtnMemberRequests" type="button" class="payout-subnav-tab" onclick="switchPortalTab('requests')">
                  <i class="fa-solid fa-hand-holding-dollar"></i> Loan &amp; Advance Requests <span id="authorPortalReqBadge" class="subnav-count-badge amber-badge">0</span>
                </button>
                <button id="tabBtnOverallReport" type="button" class="payout-subnav-tab active" onclick="switchPortalTab('overallReport')">
                  <i class="fa-solid fa-users"></i> All Members Directory (Active)
                </button>
              </div>
              <div class="payout-subnav-right">
                <button type="button" class="btn-payout-green" onclick="openAuthorDisburseAdvanceModal()">
                  <i class="fa-solid fa-plus"></i> Record Advance / Loan
                </button>
                <button type="button" class="btn-payout-navy" onclick="toggleCurrentMemberSettlement()">
                  <i class="fa-solid fa-check"></i> Mark Batch as Settled
                </button>
                <div class="portal-more-wrap">
                  <button id="btnPortalMoreActions" type="button" class="btn-outline-subnav" onclick="togglePortalMoreMenu(event)" title="More options">
                    <i class="fa-solid fa-ellipsis"></i>
                  </button>
                  <div id="portalMoreDropdown" class="portal-more-dropdown" style="display: none;">
                    <button type="button" class="portal-more-item" onclick="openAuthorMemberDetailsModal(); hidePortalMoreMenu();">
                      <i class="fa-solid fa-id-card" style="color: #2563eb;"></i> Member Details &amp; KYC
                    </button>
                    <button type="button" class="portal-more-item" onclick="openAuthorPassbookStatement(); hidePortalMoreMenu();">
                      <i class="fa-solid fa-file-pdf" style="color: #ef4444;"></i> Export PDF Statement
                    </button>
                    <button type="button" class="portal-more-item" onclick="quickSharePassbookWhatsApp(); hidePortalMoreMenu();">
                      <i class="fa-brands fa-whatsapp" style="color: #10b981;"></i> Share via WhatsApp
                    </button>
                  </div>
                </div>
              </div>
            </div>

            <!-- 2. MEMBER SELECTOR & BILLING PERIOD CARD (Matching member payment.png) -->
            <div class="payout-member-selector-card">
              <div class="payout-member-left">
                <div id="authorMemberAvatar" class="payout-member-avatar">M</div>
                <div class="payout-member-select-box">
                  <select id="authorPassbookSupplierSelect" class="payout-member-dropdown" onchange="onPassbookMemberChange()" title="Select supplier member">
                    <option value="OVERALL">-- Choose Member -- (All Registered Farmers)</option>
                  </select>
                  <span id="authorMemberSubDetails" class="payout-member-caption">Select a member to inspect individual ledger, passbook adjustments &amp; banking credentials</span>
                </div>
                <span id="payoutSettlementBadge" class="badge-status-pill pending" style="margin-left: 10px;">Pending Reconciliation</span>
              </div>

              <div class="payout-period-right">
                <span style="font-weight: 600;">Period:</span>
                <div class="payout-period-box">
                  <input type="date" id="payoutOverviewFromDate" onchange="loadCenterFinancialOverview(); loadAuthorOverallReport();" />
                  <span>to</span>
                  <input type="date" id="payoutOverviewToDate" onchange="loadCenterFinancialOverview(); loadAuthorOverallReport();" />
                </div>
                <button type="button" class="btn-dir-refresh" onclick="loadCenterFinancialOverview(); loadAuthorOverallReport();" title="Refresh Payout Ledger">
                  <i class="fa-solid fa-rotate-right"></i>
                </button>
              </div>
            </div>

            <!-- ============================================================ -->
            <!-- VIEW A: ALL MEMBERS DIRECTORY & OVERALL REPORT                -->
            <!-- ============================================================ -->
            <div id="portalTabOverallReport" class="portal-tab-content">
              <!-- Center-Wide Header -->
              <div class="profiles-page-header" style="margin-bottom: 14px;">
                <div class="profiles-title-group">
                  <div class="profiles-title-icon-box" style="background: #eff6ff; color: #2563eb;">
                    <i class="fa-solid fa-building-columns"></i>
                  </div>
                  <div>
                    <h3 class="profiles-main-title">Center-Wide Overall Payout &amp; Settlement Report</h3>
                    <p class="profiles-sub-text">Comprehensive summary of all registered dairy farmers, intake earnings, deductions &amp; net center obligations</p>
                  </div>
                </div>
                <div style="display: flex; gap: 8px;">
                  <button type="button" class="btn-outline-subnav" style="background: #10b981; color: #ffffff; border-color: #10b981;" onclick="openExportFormatModal('center_overall')">
                    <i class="fa-solid fa-file-pdf"></i> Download Center PDF
                  </button>
                  <button type="button" class="btn-outline-subnav" style="background: #2563eb; color: #ffffff; border-color: #2563eb;" onclick="openExportFormatModal('payout_tally')">
                    <i class="fa-solid fa-file-csv"></i> Export Tally / CSV
                  </button>
                </div>
              </div>

              <!-- 6 KPI Cards Grid Matching member payment.png -->
              <div class="payout-kpi-6grid">
                <!-- KPI 1: TOTAL MEMBERS -->
                <div class="payout-kpi-box kpi-total-members">
                  <div class="payout-kpi-title"><i class="fa-solid fa-users text-primary"></i> TOTAL MEMBERS</div>
                  <div id="ovReportTotalMembers" class="payout-kpi-number text-navy">148</div>
                  <div class="payout-kpi-sub">2 Active this cycle</div>
                </div>

                <!-- KPI 2: TOTAL MILK VALUE -->
                <div class="payout-kpi-box kpi-milk-credits">
                  <div class="payout-kpi-title"><i class="fa-solid fa-droplet text-success"></i> TOTAL MILK VALUE</div>
                  <div id="ovReportTotalMilk" class="payout-kpi-number text-success">₹843.20</div>
                  <div class="payout-kpi-sub"><span id="overviewTotalLitres">23.20</span> Litres delivered</div>
                </div>

                <!-- KPI 3: FEED DEDUCTIONS -->
                <div class="payout-kpi-box kpi-feed-deductions">
                  <div class="payout-kpi-title"><i class="fa-solid fa-wheat-awn text-danger"></i> FEED DEDUCTIONS</div>
                  <div id="ovReportTotalFeed" class="payout-kpi-number text-danger">₹2,400.00</div>
                  <div class="payout-kpi-sub">3 Purchases deducted</div>
                </div>

                <!-- KPI 4: OPEN ADVANCES -->
                <div class="payout-kpi-box kpi-open-advances">
                  <div class="payout-kpi-title"><i class="fa-solid fa-coins text-warning"></i> OPEN ADVANCES</div>
                  <div id="ovReportTotalAdv" class="payout-kpi-number text-warning">₹943.20</div>
                  <div class="payout-kpi-sub">Pending recovery</div>
                </div>

                <!-- KPI 5: NET CENTER PAYABLE -->
                <div class="payout-kpi-box kpi-net-payable">
                  <div class="payout-kpi-title"><i class="fa-solid fa-scale-balanced text-primary"></i> NET CENTER PAYABLE</div>
                  <div id="ovReportNetPayable" class="payout-kpi-number text-primary">-₹2,500.00</div>
                  <div class="payout-kpi-sub">Total cash payout</div>
                </div>

                <!-- KPI 6: SETTLEMENT STATUS -->
                <div class="payout-kpi-box kpi-settled-ratio">
                  <div class="payout-kpi-title"><i class="fa-regular fa-circle-check text-success"></i> SETTLEMENT STATUS</div>
                  <div id="ovReportSettledRatio" class="payout-kpi-number text-success">2 / 2 Settled</div>
                  <div id="ovReportSettledSub" class="payout-kpi-sub">0 Pending settlements</div>
                </div>
              </div>

              <!-- Filter Toolbar Matching member payment.png -->
              <div class="directory-card-header" style="background: #ffffff; padding: 12px 16px; border: 1px solid #e2e8f0; border-radius: 10px; margin-bottom: 14px;">
                <div style="flex: 1; max-width: 450px;">
                  <input type="text" id="ovReportSearch" class="dir-search-input" style="width: 100%;" placeholder="🔍 Search by Member Name, ID, Phone, Bank, Account, or IFSC..." onkeyup="filterOverallReportTable()" />
                </div>
                <div style="display: flex; gap: 10px; align-items: center;">
                  <select id="ovReportStatusFilter" class="dir-status-select" onchange="filterOverallReportTable()">
                    <option value="ALL">All Settlement Statuses</option>
                    <option value="SETTLED">Settled Only</option>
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

              <!-- 10-Column Overall Table -->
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
                        <th style="width: 140px; text-align: right;">ADVANCES &amp; PAYOUTS (-)</th>
                        <th style="width: 130px; text-align: right;">TOTAL AMOUNT (₹)</th>
                        <th style="min-width: 180px;">PAYMENT METHOD</th>
                        <th style="width: 110px; text-align: center;">PAYMENT STATUS</th>
                        <th style="width: 120px; text-align: center;">ACTION</th>
                      </tr>
                    </thead>
                    <tbody id="ovReportTableBody">
                      <tr>
                        <td colspan="10" style="text-align: center; padding: 28px; color: #94a3b8;">
                          <i class="fa-solid fa-spinner fa-spin"></i> Loading overall payout records...
                        </td>
                      </tr>
                    </tbody>
                    <tfoot id="ovReportTfoot">
                      <tr style="background: #f8fafc; font-weight: 700;">
                        <th colspan="2" style="padding: 12px 14px;">PAGE SUMMARY TOTAL</th>
                        <th id="ovPageTotalLitres" style="text-align: right; padding: 12px 14px;">122.60 L</th>
                        <th style="padding: 12px 14px; color: #64748b;">3 Items Incurred</th>
                        <th id="ovPageTotalFeed" style="text-align: right; padding: 12px 14px; color: #dc2626;">₹2,970.00</th>
                        <th id="ovPageTotalAdv" style="text-align: right; padding: 12px 14px; color: #b45309;">₹1,443.20</th>
                        <th id="ovPageTotalNet" style="text-align: right; padding: 12px 14px; color: #15803d;">+₹627.60</th>
                        <th colspan="3" style="padding: 12px 14px; color: #166534; font-size: 0.78rem;">Auto-validated via Core Banking NEFT / Direct Cash</th>
                      </tr>
                    </tfoot>
                  </table>
                </div>

                <!-- Footer Summary & Pagination -->
                <div class="directory-card-footer">
                  <div class="dir-footer-counts">
                    Showing <span id="ovShownCount">1 to 5</span> of <span id="ovTotalCount">148</span> dairy farmers
                  </div>
                  <div class="dir-pagination" id="ovPaginationControls">
                    <button type="button" class="page-link" disabled>Previous</button>
                    <button type="button" class="page-link active">1</button>
                    <button type="button" class="page-link">2</button>
                    <button type="button" class="page-link">3</button>
                    <span class="page-dots">...</span>
                    <button type="button" class="page-link">30</button>
                    <button type="button" class="page-link">Next</button>
                  </div>
                </div>
              </div>

              <!-- Fast Keys Footer matching member payment.png -->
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
                  <span>Center: <strong>Anand North AMCU-04</strong></span>
                  <span>•</span>
                  <span><i class="fa-solid fa-circle text-success" style="font-size: 0.6rem;"></i> LIVE CONNECTED</span>
                  <span>•</span>
                  <span>11:45 AM IST</span>
                </div>
              </div>
            </div>

            <!-- ============================================================ -->
            <!-- VIEW B: INDIVIDUAL MEMBER PASSBOOK, LEDGER & SETTLEMENT       -->
            <!-- ============================================================ -->
            <div id="portalTabMemberPassbook" class="portal-tab-content is-hidden">
              <!-- 4 Summary KPI Cards -->
              <div class="pb-kpi-grid">
                <div class="pb-kpi-card pb-kpi-opening">
                  <div class="pb-kpi-label">Opening balance</div>
                  <div id="authorPbOpeningBal" class="pb-kpi-val">₹0.00</div>
                  <div class="pb-kpi-sub">Brought forward</div>
                </div>
                <div class="pb-kpi-card pb-kpi-credits">
                  <div class="pb-kpi-label">Milk credits</div>
                  <div id="authorPbTotalCredits" class="pb-kpi-val pb-val-green">+₹0.00</div>
                  <div class="pb-kpi-sub"><span id="authorPbLiters">0.00</span> L delivered</div>
                </div>
                <div class="pb-kpi-card pb-kpi-debits">
                  <div class="pb-kpi-label">Feed deductions</div>
                  <div id="authorPbTotalDebits" class="pb-kpi-val pb-val-red">-₹0.00</div>
                  <div class="pb-kpi-sub"><span id="authorPbBags">0</span> bags incurred</div>
                </div>
                <div id="portalKpiCardNet" class="pb-kpi-card pb-kpi-closing">
                  <div class="pb-kpi-label">Total payable</div>
                  <div id="authorPbClosingBal" class="pb-kpi-val pb-val-navy">₹0.00</div>
                  <div class="pb-kpi-sub">Net closing dues</div>
                </div>
              </div>

              <!-- Equation Bar: Opening + Milk - Feed - Advance = Net -->
              <div class="portal-equation-bar">
                <div class="eq-item">
                  <span class="eq-label">Opening</span>
                  <span class="eq-val" id="eqOpening">₹0.00</span>
                </div>
                <span class="eq-op">+</span>
                <div class="eq-item">
                  <span class="eq-label">Milk</span>
                  <span class="eq-val text-success" id="eqMilk">₹0.00</span>
                </div>
                <span class="eq-op">−</span>
                <div class="eq-item">
                  <span class="eq-label">Feed</span>
                  <span class="eq-val text-danger" id="eqFeed">₹0.00</span>
                </div>
                <span class="eq-op">−</span>
                <div class="eq-item">
                  <span class="eq-label">Advance</span>
                  <span class="eq-val text-warning" id="eqAdvance">₹0.00</span>
                </div>
                <span class="eq-op">=</span>
                <div class="eq-item eq-highlight">
                  <span class="eq-label">Net</span>
                  <span class="eq-val" id="eqNet">₹0.00</span>
                </div>
              </div>

              <!-- Sub-tab 1: Member Ledger Table -->
              <div id="portalTabLedger" class="member-subtab-content">
                <div class="member-directory-card" style="margin-top: 14px;">
                  <div class="directory-card-header">
                    <strong class="dir-title"><i class="fa-solid fa-book" style="color: #2563eb;"></i> Detailed Transaction Ledger</strong>
                    <div class="directory-toolbar-right">
                      <button type="button" class="btn-outline-subnav" onclick="loadAuthorPassbook()">
                        <i class="fa-solid fa-rotate-right"></i> Refresh Ledger
                      </button>
                    </div>
                  </div>
                  <div class="table-wrap">
                    <table class="enterprise-members-table">
                      <thead>
                        <tr>
                          <th>DATE</th>
                          <th>DESCRIPTION</th>
                          <th style="text-align: right;">CREDIT (₹)</th>
                          <th style="text-align: right;">DEBIT (₹)</th>
                          <th style="text-align: right;">BALANCE (₹)</th>
                          <th style="text-align: center;">ACTION</th>
                        </tr>
                      </thead>
                      <tbody id="authorPbTableBody">
                        <tr><td colspan="6" style="text-align: center; padding: 24px; color: #94a3b8;">Select a supplier member to view payout details.</td></tr>
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>

              <!-- Sub-tab 2: Member Report View -->
              <div id="portalTabMemberReport" class="member-subtab-content is-hidden">
                <div class="member-directory-card" style="margin-top: 14px;">
                  <div class="directory-card-header">
                    <strong class="dir-title"><i class="fa-solid fa-file-invoice" style="color: #2563eb;"></i> 15-Day Milk Delivery Statement</strong>
                    <button type="button" class="btn-outline-subnav" onclick="printMemberReport()">
                      <i class="fa-solid fa-print"></i> Print Statement
                    </button>
                  </div>
                  <div class="table-wrap">
                    <table class="enterprise-members-table">
                      <thead>
                        <tr>
                          <th>Date</th>
                          <th>Shift</th>
                          <th>Qty (L)</th>
                          <th>Fat (%)</th>
                          <th>SNF (%)</th>
                          <th>Rate / L</th>
                          <th>Amount (₹)</th>
                        </tr>
                      </thead>
                      <tbody id="authorMemberReportTable">
                        <tr><td colspan="7" style="text-align: center; padding: 24px; color: #94a3b8;">Select a member to load report data.</td></tr>
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            </div>

            <!-- ============================================================ -->
            <!-- VIEW C: SETTLEMENT & BILLING                                 -->
            <!-- ============================================================ -->
            <div id="portalTabSettlement" class="portal-tab-content is-hidden">
              <div class="member-directory-card">
                <div class="directory-card-header">
                  <strong class="dir-title"><i class="fa-solid fa-calculator" style="color: #2563eb;"></i> Settlement &amp; Payout Summary</strong>
                </div>
                <div class="table-wrap">
                  <table class="enterprise-members-table">
                    <thead>
                      <tr>
                        <th>Member ID</th>
                        <th>Member Name</th>
                        <th>Milk Gross (₹)</th>
                        <th>Feed Deductions (₹)</th>
                        <th>Advances (₹)</th>
                        <th>Net Payable (₹)</th>
                        <th>Status</th>
                        <th>Action</th>
                      </tr>
                    </thead>
                    <tbody id="settlementTbody">
                      <tr><td colspan="8" style="text-align: center; padding: 24px; color: #94a3b8;">Click All Members Directory or select a member to calculate settlement.</td></tr>
                    </tbody>
                  </table>
                </div>
              </div>
            </div>

            <!-- ============================================================ -->
            <!-- VIEW D: LOAN & ADVANCE REQUESTS                              -->
            <!-- ============================================================ -->
            <div id="portalTabRequests" class="portal-tab-content is-hidden">
              <div class="member-directory-card">
                <div class="directory-card-header">
                  <strong class="dir-title"><i class="fa-solid fa-hand-holding-dollar" style="color: #2563eb;"></i> Member Cash Advance Requests</strong>
                </div>
                <div class="table-wrap">
                  <table class="enterprise-members-table">
                    <thead>
                      <tr>
                        <th>Req #</th>
                        <th>Member Name</th>
                        <th>Requested Amount</th>
                        <th>Purpose / Note</th>
                        <th>Status</th>
                        <th>Date</th>
                        <th>Action</th>
                      </tr>
                    </thead>
                    <tbody id="authorAdvanceRequestsTable">
                      <tr><td colspan="7" style="text-align: center; padding: 24px; color: #94a3b8;">Loading cash advance requests...</td></tr>
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </div>"""

m = re.search(passbook_regex, content)
if m:
    content = content[:m.start()] + new_passbook_html + content[m.end():]
    print("Replaced authorPassbookSection successfully.")
    with open('frontend/author.html', 'w', encoding='utf-8') as f:
        f.write(content)
else:
    print("authorPassbookSection regex did not match.")
