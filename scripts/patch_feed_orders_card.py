with open('frontend/author.html', 'r', encoding='utf-8') as f:
    content = f.read()

import re

# Patch feedOrdersCard
feed_orders_regex = r'<div id="feedOrdersCard"[\s\S]*?(?=<div id="feedExcelCard")'

new_feed_orders_html = """<div id="feedOrdersCard" class="erp-card auto-style-7201ee">
              <!-- 4 KPI Cards Grid matching feed order.png -->
              <div class="feed-orders-kpi-grid">
                <!-- Card 1: PENDING REVIEW -->
                <div class="feed-kpi-card">
                  <div class="feed-kpi-card-left">
                    <span class="feed-kpi-card-label">PENDING REVIEW</span>
                    <div id="feedKpiPendingOrders" class="feed-kpi-card-val text-warning">3 Orders</div>
                    <div class="feed-kpi-card-sub">Est. value <span id="feedKpiPendingVal">₹7,400.00</span></div>
                  </div>
                  <div class="feed-kpi-icon-circle orange">
                    <i class="fa-regular fa-clock"></i>
                  </div>
                </div>

                <!-- Card 2: APPROVED TODAY -->
                <div class="feed-kpi-card">
                  <div class="feed-kpi-card-left">
                    <span class="feed-kpi-card-label">APPROVED TODAY</span>
                    <div id="feedKpiApprovedOrders" class="feed-kpi-card-val text-success">12 Orders</div>
                    <div class="feed-kpi-card-sub">Dispatched <span id="feedKpiApprovedBags">24 Bags</span></div>
                  </div>
                  <div class="feed-kpi-icon-circle green">
                    <i class="fa-regular fa-circle-check"></i>
                  </div>
                </div>

                <!-- Card 3: READY FOR COLLECTION -->
                <div class="feed-kpi-card">
                  <div class="feed-kpi-card-left">
                    <span class="feed-kpi-card-label">READY FOR COLLECTION</span>
                    <div id="feedKpiReadyBags" class="feed-kpi-card-val text-primary">18 Bags</div>
                    <div class="feed-kpi-card-sub">Awaiting Route 01, 02 pickup</div>
                  </div>
                  <div class="feed-kpi-icon-circle blue">
                    <i class="fa-solid fa-box-open"></i>
                  </div>
                </div>

                <!-- Card 4: MILK LEDGER DEDUCTIONS -->
                <div class="feed-kpi-card">
                  <div class="feed-kpi-card-left">
                    <span class="feed-kpi-card-label">MILK LEDGER DEDUCTIONS</span>
                    <div id="feedKpiLedgerDeductions" class="feed-kpi-card-val text-navy">₹42,800.00</div>
                    <div class="feed-kpi-card-sub">Cycle Nov 01–10 Active</div>
                  </div>
                  <div class="feed-kpi-icon-circle slate">
                    <i class="fa-solid fa-wallet"></i>
                  </div>
                </div>
              </div>

              <!-- Main Orders Card Header -->
              <div class="auto-style-3cbb25" style="border-top: 1px solid #f1f5f9; padding-top: 16px;">
                <div>
                  <div class="erp-card-title auto-style-8f2f77">
                    <i class="fa-solid fa-cart-shopping auto-style-2692b5"></i> Incoming Member Feed Orders
                  </div>
                  <small class="auto-style-d114d3">Review orders placed by suppliers directly from their mobile dairy member app.</small>
                </div>
                <div class="auto-style-877e9a">
                  <select id="feedOrderStatusFilter" onchange="loadAdminFeedOrders()" class="auto-style-00fb3a" title="Filter feed orders by status" aria-label="Filter feed orders by status">
                    <option value="PENDING" selected>Pending Review</option>
                    <option value="APPROVED">Approved Orders</option>
                    <option value="REJECTED">Rejected Orders</option>
                    <option value="CANCELLED">Cancelled</option>
                    <option value="">All Orders</option>
                  </select>
                  <input type="text" id="feedOrderSearchInput" placeholder="Search Member / Order #..." onkeyup="filterAdminFeedOrders()" class="dir-search-input" style="width: 200px;" />
                  <button type="button" class="btn-outline auto-style-286102" onclick="loadAdminFeedOrders()">
                    <i class="fa-solid fa-rotate-right"></i> Refresh
                  </button>
                  <button type="button" class="btn-outline btn-recent-entries" onclick="switchFeedMode('direct')">
                    <i class="fa-solid fa-clock-rotate-left"></i> View Recent Entries
                  </button>
                </div>
              </div>

              <div class="table-wrap">
                <table class="auto-style-630943">
                  <thead>
                    <tr class="auto-style-c91e4d">
                      <th class="auto-style-443643">Order #</th>
                      <th class="auto-style-443643">Member (ID &amp; Name)</th>
                      <th class="auto-style-443643">Feed Variety</th>
                      <th class="auto-style-a4191f">Quantity (Bags)</th>
                      <th class="auto-style-d56797">Estimated Value</th>
                      <th class="auto-style-443643">Member Note</th>
                      <th class="auto-style-a4191f">Status</th>
                      <th class="auto-style-443643">Order Date</th>
                      <th class="auto-style-a4191f">Action</th>
                    </tr>
                  </thead>
                  <tbody id="adminFeedOrdersTable">
                    <tr><td colspan="9" class="auto-style-a92729">Loading feed orders...</td></tr>
                  </tbody>
                </table>
              </div>

              <!-- Footer Summary Matching feed order.png -->
              <div style="display: flex; align-items: center; justify-content: space-between; padding-top: 14px; margin-top: 14px; border-top: 1px solid #f1f5f9; font-size: 0.85rem; color: #64748b; flex-wrap: wrap; gap: 10px;">
                <div>
                  Showing <span id="feedOrderCountPending" style="font-weight: 700; color: #0f172a;">3 pending</span> and <span id="feedOrderCountProcessed" style="font-weight: 700; color: #0f172a;">1 processed</span> entry (Total 4)
                </div>
                <div style="color: #166534; font-size: 0.82rem; font-weight: 600;">
                  <i class="fa-solid fa-circle-check"></i> All approved feed deductions are instantly debited in forthcoming Milk Settlement Ledger
                </div>
              </div>

              <!-- Bottom Hotkeys Bar Matching feed order.png -->
              <div class="enterprise-hotkeys-footer" style="margin-top: 16px;">
                <div class="hotkeys-list">
                  <strong class="hk-title">HOTKEYS:</strong>
                  <span><kbd>F2</kbd> Fast Feed Entry</span>
                  <span><kbd>F3</kbd> Member Search</span>
                  <span><kbd>F4</kbd> Switch Views</span>
                  <span><kbd>F5</kbd> Refresh</span>
                  <span><kbd>F9</kbd> Print Slip</span>
                  <span><kbd>F10</kbd> Tally Sync</span>
                </div>
                <div class="hotkeys-status-right">
                  <span><i class="fa-solid fa-circle text-success" style="font-size: 0.6rem;"></i> Database Connected (12ms)</span>
                  <span>•</span>
                  <span>Member App Sync: <strong>Active</strong></span>
                  <span>•</span>
                  <span>Thermal Printer: <strong>EPSON TM-T82II (Online)</strong></span>
                </div>
              </div>
            </div>"""

m = re.search(feed_orders_regex, content)
if m:
    content = content[:m.start()] + new_feed_orders_html + content[m.end():]
    print("Replaced feedOrdersCard successfully.")
    with open('frontend/author.html', 'w', encoding='utf-8') as f:
        f.write(content)
else:
    print("feedOrdersCard regex did not match.")
