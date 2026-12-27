import sys
sys.stdout.reconfigure(encoding='utf-8')

with open('frontend/user.html', 'r', encoding='utf-8') as f:
    text = f.read()

target_sidebar = """            <span class="sidebar-nav-item" onclick="showUserSection('userDisputesSection'); loadUserDisputes();">
              <i class="fa-solid fa-triangle-exclamation icon-disputes"></i> Disputes
            </span>
            <span class="sidebar-nav-item" onclick="showUserSection('userRateSection'); loadUserRateChart('Cow'); loadPeerMetrics();">
              <i class="fa-solid fa-table-list"></i> Rate Chart & Trends
            </span>
            <span class="sidebar-nav-item" onclick="showUserSection('aiInsightsSection'); loadFarmerInsights();">"""

replacement_sidebar = """            <span class="sidebar-nav-item" onclick="showUserSection('userDisputesSection'); loadUserDisputes();">
              <i class="fa-solid fa-triangle-exclamation icon-disputes"></i> Disputes
            </span>
            <span class="sidebar-nav-item" onclick="showUserSection('aiInsightsSection'); loadFarmerInsights();">"""

target_section = """          <!-- RATE CHART & TRENDS SECTION -->
          <div id="userRateSection" class="section">
            <!-- Comparison Benchmark Row -->
            <div class="home-overview-grid auto-style-ac996d">
              <div class="overview-box auto-style-32b887">
                <div class="overview-box-title auto-style-295130">My Average FAT (This Month)</div>
                <div class="overview-box-value auto-style-606364" id="myAvgFatVal">0.00%</div>
                <div class="overview-box-subtitle auto-style-f8e506" id="peerAvgFatVal">Center Avg: 0.00%</div>
              </div>
              <div class="overview-box auto-style-eef8ed">
                <div class="overview-box-title auto-style-295130">My Average SNF (This Month)</div>
                <div class="overview-box-value auto-style-606364" id="myAvgSnfVal">0.00%</div>
                <div class="overview-box-subtitle auto-style-f8e506" id="peerAvgSnfVal">Center Avg: 0.00%</div>
              </div>
            </div>

            <!-- SVG Quality Trend Line Chart -->
            <div class="erp-card auto-style-7002f9">
              <div class="erp-card-title"><i class="fa-solid fa-chart-line icon-rate"></i> Quality Trend Chart (Latest 10 Deliveries)</div>
              <p class="auto-style-3ce189">Historical look at FAT % (blue line) and SNF % (green line) over your daily milk collection sessions.</p>
              <div id="qualityChartContainer" class="auto-style-375776">
                <svg id="trendSvg" width="100%" height="220" viewBox="0 0 600 220" class="auto-style-a07aac"></svg>
              </div>
            </div>

            <!-- Rate Chart Slabs Table -->
            <div class="erp-card">
              <div class="auto-style-833b64">
                <div class="erp-card-title auto-style-46dcee"><i class="fa-solid fa-table-list"></i> Rate Chart Slabs</div>
                <div class="auto-style-f8a59a">
                  <button id="btnRateCow" type="button" class="btn-outline auto-style-f0cd48" onclick="loadUserRateChart('Cow')" title="Btnratecow">Cow</button>
                  <button id="btnRateBuffalo" type="button" class="btn-outline auto-style-f61b23" onclick="loadUserRateChart('Buffalo')" title="Btnratebuffalo">Buffalo</button>
                </div>
              </div>
              <div class="table-wrap">
                <table>
                  <thead>
                    <tr class="auto-style-ec4d95">
                      <th>TS Min (%)</th>
                      <th>TS Max (%)</th>
                      <th>Price Per KG FAT (₹)</th>
                      <th>Rate Increment (₹)</th>
                    </tr>
                  </thead>
                  <tbody id="userRateTableBody">
                    <tr><td colspan="4">Select Cow or Buffalo to display slab parameters.</td></tr>
                  </tbody>
                </table>
              </div>
            </div>
          </div>"""

all_ok = True
for target, replacement, desc in [(target_sidebar, replacement_sidebar, "sidebar nav"), (target_section, "", "userRateSection content")]:
    if target in text:
        text = text.replace(target, replacement, 1)
        print(f"[OK] Replaced {desc} (LF)")
    elif target.replace('\n', '\r\n') in text:
        text = text.replace(target.replace('\n', '\r\n'), replacement.replace('\n', '\r\n'), 1)
        print(f"[OK] Replaced {desc} (CRLF)")
    else:
        print(f"[FAIL] Could not find {desc}")
        all_ok = False

if all_ok:
    with open('frontend/user.html', 'w', encoding='utf-8') as f:
        f.write(text)
    print("frontend/user.html successfully updated! Removed Rate Chart & Trends.")
else:
    print("Aborting update to frontend/user.html.")
