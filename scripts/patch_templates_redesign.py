# scripts/patch_templates_redesign.py
import re

with open('frontend/author.html', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update authorProfilesSection
profiles_regex = r'<div id="authorProfilesSection" class="section[^"]*">[\s\S]*?(?=\n\s*<div id="authorSettings")'

new_profiles_html = """<div id="authorProfilesSection" class="section auto-style-fa873c">
            <!-- 1. Profiles Sub-Navigation Bar -->
            <div class="profiles-subnav-bar">
              <div class="profiles-subnav-left">
                <button id="btnProfilesMembers" type="button" onclick="switchProfilesTab('members')" class="profiles-subnav-pill active-orange">
                  <i class="fa-solid fa-user-plus"></i> + Add User &amp; Directory
                </button>
                <button id="btnProfilesCattle" type="button" onclick="switchProfilesTab('cattle')" class="profiles-subnav-pill">
                  <i class="fa-solid fa-cow"></i> Cattle Register <span id="authorCattleCountBadge" class="subnav-count-badge green-badge">2 Head</span>
                </button>
                <button id="btnProfilesRequests" type="button" onclick="switchProfilesTab('requests')" class="profiles-subnav-pill">
                  <i class="fa-solid fa-clock-rotate-left"></i> Update Requests / KYC <span id="topProfilesRequestsBadge" class="subnav-count-badge amber-badge">2 Pending</span>
                </button>
              </div>
              <div class="profiles-subnav-right">
                <button type="button" class="btn-outline-subnav" onclick="exportMembersMasterList()">
                  <i class="fa-solid fa-arrow-up-from-bracket"></i> Export Master List
                </button>
                <button type="button" class="btn-primary-subnav" onclick="openIssueSmartCardModal()">
                  <i class="fa-solid fa-plus"></i> Issue Smart Milk Card
                </button>
              </div>
            </div>

            <!-- PANEL 1: MEMBER REGISTRATION & CENTRAL DIRECTORY -->
            <div id="profilesMembersPanel" class="profiles-panel-content">
              <!-- Title Bar -->
              <div class="profiles-page-header">
                <div class="profiles-title-group">
                  <div class="profiles-title-icon-box">
                    <i class="fa-solid fa-address-card"></i>
                  </div>
                  <div>
                    <h2 class="profiles-main-title">Member Registration &amp; Central Directory</h2>
                    <p class="profiles-sub-text">Unified management of member producer profiles, KYC credentials, banking information, and registered cattle livestock.</p>
                  </div>
                </div>
                <div class="profiles-center-meta-pill">
                  <span class="meta-dot">●</span> Center: <strong id="profilesCenterTag">A - 104 (My Milk Centre)</strong> | Route: <strong>Anand North 02</strong>
                </div>
              </div>

              <!-- Registration Form Card -->
              <div class="member-reg-form-card">
                <div class="reg-form-header">
                  <div class="reg-form-title-left">
                    <span class="reg-plus-badge"><i class="fa-solid fa-plus"></i></span>
                    <strong class="reg-title-text">Add New Milk Producer / Member Registration</strong>
                    <span class="reg-enrollment-tag">Direct AMCU Enrollment</span>
                  </div>
                  <div class="reg-form-auto-id">
                    <span class="auto-id-dot">●</span> Auto-assigned System ID: <strong id="regAutoAssignedId">MH-1003</strong>
                  </div>
                </div>

                <form id="memberAddForm" onsubmit="event.preventDefault(); addNavUser();">
                  <!-- Row 1: 4 Columns -->
                  <div class="reg-form-grid-4">
                    <div class="reg-field-group">
                      <label class="reg-label" for="nav_uid">Member ID (System Generated)</label>
                      <div class="input-with-action">
                        <input id="nav_uid" placeholder="MH-1003" class="reg-input-field" readonly />
                        <button type="button" class="btn-field-lock" title="Auto-locked system ID">LOCK</button>
                      </div>
                    </div>

                    <div class="reg-field-group">
                      <label class="reg-label" for="nav_uname">Producer Full Name *</label>
                      <input id="nav_uname" placeholder="e.g. Rameshwar Patel" class="reg-input-field" required />
                    </div>

                    <div class="reg-field-group">
                      <label class="reg-label" for="nav_userPhone">Mobile Phone *</label>
                      <div class="input-phone-wrap">
                        <span class="phone-prefix">+91</span>
                        <input id="nav_userPhone" type="tel" maxlength="10" placeholder="10-digit number" class="reg-input-field phone-field" required />
                      </div>
                    </div>

                    <div class="reg-field-group">
                      <label class="reg-label" for="nav_pwd">Password (Min. 8 chars)</label>
                      <div class="input-with-action">
                        <input id="nav_pwd" type="password" placeholder="••••••••••••" class="reg-input-field" required />
                        <button type="button" class="btn-field-suggest" onclick="generateSecurePassword('nav_pwd')">
                          <i class="fa-solid fa-wand-magic-sparkles"></i> Suggest
                        </button>
                      </div>
                    </div>
                  </div>

                  <!-- Row 2: 4 Columns -->
                  <div class="reg-form-grid-4" style="margin-top: 12px;">
                    <div class="reg-field-group">
                      <label class="reg-label" for="nav_userAadhar">Aadhar UID (12 digits)</label>
                      <input id="nav_userAadhar" maxlength="14" placeholder="XXXX - XXXX - XXXX" class="reg-input-field" />
                    </div>

                    <div class="reg-field-group">
                      <label class="reg-label" for="nav_userBankAccount">Bank Account Number</label>
                      <input id="nav_userBankAccount" placeholder="Enter bank account no." class="reg-input-field" />
                    </div>

                    <div class="reg-field-group">
                      <label class="reg-label" for="nav_userIfsc">Bank IFSC Code</label>
                      <input id="nav_userIfsc" placeholder="E.G. SBIN0001234" class="reg-input-field text-uppercase" />
                    </div>

                    <div class="reg-field-group">
                      <label class="reg-label" for="nav_userBankName">Bank Name &amp; Branch</label>
                      <input id="nav_userBankName" placeholder="e.g. State Bank of India, Anand" class="reg-input-field" />
                    </div>
                  </div>

                  <!-- Row 3: RFID Bar -->
                  <div class="reg-rfid-row" style="margin-top: 12px;">
                    <div class="reg-rfid-field-wrap">
                      <label class="reg-label" for="nav_userRfid">Smart RFID Milk Card Tag (Optional instant scan)</label>
                      <input id="nav_userRfid" placeholder="Scan or enter RFID UID (e.g. RF-9921-X4)" class="reg-input-field" />
                    </div>
                    <button type="button" class="btn-rfid-scan" onclick="simulateRfidScanForField('nav_userRfid')">
                      <i class="fa-solid fa-id-card-clip"></i> Scan RFID Device
                    </button>
                    <button type="button" class="btn-rfid-clear" onclick="clearMemberAddForm()">
                      Clear
                    </button>
                    <button type="submit" id="btnAddNavUser" class="btn-rfid-submit">
                      <i class="fa-solid fa-user-plus"></i> + Add User
                    </button>
                  </div>
                </form>
              </div>

              <!-- Directory Table Card -->
              <div class="member-directory-card" style="margin-top: 20px;">
                <div class="directory-card-header">
                  <div class="directory-title-left">
                    <span class="dir-dot">●</span>
                    <strong class="dir-title">Center Member Directory</strong>
                    <span id="profilesRegisteredBadge" class="dir-count-badge">148 Registered Farmers</span>
                  </div>
                  <div class="directory-toolbar-right">
                    <input type="text" id="navUserSearchBox" class="dir-search-input" placeholder="Search by Member ID, Name, Phone..." oninput="filterNavUsersTable()" />
                    <select id="memberStatusFilterSelect" class="dir-status-select" onchange="filterNavUsersTable()" title="Filter by status">
                      <option value="ALL">All Member Statuses</option>
                      <option value="ACTIVE" selected>Active Only</option>
                      <option value="INACTIVE">Inactive</option>
                    </select>
                    <button type="button" class="btn-dir-refresh" onclick="loadNavAuthorUsers()" title="Refresh Member Directory">
                      <i class="fa-solid fa-rotate-right"></i> Refresh
                    </button>
                  </div>
                </div>

                <div class="table-wrap">
                  <table class="enterprise-members-table">
                    <thead>
                      <tr>
                        <th style="width: 80px;">USER ID</th>
                        <th style="width: 70px; text-align: center;">QR / RFID</th>
                        <th style="width: 85px;">LOGIN ID</th>
                        <th style="min-width: 170px;">USER NAME</th>
                        <th style="width: 120px;">ANIMALS PROFILE</th>
                        <th style="width: 125px;">PHONE</th>
                        <th style="width: 130px;">AADHAR NO</th>
                        <th style="min-width: 170px;">BANK ACCOUNT &amp; IFSC</th>
                        <th style="width: 85px; text-align: center;">STATUS</th>
                        <th style="width: 250px; text-align: center;">ACTIONS</th>
                      </tr>
                    </thead>
                    <tbody id="navUserTable">
                      <tr>
                        <td colspan="10" style="text-align: center; padding: 28px; color: #94a3b8;">
                          <i class="fa-solid fa-spinner fa-spin"></i> Loading member directory...
                        </td>
                      </tr>
                    </tbody>
                  </table>
                </div>

                <!-- Footer Summary & Pagination -->
                <div class="directory-card-footer">
                  <div class="dir-footer-counts">
                    Showing <span id="dirShownCount">1 to 5</span> of <span id="dirTotalMembers">148</span> members
                    &nbsp;|&nbsp;
                    Active Cattle Head Total: <strong id="dirTotalCattleHead" style="color: #0f172a;">214 Head</strong>
                  </div>
                  <div class="dir-pagination" id="dirPaginationControls">
                    <button type="button" class="page-link" disabled>Previous</button>
                    <button type="button" class="page-link active">1</button>
                    <button type="button" class="page-link">2</button>
                    <button type="button" class="page-link">3</button>
                    <span class="page-dots">...</span>
                    <button type="button" class="page-link">15</button>
                    <button type="button" class="page-link">Next</button>
                  </div>
                </div>
              </div>

              <!-- Hotkeys Bottom Bar -->
              <div class="enterprise-hotkeys-footer">
                <div class="hotkeys-list">
                  <strong class="hk-title">HOTKEYS:</strong>
                  <span><kbd>F1</kbd> New Member</span>
                  <span><kbd>F2</kbd> Search Member</span>
                  <span><kbd>F3</kbd> Scan RFID Card</span>
                  <span><kbd>F9</kbd> Print Member Slip</span>
                  <span><kbd>F10</kbd> Sync Master</span>
                </div>
                <div class="hotkeys-status-right">
                  <span><i class="fa-solid fa-circle text-success" style="font-size: 0.6rem;"></i> Terminal: <strong>POS-MEM-01</strong></span>
                  <span>•</span>
                  <span>Center: <strong id="profilesBottomCenterName">my milk centre (AMCU-04)</strong></span>
                  <span>•</span>
                  <span id="profilesLiveClock" style="font-family: monospace;">11:45 AM IST</span>
                </div>
              </div>
            </div>

            <!-- PANEL 2: ALL CENTER LIVESTOCK HERD (CATTLE REGISTER) -->
            <div id="profilesCattlePanel" class="profiles-panel-content is-hidden">
              <div class="cattle-register-header-card">
                <div class="cattle-reg-header-left">
                  <div class="cattle-reg-icon-box">
                    <i class="fa-solid fa-cow"></i>
                  </div>
                  <div>
                    <div style="display: flex; align-items: center; gap: 8px;">
                      <h3 class="cattle-reg-title">All Center Livestock Herd</h3>
                      <span id="cattleHerdCountBadge" class="badge-head-count">2 Head</span>
                    </div>
                    <p class="cattle-reg-sub">Filter cattle by member, species, or lactation stage.</p>
                  </div>
                </div>

                <div class="cattle-reg-filters-right">
                  <select id="authorAnimalMemberFilter" class="cattle-select-filter" onchange="loadAuthorAnimals(this.value)" title="Filter by Member">
                    <option value="">-- All Center Member --</option>
                  </select>
                  <select id="authorAnimalStatusFilter" class="cattle-select-filter" onchange="loadAuthorAnimals()" title="Filter by Status">
                    <option value="">All Statuses</option>
                    <option value="MILKING">Milking</option>
                    <option value="DRY">Dry</option>
                    <option value="PREGNANT">Pregnant</option>
                    <option value="SOLD">Sold</option>
                  </select>
                  <select id="authorAnimalSpeciesFilter" class="cattle-select-filter" onchange="loadAuthorAnimals()" title="Filter by Species">
                    <option value="">All Species</option>
                    <option value="COW">Cow</option>
                    <option value="BUFFALO">Buffalo</option>
                  </select>
                  <button type="button" class="btn-register-animal-top" onclick="openAuthorAnimalModal()">
                    <i class="fa-solid fa-plus"></i> Register Animal
                  </button>
                </div>
              </div>

              <!-- Cattle Cards Grid -->
              <div id="cattleMemberFilterNotice" style="display:none; margin: 12px 0;"></div>
              <div id="authorAnimalsGrid" class="cattle-cards-grid">
                <!-- Rendered dynamically -->
              </div>
            </div>

            <!-- PANEL 3: UPDATE REQUESTS / KYC -->
            <div id="profilesRequestsPanel" class="profiles-panel-content is-hidden">
              <div class="animals-header-bar">
                <div>
                  <h3 class="erp-card-title"><i class="fa-solid fa-clock-rotate-left"></i> Member Requests &amp; KYC Updates</h3>
                  <small class="animals-sub-text">Review and approve farmer cash advances, feed orders, and KYC profile update requests.</small>
                </div>
              </div>

              <div class="auto-style-3cbb25 member-requests-container">
                <h4 class="auto-style-46dcee"><i class="fa-solid fa-list-check auto-style-0de2aa"></i> Member Requests &amp; Approvals</h4>
                <div class="auto-style-877e9a">
                  <select id="adminReqStatusFilter" title="Filter requests by status" aria-label="Filter requests by status" onchange="loadAdminRequests()" class="auto-style-00fb3a">
                    <option value="PENDING" selected>Pending Review</option>
                    <option value="APPROVED">Approved</option>
                    <option value="REJECTED">Rejected</option>
                    <option value="CANCELLED">Cancelled</option>
                    <option value="">All Requests</option>
                  </select>
                  <select id="adminReqTypeFilter" title="Filter requests by type" aria-label="Filter requests by type" onchange="loadAdminRequests()" class="auto-style-00fb3a">
                    <option value="" selected>All Types</option>
                    <option value="CASH_ADVANCE">Cash Advance</option>
                    <option value="FEED_ORDER">Feed Order</option>
                  </select>
                  <button type="button" class="btn-outline auto-style-286102" onclick="loadAdminRequests()">
                    <i class="fa-solid fa-rotate-right"></i> Refresh
                  </button>
                </div>
              </div>

              <div class="table-wrap">
                <table class="auto-style-630943">
                  <thead>
                    <tr class="auto-style-247ac8">
                      <th class="auto-style-443643">Req #</th>
                      <th class="auto-style-443643">Member (ID &amp; Name)</th>
                      <th class="auto-style-443643">Request Type</th>
                      <th class="auto-style-443643">Requested Amount / Bags</th>
                      <th class="auto-style-443643">Member Note</th>
                      <th class="auto-style-443643">Status</th>
                      <th class="auto-style-443643">Date</th>
                      <th class="auto-style-a4191f">Action</th>
                    </tr>
                  </thead>
                  <tbody id="authorRequestsTable">
                    <tr><td colspan="8" class="auto-style-a92729">Loading member requests...</td></tr>
                  </tbody>
                </table>
              </div>
            </div>
          </div>"""

m = re.search(profiles_regex, content)
if m:
    content = content[:m.start()] + new_profiles_html + content[m.end():]
    print("Replaced authorProfilesSection successfully.")
else:
    print("authorProfilesSection regex did not match.")

# 2. Update authorAiInsightsSection
ai_regex = r'<div id="authorAiInsightsSection" class="section[^"]*">[\s\S]*?(?=\n\s*<div id="authorProfilesSection")'

new_ai_html = """<div id="authorAiInsightsSection" class="section auto-style-93b8ea">
            <div class="ai-insights-page-wrapper">
              <!-- Header Bar -->
              <div class="ai-header-card">
                <div class="ai-header-left">
                  <div class="ai-purple-icon-box">
                    <i class="fa-solid fa-brain"></i>
                  </div>
                  <div>
                    <h2 class="ai-main-title">Milk Center AI Insights &amp; Quality Advisory</h2>
                    <p class="ai-main-sub">Real-time analytical breakdown and quality predictions for your center.</p>
                  </div>
                </div>
                <button type="button" class="btn-ai-refresh" onclick="loadAuthorAiInsights()">
                  <i class="fa-solid fa-rotate-right"></i> Refresh
                </button>
              </div>

              <!-- 3 KPI Cards Grid -->
              <div class="ai-kpi-3grid">
                <!-- Card 1: 30-DAY AVG FAT -->
                <div class="ai-kpi-card card-green-tint">
                  <div class="ai-kpi-top">
                    <span class="ai-kpi-lbl">30-DAY AVG FAT</span>
                    <i class="fa-solid fa-arrow-trend-up ai-kpi-mini-icon text-success"></i>
                  </div>
                  <div id="authorAiAvgFat" class="ai-kpi-val text-success">6.35%</div>
                  <div class="ai-kpi-note">
                    <i class="fa-solid fa-chart-line"></i> Optimized range performance
                  </div>
                </div>

                <!-- Card 2: 30-DAY TOTAL MILK -->
                <div class="ai-kpi-card card-blue-tint">
                  <div class="ai-kpi-top">
                    <span class="ai-kpi-lbl">30-DAY TOTAL MILK</span>
                    <i class="fa-solid fa-jug-detergent ai-kpi-mini-icon text-primary"></i>
                  </div>
                  <div id="authorAiTotalQty" class="ai-kpi-val text-navy">10.0 L</div>
                  <div class="ai-kpi-note">
                    <i class="fa-solid fa-database"></i> Aggregated from daily logs
                  </div>
                </div>

                <!-- Card 3: 30-DAY INTAKE PAYOUT -->
                <div class="ai-kpi-card card-red-tint">
                  <div class="ai-kpi-top">
                    <span class="ai-kpi-lbl">30-DAY INTAKE PAYOUT</span>
                    <span class="ai-kpi-mini-icon text-danger font-bold">₹</span>
                  </div>
                  <div id="authorAiEarnings" class="ai-kpi-val text-danger">₹843.20</div>
                  <div class="ai-kpi-note">
                    <i class="fa-solid fa-credit-card"></i> Total disbursed amount
                  </div>
                </div>
              </div>

              <!-- Advisory Cards -->
              <div class="ai-advisory-cards-stack">
                <!-- Card 1: Benchmark & Alerts -->
                <div class="ai-banner-card">
                  <div class="ai-banner-icon-box purple-tint">
                    <i class="fa-solid fa-stethoscope"></i>
                  </div>
                  <div class="ai-banner-content">
                    <h3 class="ai-banner-title">Center Quality Benchmark &amp; Alerts</h3>
                    <p id="authorAiAdvisoryText" class="ai-banner-text">
                      Center Quality Benchmark: 30-Day center average FAT stands at <strong>6.35%</strong>. Overall milk intake quality is solid across registered members.
                    </p>
                  </div>
                </div>

                <!-- Card 2: Intake Potential -->
                <div class="ai-banner-card">
                  <div class="ai-banner-icon-box green-tint">
                    <i class="fa-solid fa-chart-pie"></i>
                  </div>
                  <div class="ai-banner-content">
                    <h3 class="ai-banner-title">Center Intake Potential</h3>
                    <p id="authorAiInsightText" class="ai-banner-text">
                      Center collected <strong>10.0 L</strong> totaling <strong>₹843.20</strong> over the last 30 days. Increasing member average fat by <strong>0.2%</strong> boosts overall payout yield by <strong>~₹12.00!</strong>
                    </p>
                  </div>
                </div>
              </div>

              <!-- Footer -->
              <div class="ai-page-footer">
                © 2026 Milk Hub ERP. All rights reserved.
              </div>
            </div>
          </div>"""

m = re.search(ai_regex, content)
if m:
    content = content[:m.start()] + new_ai_html + content[m.end():]
    print("Replaced authorAiInsightsSection successfully.")
else:
    print("authorAiInsightsSection regex did not match.")

# 3. Update disputesSection
disputes_regex = r'<div id="disputesSection" class="section[^"]*">[\s\S]*?(?=\n\s*<div id="authorAiInsightsSection")'

new_disputes_html = """<div id="disputesSection" class="section auto-style-93b8ea">
            <div class="disputes-page-card">
              <!-- Header Bar -->
              <div class="disputes-header-banner">
                <div class="disputes-header-left">
                  <div class="disputes-icon-square">
                    <i class="fa-solid fa-triangle-exclamation"></i>
                  </div>
                  <div>
                    <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap;">
                      <h2 class="disputes-title">Central Dispute Inbox</h2>
                      <span class="disputes-live-badge"><i class="fa-solid fa-circle"></i> LIVE SYNC</span>
                      <span class="disputes-amcu-badge">Enterprise AMCU v4.8</span>
                    </div>
                    <p class="disputes-subtitle">
                      Official record of farmer complaints, disputed dates, shift details, quantities, fat/SNF discrepancy, and audit resolutions. Active Rate Chart: <strong>Standard Cow-Buffalo Nov 2026</strong>.
                    </p>
                  </div>
                </div>
                <div class="disputes-header-actions">
                  <button type="button" class="btn-dispute-export" onclick="exportDisputesReport()">
                    <i class="fa-solid fa-arrow-down-to-bracket"></i> Export Report
                  </button>
                  <button type="button" class="btn-dispute-refresh" onclick="loadAdminDisputes()">
                    <i class="fa-solid fa-rotate-right"></i> Refresh Inbox
                  </button>
                </div>
              </div>

              <!-- Filter Toolbar -->
              <div class="disputes-toolbar-row">
                <!-- Status Tabs -->
                <div class="dispute-status-tabs" id="adminDisputeFilterGroup">
                  <button type="button" class="btn-dispute-tab active" id="btnFilterAllDisputes" onclick="filterAdminDisputes('all')">
                    All Disputes ( <span id="badgeFilterAll">24</span> )
                  </button>
                  <button type="button" class="btn-dispute-tab" id="btnFilterOpenDisputes" onclick="filterAdminDisputes('open')">
                    Pending Review ( <span id="badgeFilterOpen">3</span> )
                  </button>
                  <button type="button" class="btn-dispute-tab" id="btnFilterInvestigatingDisputes" onclick="filterAdminDisputes('investigating')">
                    In Investigation ( <span id="badgeFilterInvestigating">4</span> )
                  </button>
                  <button type="button" class="btn-dispute-tab" id="btnFilterResolvedDisputes" onclick="filterAdminDisputes('resolved')">
                    Resolved ( <span id="badgeFilterResolved">17</span> )
                  </button>
                </div>

                <!-- Secondary Filters -->
                <div class="dispute-filter-controls">
                  <div class="dispute-date-range">
                    <input type="date" id="disputeFromDate" class="dispute-input-sm" />
                    <span>to</span>
                    <input type="date" id="disputeToDate" class="dispute-input-sm" />
                  </div>
                  <select id="disputeShiftSelect" class="dispute-select-sm" title="Shift Filter">
                    <option value="">All Shifts (AM / PM)</option>
                    <option value="AM">Morning (AM)</option>
                    <option value="PM">Evening (PM)</option>
                  </select>
                  <input type="text" id="adminDisputeSearch" class="dispute-search-box" placeholder="🔍 Search by Farmer ID, Name, or No" onkeyup="applyAdminDisputeSearch()" />
                </div>
              </div>

              <!-- Disputes Table -->
              <div class="table-wrap">
                <table class="enterprise-disputes-table">
                  <thead>
                    <tr>
                      <th style="width: 130px;">COMPLAINT DATE</th>
                      <th style="width: 150px;">FARMER ID &amp; NAME</th>
                      <th style="width: 170px;">DISPUTED MILK ENTRY</th>
                      <th style="min-width: 220px;">FARMER QUERY / MESSAGE</th>
                      <th style="width: 120px; text-align: center;">STATUS</th>
                      <th style="min-width: 240px;">INVESTIGATION &amp; RESOLUTION</th>
                      <th style="width: 130px; text-align: center;">ACTIONS</th>
                    </tr>
                  </thead>
                  <tbody id="disputesTbody">
                    <!-- Populated dynamically -->
                  </tbody>
                </table>
              </div>

              <!-- Footer Summary & Pagination -->
              <div class="disputes-footer-bar">
                <div>
                  Showing <span id="disputeShownStart">1</span> to <span id="disputeShownEnd">4</span> of <span id="disputeTotalCount">24</span> disputes
                  &nbsp;|&nbsp;
                  Batch Total Disputed Adjustment: <strong id="disputeBatchTotal" style="color: #0f766e; font-weight: 700;">₹1,245.50</strong>
                </div>
                <div class="dispute-pagination" id="disputePagination">
                  <button type="button" class="page-link active">1</button>
                  <button type="button" class="page-link">2</button>
                  <button type="button" class="page-link">3</button>
                  <span class="page-dots">...</span>
                  <button type="button" class="page-link">5</button>
                </div>
              </div>
            </div>
          </div>"""

m = re.search(disputes_regex, content)
if m:
    content = content[:m.start()] + new_disputes_html + content[m.end():]
    print("Replaced disputesSection successfully.")
else:
    print("disputesSection regex did not match.")

with open('frontend/author.html', 'w', encoding='utf-8') as f:
    f.write(content)

print("author.html patched.")
