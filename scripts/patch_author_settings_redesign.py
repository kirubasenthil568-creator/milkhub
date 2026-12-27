import re

with open('frontend/author.html', 'r', encoding='utf-8') as f:
    content = f.read()

settings_regex = r'<div id="authorSettings" class="section[^"]*">[\s\S]*?(?=\n\s*<div id="payment")'

new_settings_html = """<div id="authorSettings" class="section auto-style-93b8ea">
            <!-- 1. Settings Sub-Navigation Bar matching feed setting.png & hardware connection.png -->
            <div class="profiles-subnav-bar">
              <div class="profiles-subnav-left">
                <button id="tabBtnProfile" type="button" onclick="showSettingsTab('profileSettings')" class="profiles-subnav-pill">
                  <i class="fa-solid fa-user-shield"></i> Profile &amp; Security
                </button>
                <button id="tabBtnFeed" type="button" onclick="showSettingsTab('feedSettings'); loadFeedTypes();" class="profiles-subnav-pill active-blue">
                  <i class="fa-solid fa-wheat-awn"></i> Feed Settings
                </button>
                <button id="tabBtnHardware" type="button" onclick="showSettingsTab('hardwareSettings'); loadHardwareSettingsTab();" class="profiles-subnav-pill">
                  <i class="fa-solid fa-microchip"></i> Hardware &amp; Devices <span class="subnav-count-badge amber-badge">3</span>
                </button>
              </div>
              <div class="profiles-subnav-right">
                <span class="profiles-center-meta-pill" style="font-size: 0.78rem;">
                  <i class="fa-solid fa-rotate text-primary"></i> Live Sync: Rate Master DB v4.8 • <strong>AMCU-04 / STK-ONLINE</strong>
                </span>
              </div>
            </div>

            <!-- TAB 1: PROFILE & SECURITY SETTINGS -->
            <div id="profileSettings" class="settings-tab auto-style-224b51 is-hidden">
              <div class="member-directory-card">
                <div class="directory-card-header">
                  <strong class="dir-title"><i class="fa-solid fa-user-gear" style="color: #2563eb;"></i> Center In-Charge Profile &amp; Credentials</strong>
                </div>

                <div class="reg-form-grid-4">
                  <div class="reg-field-group">
                    <label class="reg-label" for="settingsAuthorName">Supervisor Name</label>
                    <input id="settingsAuthorName" class="reg-input-field" placeholder="Rajesh Kumar" />
                  </div>
                  <div class="reg-field-group">
                    <label class="reg-label" for="settingsCenterName">Milk Center Name</label>
                    <input id="settingsCenterName" class="reg-input-field" placeholder="My Milk Centre" />
                  </div>
                  <div class="reg-field-group">
                    <label class="reg-label" for="settingsCenterCode">Center Code</label>
                    <input id="settingsCenterCode" class="reg-input-field" placeholder="A-104" />
                  </div>
                  <div class="reg-field-group">
                    <label class="reg-label" for="settingsPhone">Contact Phone</label>
                    <input id="settingsPhone" class="reg-input-field" placeholder="9876543210" />
                  </div>
                </div>

                <div style="margin-top: 18px; padding-top: 14px; border-top: 1px solid #f1f5f9; display: flex; gap: 10px;">
                  <button type="button" class="btn-primary-subnav" onclick="saveAuthorProfileSettings()">
                    <i class="fa-solid fa-check"></i> Save Profile Details
                  </button>
                </div>
              </div>
            </div>

            <!-- TAB 2: FEED SETTINGS (Matching feed setting.png) -->
            <div id="feedSettings" class="settings-tab auto-style-224b51">
              <!-- Header Bar matching feed setting.png -->
              <div class="profiles-page-header">
                <div class="profiles-title-group">
                  <div class="profiles-title-icon-box" style="background: #2563eb; color: #ffffff;">
                    <i class="fa-solid fa-boxes-stacked"></i>
                  </div>
                  <div>
                    <div style="display: flex; align-items: center; gap: 8px;">
                      <span style="font-size: 0.72rem; font-weight: 700; color: #64748b; letter-spacing: 0.5px;">AMCU INVENTORY MASTER</span>
                      <span class="reg-enrollment-tag" style="background: #e2e8f0; color: #475569;">CATALOG ID #FD-2025</span>
                    </div>
                    <h2 class="profiles-main-title">Configure Feed Types &amp; Center Inventory</h2>
                    <p class="profiles-sub-text">Define cattle feed catalog items, wholesale bag prices, and live in-stock counts. Farmer feed orders automatically validate stock.</p>
                  </div>
                </div>
                <div style="display: flex; gap: 8px;">
                  <button type="button" class="btn-outline-subnav" onclick="exportFeedCatalog()">
                    <i class="fa-solid fa-arrow-up-from-bracket"></i> Export Feed Catalog
                  </button>
                  <button type="button" class="btn-primary-subnav" onclick="downloadInventoryReport()">
                    <i class="fa-solid fa-download"></i> Download Inventory Report
                  </button>
                </div>
              </div>

              <!-- 4 KPI Cards Grid matching feed setting.png -->
              <div class="feed-orders-kpi-grid" style="margin-top: 14px;">
                <div class="feed-kpi-card">
                  <div class="feed-kpi-card-left">
                    <span class="feed-kpi-card-label">FEED STOCK COUNT</span>
                    <div id="feedStockTotalBags" class="feed-kpi-card-val text-navy">185 Bags</div>
                    <div class="feed-kpi-card-sub"><i class="fa-regular fa-circle-check text-success"></i> 3 Types Healthy Stock</div>
                  </div>
                  <div class="feed-kpi-icon-circle blue">
                    <i class="fa-solid fa-box-archive"></i>
                  </div>
                </div>

                <div class="feed-kpi-card">
                  <div class="feed-kpi-card-left">
                    <span class="feed-kpi-card-label">TOTAL STOCK VALUATION</span>
                    <div id="feedStockTotalVal" class="feed-kpi-card-val text-navy">₹2,14,500</div>
                    <div class="feed-kpi-card-sub"><i class="fa-regular fa-credit-card text-primary"></i> Cost Basis @ Center</div>
                  </div>
                  <div class="feed-kpi-icon-circle blue">
                    <i class="fa-solid fa-wallet"></i>
                  </div>
                </div>

                <div class="feed-kpi-card">
                  <div class="feed-kpi-card-left">
                    <span class="feed-kpi-card-label">LOW STOCK TRIGGER</span>
                    <div id="feedStockLowTrigger" class="feed-kpi-card-val text-danger">1 Variety</div>
                    <div class="feed-kpi-card-sub text-danger">⚠ Mineral Mix &lt; 10 Bags</div>
                  </div>
                  <div class="feed-kpi-icon-circle orange">
                    <i class="fa-solid fa-cart-shopping"></i>
                  </div>
                </div>

                <div class="feed-kpi-card">
                  <div class="feed-kpi-card-left">
                    <span class="feed-kpi-card-label">MONTHLY MEMBER LIFT</span>
                    <div id="feedStockMonthlyLift" class="feed-kpi-card-val text-navy">142 Bags</div>
                    <div class="feed-kpi-card-sub"><i class="fa-solid fa-arrow-trend-up text-success"></i> Auto-deducted from cycle</div>
                  </div>
                  <div class="feed-kpi-icon-circle orange">
                    <i class="fa-solid fa-dolly"></i>
                  </div>
                </div>
              </div>

              <!-- Card A: Add New Feed Option & Initial Stock -->
              <div class="member-reg-form-card" style="margin-top: 14px;">
                <div class="reg-form-header">
                  <div class="reg-form-title-left">
                    <span class="reg-plus-badge"><i class="fa-solid fa-plus"></i></span>
                    <strong class="reg-title-text">Card A: Add New Feed Option &amp; Initial Stock</strong>
                  </div>
                  <div class="reg-form-auto-id">
                    <span class="reg-enrollment-tag" style="background: #f1f5f9; color: #475569;">SYSTEM: V4.8-SKU-GEN</span>
                  </div>
                </div>
                <p style="font-size: 0.8rem; color: #64748b; margin: -8px 0 14px 0;">Register new feed variety SKU, set procurement/distributor price, and populate initial warehouse count.</p>

                <div class="reg-form-grid-4">
                  <div class="reg-field-group">
                    <label class="reg-label" for="feed_name">Feed Name *</label>
                    <input id="feed_name" placeholder="e.g. Amul Dan Gold (50kg)" class="reg-input-field" required />
                  </div>
                  <div class="reg-field-group">
                    <label class="reg-label" for="feed_category">Feed Category / Type *</label>
                    <select id="feed_category" class="reg-input-field" title="Select Category">
                      <option value="Pellets">Cattle Feed Pellets</option>
                      <option value="Concentrate">Concentrate Feed</option>
                      <option value="Mineral">Mineral Supplement</option>
                      <option value="Fodder">Dry Fodder / Grass</option>
                    </select>
                  </div>
                  <div class="reg-field-group">
                    <label class="reg-label" for="feed_price">Price / Bag (₹) *</label>
                    <input id="feed_price" type="number" step="0.01" placeholder="1200.00" class="reg-input-field" required />
                  </div>
                  <div class="reg-field-group">
                    <label class="reg-label" for="feed_initial_stock">Initial Stock Bags *</label>
                    <input id="feed_initial_stock" type="number" placeholder="50" class="reg-input-field" value="50" />
                  </div>
                </div>

                <div style="display: flex; align-items: center; justify-content: space-between; margin-top: 14px; padding-top: 12px; border-top: 1px solid #f1f5f9; flex-wrap: wrap; gap: 10px;">
                  <span style="font-size: 0.78rem; color: #64748b;">ⓘ Standard unit packing is calculated per 50kg standard AMCU gunny bag.</span>
                  <button type="button" class="btn-primary-subnav" onclick="addFeedType()">
                    <i class="fa-solid fa-plus"></i> + Add Feed Type to Catalog
                  </button>
                </div>
              </div>

              <!-- Card B: Active Cattle Feed Inventory & Price Master -->
              <div class="member-directory-card" style="margin-top: 18px;">
                <div class="directory-card-header">
                  <div class="directory-title-left">
                    <span class="dir-dot"><i class="fa-solid fa-table-list" style="color: #2563eb;"></i></span>
                    <div>
                      <strong class="dir-title">Card B: Active Cattle Feed Inventory &amp; Price Master</strong>
                      <div style="font-size: 0.78rem; color: #64748b;">High-density live stock manager with inline pricing overrides &amp; low-balance alerts.</div>
                    </div>
                  </div>
                  <div class="directory-toolbar-right">
                    <input type="text" id="feedCatalogSearch" class="dir-search-input" placeholder="Search SKU, feed name..." onkeyup="filterFeedCatalogTable()" />
                    <select id="feedCategoryFilter" class="dir-status-select" onchange="filterFeedCatalogTable()" title="Filter Category">
                      <option value="">All Categories</option>
                      <option value="Pellets">Pellets</option>
                      <option value="Concentrate">Concentrate</option>
                      <option value="Mineral">Mineral Supplement</option>
                    </select>
                    <button type="button" class="btn-dir-refresh" onclick="loadFeedTypes()" title="Refresh Feed Inventory">
                      <i class="fa-solid fa-rotate-right"></i> Refresh
                    </button>
                  </div>
                </div>

                <div class="table-wrap">
                  <table class="enterprise-members-table">
                    <thead>
                      <tr>
                        <th style="width: 100px;">S.NO / ITEM CODE</th>
                        <th style="min-width: 180px;">FEED NAME</th>
                        <th style="width: 140px;">FEED CATEGORY</th>
                        <th style="width: 120px; text-align: right;">PRICE / BAG (₹)</th>
                        <th style="width: 130px; text-align: center;">CURRENT BALANCE STOCK</th>
                        <th style="width: 200px; text-align: center;">QUICK UPDATE STOCK &amp; PRICE</th>
                        <th style="width: 100px; text-align: center;">ACTIONS</th>
                      </tr>
                    </thead>
                    <tbody id="feedTypesTableBody">
                      <tr><td colspan="7" style="text-align: center; padding: 24px; color: #94a3b8;"><i class="fa-solid fa-spinner fa-spin"></i> Loading feed inventory...</td></tr>
                    </tbody>
                  </table>
                </div>

                <!-- Footer Summary Bar matching feed setting.png -->
                <div class="directory-card-footer">
                  <div class="dir-footer-counts">
                    TOTAL ACTIVE VARIETIES: <strong id="feedSummaryVarieties">4 Types</strong>
                    &nbsp;|&nbsp;
                    TOTAL IN-STOCK BAGS: <strong id="feedSummaryBags">185 Bags</strong>
                    &nbsp;|&nbsp;
                    TOTAL FEED INVENTORY VALUE: <strong id="feedSummaryVal">₹2,14,500.00</strong>
                  </div>
                  <div style="display: flex; align-items: center; gap: 8px;">
                    <span style="font-size: 0.78rem; font-weight: 600; color: #475569;">Auto-sync with Milk Ledger:</span>
                    <span class="subnav-count-badge green-badge">ENABLED</span>
                  </div>
                </div>
              </div>

              <!-- Automated Deduction Rule Banner -->
              <div class="ai-banner-card" style="margin-top: 14px; background: #f8fafc; border: 1px solid #e2e8f0;">
                <div class="ai-banner-icon-box green-tint">
                  <i class="fa-solid fa-shield-halved"></i>
                </div>
                <div class="ai-banner-content">
                  <h4 class="ai-banner-title">AMCU Automated Deduction Rule Enforcement</h4>
                  <p class="ai-banner-text">
                    When milk producers purchase feed at Center POS, the bill amount automatically freezes against their running 10-day payment cycle. In-stock balances deduct instantaneously without manual clerk ledger entries.
                  </p>
                </div>
              </div>

              <!-- Fast Keys Footer matching feed setting.png -->
              <div class="enterprise-hotkeys-footer">
                <div class="hotkeys-list">
                  <strong class="hk-title">FAST KEYS:</strong>
                  <span><kbd>F1</kbd> Save Changes</span>
                  <span><kbd>F2</kbd> Run Diagnostics</span>
                  <span><kbd>F3</kbd> Connect COM</span>
                  <span><kbd>F9</kbd> Print Test Slip</span>
                  <span><kbd>F10</kbd> Factory Reset</span>
                </div>
                <div class="hotkeys-status-right">
                  <span>Center: <strong>my milk centre (AMCU-04)</strong></span>
                  <span>•</span>
                  <span><i class="fa-solid fa-circle text-success" style="font-size: 0.6rem;"></i> LIVE CONNECTED</span>
                  <span>•</span>
                  <span>11:45 AM IST</span>
                </div>
              </div>
            </div>

            <!-- TAB 3: HARDWARE & DEVICES (Matching hardware connection.png) -->
            <div id="hardwareSettings" class="settings-tab auto-style-224b51 is-hidden">
              <!-- Header Bar matching hardware connection.png -->
              <div class="profiles-page-header">
                <div class="profiles-title-group">
                  <div class="profiles-title-icon-box" style="background: #eff6ff; color: #2563eb;">
                    <i class="fa-solid fa-network-wired"></i>
                  </div>
                  <div>
                    <div style="font-size: 0.72rem; font-weight: 700; color: #64748b; letter-spacing: 0.5px;">DIAGNOSTIC TERMINAL • AMCU-04 ANAND DAIRY</div>
                    <h2 class="profiles-main-title">Hardware Connection &amp; Diagnostics Hub</h2>
                    <p class="profiles-sub-text">Real-time serial COM port monitoring, ultrasonic milk analyzer calibration, digital weigher scale integration, RFID can scanner sandbox, and thermal slip printer testing.</p>
                  </div>
                </div>
                <div style="display: flex; gap: 8px;">
                  <button type="button" class="btn-outline-subnav" onclick="autoDetectHardwarePorts()">
                    <i class="fa-solid fa-rotate"></i> Auto-Detect Ports
                  </button>
                  <button type="button" class="btn-outline-subnav" onclick="openHardwareGuideModal()">
                    <i class="fa-solid fa-book"></i> Hardware Setup Guide
                  </button>
                  <button type="button" class="btn-primary-subnav" onclick="runFullHardwareDiagnostics()">
                    <i class="fa-solid fa-stethoscope"></i> Run Full Diagnostics
                  </button>
                </div>
              </div>

              <!-- 4 Peripheral Busses matching hardware connection.png -->
              <div class="hw-busses-4grid">
                <!-- Bus 1: Digital Weigher Scale -->
                <div class="hw-bus-card">
                  <div class="hw-bus-header">
                    <span class="hw-bus-title"><i class="fa-solid fa-weight-scale text-primary"></i> Digital Weigher Scale</span>
                    <span class="badge" style="background: #eff6ff; color: #2563eb; font-weight: 700; font-size: 0.7rem; padding: 2px 6px; border-radius: 4px;">• COM1</span>
                  </div>
                  <div class="hw-bus-model">Essae Teraoka WS-820</div>
                  <div class="hw-bus-meta">
                    <span>9600 Baud • STABLE</span>
                    <strong style="color: #0f172a; font-size: 0.95rem;">0.00 kg</strong>
                  </div>
                </div>

                <!-- Bus 2: Thermal Receipt Slip -->
                <div class="hw-bus-card">
                  <div class="hw-bus-header">
                    <span class="hw-bus-title"><i class="fa-solid fa-print text-primary"></i> Thermal Receipt Slip</span>
                    <span class="badge" style="background: #dcfce7; color: #166534; font-weight: 700; font-size: 0.7rem; padding: 2px 6px; border-radius: 4px;">Ready</span>
                  </div>
                  <div class="hw-bus-model">Epson POS-80 Series</div>
                  <div class="hw-bus-meta">
                    <span>USB Emulated COM4</span>
                    <strong style="color: #15803d; font-size: 0.8rem;">Paper 100% OK</strong>
                  </div>
                </div>

                <!-- Bus 3: Milk Analyzer -->
                <div class="hw-bus-card">
                  <div class="hw-bus-header">
                    <span class="hw-bus-title"><i class="fa-solid fa-flask-vial text-warning"></i> Milk Analyzer</span>
                    <span class="badge" style="background: #fef3c7; color: #b45309; font-weight: 700; font-size: 0.7rem; padding: 2px 6px; border-radius: 4px;">Awaiting Port</span>
                  </div>
                  <div class="hw-bus-model">Ekomilk Ultra RS-232</div>
                  <div class="hw-bus-meta">
                    <span>COM3 / Not Found</span>
                    <strong style="color: #dc2626; font-size: 0.8rem;">DISCONNECTED</strong>
                  </div>
                </div>

                <!-- Bus 4: RFID Can Scanner -->
                <div class="hw-bus-card">
                  <div class="hw-bus-header">
                    <span class="hw-bus-title"><i class="fa-solid fa-id-card-clip text-primary"></i> RFID Can Scanner</span>
                    <span class="badge" style="background: #dcfce7; color: #166534; font-weight: 700; font-size: 0.7rem; padding: 2px 6px; border-radius: 4px;">Ready</span>
                  </div>
                  <div class="hw-bus-model">UHF 865-868MHz Scan</div>
                  <div class="hw-bus-meta">
                    <span>HID Keyboard Port</span>
                    <strong style="color: #15803d; font-size: 0.8rem;">Antenna Active</strong>
                  </div>
                </div>
              </div>

              <!-- Automated Diagnostic Findings & Required Actions (3 Issues Detected) -->
              <div style="margin-top: 20px;">
                <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px;">
                  <div style="display: flex; align-items: center; gap: 8px;">
                    <span style="color: #ef4444; font-size: 1rem;">●</span>
                    <strong style="font-size: 1.05rem; color: #0f172a;">Automated Diagnostic Findings &amp; Required Actions</strong>
                    <span class="subnav-count-badge amber-badge" style="background: #fee2e2; color: #b91c1c;">3 Issues Detected</span>
                  </div>
                  <span style="font-size: 0.75rem; color: #64748b;">Scan Timestamp: 11:45:12 IST • <a href="javascript:void(0)" onclick="runFullHardwareDiagnostics()" style="color: #2563eb;">Re-verify Bus</a></span>
                </div>

                <!-- Issue 1: Critical Attention Required -->
                <div class="hw-finding-card critical">
                  <div class="hw-finding-header text-danger">
                    <span><i class="fa-solid fa-circle-exclamation"></i> CRITICAL ATTENTION REQUIRED | Machine: Ultrasonic Milk Analyzer (Ekomilk / Lactoscan)</span>
                    <span>ERR_CODE: AMCU_NO_ANALYZER_PROFILE</span>
                  </div>
                  <h3 class="hw-finding-title">No Active Analyzer Profile Configured</h3>
                  <div class="hw-finding-cols">
                    <div>
                      <div class="hw-finding-col-title">PROBLEM DIAGNOSED</div>
                      <div class="hw-finding-col-text">Milk Hub has no active profile configured to parse incoming RS-232 telemetry. Automatic test calculations will fail to capture Fat, SNF, and Added Water.</div>
                    </div>
                    <div>
                      <div class="hw-finding-col-title">ROOT CAUSE</div>
                      <div class="hw-finding-col-text">No machine profile has been selected or activated for AMCU-04 milk collection centre after terminal reboot or database migration.</div>
                    </div>
                  </div>
                  <div class="hw-finding-actions-row">
                    <div style="font-size: 0.82rem; color: #475569;">
                      <strong>REQUIRED RESOLUTION:</strong> Select your machine model below (Lactoscan, Ekomilk Ultra, Essae, or Universal RS-232) and click 'Activate Preset', or load custom telemetry baud rates.
                    </div>
                    <div style="display: flex; gap: 8px;">
                      <button type="button" class="btn-outline-subnav" onclick="openAnalyzerProfileModal()">Select Model Preset</button>
                      <button type="button" class="btn-primary-subnav" onclick="initializeStandardAnalyzerProfile()">Initialize Standard Profile</button>
                    </div>
                  </div>
                </div>

                <!-- Issue 2: Communication Warning -->
                <div class="hw-finding-card warning">
                  <div class="hw-finding-header text-warning">
                    <span><i class="fa-solid fa-triangle-exclamation"></i> COMMUNICATION WARNING | Machine: Ultrasonic Milk Analyzer</span>
                    <span>ERR_CODE: COM_TELEMETRY_SILENT</span>
                  </div>
                  <h3 class="hw-finding-title">No Analyzer Telemetry Received Yet</h3>
                  <div class="hw-finding-cols">
                    <div>
                      <div class="hw-finding-col-title">PROBLEM DIAGNOSED</div>
                      <div class="hw-finding-col-text">Milk Hub has not received any serial data packets at <code>/api/admin/analyzer/ingest</code> over serial bridge.</div>
                    </div>
                    <div>
                      <div class="hw-finding-col-title">ROOT CAUSE</div>
                      <div class="hw-finding-col-text">The USB-to-RS232 adapter is unplugged, the COM port is not connected in the browser, or the local Python bridge script is not running on Terminal POS-SET-01.</div>
                    </div>
                  </div>
                  <div class="hw-finding-actions-row">
                    <div style="font-size: 0.82rem; color: #475569;">
                      <strong>REQUIRED RESOLUTION:</strong> In Chrome/Edge click 'Connect COM Port' to connect via Web Serial API, OR run <code>python scripts/serial_bridge.py --port COM3</code> in local prompt.
                    </div>
                    <div style="display: flex; gap: 8px;">
                      <button type="button" class="btn-outline-subnav" onclick="testHardwareLoopback()">Test Loopback Packet</button>
                      <button type="button" class="btn-primary-subnav" style="background: #0284c7;" onclick="connectWebSerialPort()">
                        <i class="fa-solid fa-plug"></i> Connect COM Port (Web Serial)
                      </button>
                    </div>
                  </div>
                </div>

                <!-- Issue 3: Data Mapping Advisory -->
                <div class="hw-finding-card advisory">
                  <div class="hw-finding-header text-primary">
                    <span><i class="fa-solid fa-circle-info"></i> DATA MAPPING ADVISORY | Machine: RFID Smart Can Scanner</span>
                    <span>INFO_CODE: RFID_CAN_UNMAPPED_ALL</span>
                  </div>
                  <h3 class="hw-finding-title">No Farmers Have RFID Can Tags Registered</h3>
                  <div class="hw-finding-cols">
                    <div>
                      <div class="hw-finding-col-title">PROBLEM DIAGNOSED</div>
                      <div class="hw-finding-col-text">You have registered farmers in AMCU-04, but none have an RFID tag mapped to their automated can intake container.</div>
                    </div>
                    <div>
                      <div class="hw-finding-col-title">ROOT CAUSE</div>
                      <div class="hw-finding-col-text">RFID card/tag numbers have not been scanned and linked to farmer profiles during onboarding or initial container distribution.</div>
                    </div>
                  </div>
                  <div class="hw-finding-actions-row">
                    <div style="font-size: 0.82rem; color: #475569;">
                      <strong>REQUIRED RESOLUTION:</strong> Use the RFID scanner test tool below to read milk can tag IDs, then link them in Member &amp; Cattle Profiles directory.
                    </div>
                    <div style="display: flex; gap: 8px;">
                      <button type="button" class="btn-outline-subnav" onclick="showSection('authorProfilesSection'); switchProfilesTab('members');">Open Member Directory</button>
                      <button type="button" class="btn-primary-subnav" onclick="testRfidTagScanner()">Test RFID Tag Scanner</button>
                    </div>
                  </div>
                </div>
              </div>

              <!-- Bottom Row: Serial Stream Monitor & Architecture Card matching hardware connection.png -->
              <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 18px;">
                <!-- Col 1: Serial Stream Monitor -->
                <div class="member-directory-card" style="background: #0f172a; border-color: #1e293b; color: #f8fafc;">
                  <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; border-bottom: 1px solid #1e293b; padding-bottom: 8px;">
                    <div style="font-size: 0.85rem; font-weight: 700; color: #38bdf8;">
                      <i class="fa-solid fa-terminal"></i> SERIAL STREAM MONITOR • POS-SET-01
                    </div>
                    <span style="font-family: monospace; font-size: 0.72rem; color: #94a3b8;">COM1: 9600-8-N-1 | COM3: WAITING</span>
                  </div>
                  <div id="hwTerminalBox" class="hw-terminal-box">
                    [11:44:58] INIT_BUS: Scanning USB Hub #04 for FTDI / CH340 chipsets...<br/>
                    [11:45:01] PORT_OPEN: COM1 connected (Scale WS-820) at 9600 bps.<br/>
                    [11:45:02] TELEMETRY_RX (COM1): ST,GS,+0000.00kg<br/>
                    [11:45:05] TELEMETRY_RX (COM1): ST,GS,+0000.00kg<br/>
                    [11:45:08] PORT_ERR: COM3 (Ekomilk) ACK timeout (4000ms). Telemetry bridge silent.<br/>
                    [11:45:10] WARN: Fallback to Manual Analyzer Entry enabled for collection session.<br/>
                    [11:45:12] BUS_IDLE: Awaiting user action [F3] Connect COM Port...
                  </div>
                  <div style="display: flex; align-items: center; justify-content: space-between; margin-top: 12px; font-size: 0.75rem; color: #94a3b8;">
                    <span>ⓘ Press [F2] to clear log &amp; re-initialize hardware handshakes.</span>
                    <div style="display: flex; gap: 8px;">
                      <button type="button" class="btn-outline-subnav" style="background: #1e293b; border-color: #334155; color: #f8fafc;" onclick="clearHardwareTerminalLog()">Clear Buffer</button>
                      <button type="button" class="btn-primary-subnav" onclick="sendHardwareEchoPing()">Send Echo Ping</button>
                    </div>
                  </div>
                </div>

                <!-- Col 2: Verified AMCU Architecture -->
                <div class="member-directory-card">
                  <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; border-bottom: 1px solid #f1f5f9; padding-bottom: 8px;">
                    <div style="font-size: 0.85rem; font-weight: 700; color: #0f172a;">
                      <i class="fa-solid fa-diagram-project" style="color: #2563eb;"></i> Verified AMCU Architecture
                    </div>
                    <span style="font-size: 0.75rem; color: #64748b;">Model: V4.8 Standard</span>
                  </div>
                  <p style="font-size: 0.8rem; color: #64748b; margin-bottom: 12px;">Refer to verified field deployment configuration for physical RS-232, USB and Weighing Scale cable routing.</p>
                  <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 14px; text-align: center;">
                    <div style="display: flex; justify-content: space-around; gap: 10px;">
                      <div style="background: #ffffff; border: 1px solid #cbd5e1; border-radius: 6px; padding: 12px; flex: 1;">
                        <i class="fa-solid fa-flask-vial" style="font-size: 1.5rem; color: #2563eb; margin-bottom: 6px;"></i>
                        <div style="font-size: 0.75rem; font-weight: 700;">Analyzer • RS232 Comm Pinout</div>
                      </div>
                      <div style="background: #ffffff; border: 1px solid #cbd5e1; border-radius: 6px; padding: 12px; flex: 1;">
                        <i class="fa-solid fa-weight-scale" style="font-size: 1.5rem; color: #10b981; margin-bottom: 6px;"></i>
                        <div style="font-size: 0.75rem; font-weight: 700;">Weigher • Platform Load Cell</div>
                      </div>
                    </div>
                  </div>
                  <div style="display: flex; align-items: center; justify-content: space-between; margin-top: 14px; font-size: 0.78rem; color: #475569;">
                    <span><i class="fa-solid fa-circle-check text-success"></i> NDDB / AMUL Standard Certified</span>
                    <span>ISO:9001:2015</span>
                  </div>
                </div>
              </div>

              <!-- Fast Keys Footer matching hardware connection.png -->
              <div class="enterprise-hotkeys-footer">
                <div class="hotkeys-list">
                  <strong class="hk-title">FAST KEYS:</strong>
                  <span><kbd>F1</kbd> Save Changes</span>
                  <span><kbd>F2</kbd> Run Diagnostics</span>
                  <span><kbd>F3</kbd> Connect COM</span>
                  <span><kbd>F9</kbd> Print Test Slip</span>
                  <span><kbd>F10</kbd> Factory Reset</span>
                </div>
                <div class="hotkeys-status-right">
                  <span>Center: <strong>my milk centre (AMCU-04)</strong></span>
                  <span>•</span>
                  <span><i class="fa-solid fa-circle text-success" style="font-size: 0.6rem;"></i> LIVE CONNECTED</span>
                  <span>•</span>
                  <span>11:45 AM IST</span>
                </div>
              </div>
            </div>
          </div>"""

m = re.search(settings_regex, content)
if m:
    content = content[:m.start()] + new_settings_html + content[m.end():]
    print("Replaced authorSettings successfully.")
    with open('frontend/author.html', 'w', encoding='utf-8') as f:
        f.write(content)
else:
    print("authorSettings regex did not match.")
