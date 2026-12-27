# scripts/add_feed_record_tab.py
import re

def update_author_html():
    with open("frontend/author.html", "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Add Record button to Tab Switcher
    old_tabs = """              <button id="btnFeedExcel" type="button" onclick="switchFeedMode('excel')" class="auto-style-3f4995">
                <i class="fa-solid fa-file-excel"></i> Upload Feed Excel
              </button>
            </div>"""

    new_tabs = """              <button id="btnFeedExcel" type="button" onclick="switchFeedMode('excel')" class="auto-style-3f4995">
                <i class="fa-solid fa-file-excel"></i> Upload Feed Excel
              </button>
              <button id="btnFeedRecord" type="button" onclick="switchFeedMode('record')" class="auto-style-3f4995">
                <i class="fa-solid fa-file-invoice-dollar"></i> Record
              </button>
            </div>"""

    if "\r\n" in content:
        old_tabs = old_tabs.replace("\n", "\r\n")
        new_tabs = new_tabs.replace("\n", "\r\n")

    if old_tabs in content:
        content = content.replace(old_tabs, new_tabs, 1)
        print("Added btnFeedRecord to Tab Switcher in author.html")
    else:
        print("Warning: old_tabs not found in author.html")

    # 2. Extract and remove the old Accounting & Compliance Export card from feedDirectCard
    old_export_card = """              <!-- ACCOUNTING & COMPLIANCE EXPORT (Shown only in Direct Entry) -->
              <div class="erp-card auto-style-716ecf auto-style-81fdea">
                <div class="erp-card-title"><i class="fa-solid fa-file-invoice-dollar"></i> Accounting & Compliance Export
                </div>
                <p class="auto-style-3ce189">
                  Export payout data and feed-sale records directly to Zoho Books (CSV) or Tally ERP (XML).
                </p>
                <div class="auto-style-d17a2d">
                  <div>
                    <label class="auto-style-69f164">From Date</label>
                    <input type="date" id="exportFromDate" class="auto-style-9384ee" title="Exportfromdate">
                  </div>
                  <div>
                    <label class="auto-style-69f164">To Date</label>
                    <input type="date" id="exportToDate" class="auto-style-9384ee" title="Exporttodate">
                  </div>
                  <div class="auto-style-618605">
                    <button type="button" onclick="openExportFormatModal('accounting')" class="btn-primary" style="display: inline-flex; align-items: center; gap: 8px; padding: 9px 20px; font-weight: 600;">
                      <i class="fa-solid fa-file-export"></i> Export
                    </button>
                  </div>
                </div>
              </div>"""

    if "\r\n" in content:
        old_export_card = old_export_card.replace("\n", "\r\n")

    if old_export_card in content:
        content = content.replace(old_export_card, "", 1)
        print("Removed old duplicate accounting card from feedDirectCard")
    else:
        print("Warning: old_export_card not found directly in feedDirectCard")

    # 3. Create the feedRecordCard right after feedDirectCard (or before rate section)
    # Locate end of feed section: </div>\n          </div>\n\n          <div id="rate"
    end_of_feed = '            </div>\n          </div>\n\n          <div id="rate"'
    end_of_feed_crlf = '            </div>\r\n          </div>\r\n\r\n          <div id="rate"'

    record_card_html = """            <!-- RECORD & COMPLIANCE EXPORT PANEL -->
            <div id="feedRecordCard" class="erp-card auto-style-fa873c" style="display: none;">
              <!-- ACCOUNTING & COMPLIANCE EXPORT -->
              <div class="erp-card auto-style-716ecf auto-style-81fdea" style="margin-bottom: 20px;">
                <div class="erp-card-title">
                  <i class="fa-solid fa-file-invoice-dollar"></i> Accounting &amp; Compliance Export
                </div>
                <p class="auto-style-3ce189">
                  Export payout data and feed-sale records directly to Zoho Books (CSV) or Tally ERP (XML).
                </p>
                <div class="auto-style-d17a2d">
                  <div>
                    <label class="auto-style-69f164">From Date</label>
                    <input type="date" id="exportFromDate" class="auto-style-9384ee" title="Exportfromdate">
                  </div>
                  <div>
                    <label class="auto-style-69f164">To Date</label>
                    <input type="date" id="exportToDate" class="auto-style-9384ee" title="Exporttodate">
                  </div>
                  <div class="auto-style-618605">
                    <button type="button" onclick="openExportFormatModal('accounting')" class="btn-primary" style="display: inline-flex; align-items: center; gap: 8px; padding: 9px 20px; font-weight: 600;">
                      <i class="fa-solid fa-file-export"></i> Export
                    </button>
                  </div>
                </div>
              </div>

              <!-- FEED & SALES RECORD HISTORY TABLE -->
              <div class="erp-card auto-style-81fdea">
                <div class="auto-style-3cbb25 feed-entries-header">
                  <div>
                    <div class="erp-card-title feed-entries-title">
                      <i class="fa-solid fa-clock-rotate-left"></i> Feed &amp; Sales Records
                    </div>
                    <small style="color: #64748b;">Historical log of member feed deductions and retail sales.</small>
                  </div>
                  <button type="button" class="btn-outline btn-refresh-sm" onclick="loadRecentFeed()">
                    <i class="fa-solid fa-rotate-right"></i> Refresh
                  </button>
                </div>
                <div class="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Time</th>
                        <th>User ID</th>
                        <th>Name</th>
                        <th>Feed Type</th>
                        <th>Quantity</th>
                        <th>Amount</th>
                        <th>Invoice</th>
                      </tr>
                    </thead>
                    <tbody id="feedRecordHistoryTable">
                      <tr><td colspan="7" class="table-empty-feed">Loading feed records...</td></tr>
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </div>\n\n          <div id="rate" """

    if end_of_feed_crlf in content:
        content = content.replace(end_of_feed_crlf, record_card_html.replace("\n", "\r\n"), 1)
        print("Inserted feedRecordCard into author.html (CRLF)")
    elif end_of_feed in content:
        content = content.replace(end_of_feed, record_card_html, 1)
        print("Inserted feedRecordCard into author.html (LF)")
    else:
        print("Warning: end_of_feed pattern not found in author.html")

    with open("frontend/author.html", "w", encoding="utf-8") as f:
        f.write(content)
    print("Updated author.html successfully")

def update_script_js():
    with open("frontend/script.js", "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Update switchFeedMode
    old_switch = """function switchFeedMode(mode) {
  const excelCard = document.getElementById("feedExcelCard");
  const directCard = document.getElementById("feedDirectCard");
  const ordersCard = document.getElementById("feedOrdersCard");
  const btnDirect = document.getElementById("btnFeedDirect");
  const btnOrders = document.getElementById("btnFeedOrders");
  const btnExcel = document.getElementById("btnFeedExcel");"""

    new_switch = """function switchFeedMode(mode) {
  const excelCard = document.getElementById("feedExcelCard");
  const directCard = document.getElementById("feedDirectCard");
  const ordersCard = document.getElementById("feedOrdersCard");
  const recordCard = document.getElementById("feedRecordCard");
  const btnDirect = document.getElementById("btnFeedDirect");
  const btnOrders = document.getElementById("btnFeedOrders");
  const btnExcel = document.getElementById("btnFeedExcel");
  const btnRecord = document.getElementById("btnFeedRecord");"""

    if "\r\n" in content:
        old_switch = old_switch.replace("\n", "\r\n")
        new_switch = new_switch.replace("\n", "\r\n")

    if old_switch in content:
        content = content.replace(old_switch, new_switch, 1)

    # Update the logic inside switchFeedMode
    old_logic = """  if (mode === 'orders') {
    if (ordersCard) ordersCard.style.display = "block";
    if (excelCard) excelCard.style.display = "none";
    if (directCard) directCard.style.display = "none";
    setActive(btnOrders);
    setInactive(btnDirect);
    setInactive(btnExcel);
    loadAdminFeedOrders();
  } else if (mode === 'excel') {
    if (ordersCard) ordersCard.style.display = "none";
    if (excelCard) excelCard.style.display = "block";
    if (directCard) directCard.style.display = "none";
    setActive(btnExcel);
    setInactive(btnDirect);
    setInactive(btnOrders);
  } else {
    if (ordersCard) ordersCard.style.display = "none";
    if (excelCard) excelCard.style.display = "none";
    if (directCard) directCard.style.display = "block";
    setActive(btnDirect);
    setInactive(btnExcel);
    setInactive(btnOrders);
    if (typeof loadRecentFeed === "function") loadRecentFeed();
  }"""

    new_logic = """  [excelCard, directCard, ordersCard, recordCard].forEach(c => {
    if (c) c.style.display = "none";
  });
  [btnDirect, btnOrders, btnExcel, btnRecord].forEach(b => setInactive(b));

  if (mode === 'orders') {
    if (ordersCard) ordersCard.style.display = "block";
    setActive(btnOrders);
    loadAdminFeedOrders();
  } else if (mode === 'excel') {
    if (excelCard) excelCard.style.display = "block";
    setActive(btnExcel);
  } else if (mode === 'record') {
    if (recordCard) recordCard.style.display = "block";
    setActive(btnRecord);
    // Auto-fill dates if empty
    const fromEl = document.getElementById("exportFromDate");
    const toEl = document.getElementById("exportToDate");
    const today = new Date();
    if (fromEl && !fromEl.value) {
      const firstDay = new Date(today.getFullYear(), today.getMonth(), 1);
      fromEl.value = firstDay.toISOString().split("T")[0];
    }
    if (toEl && !toEl.value) {
      toEl.value = today.toISOString().split("T")[0];
    }
    if (typeof loadRecentFeed === "function") loadRecentFeed();
  } else {
    if (directCard) directCard.style.display = "block";
    setActive(btnDirect);
    if (typeof loadRecentFeed === "function") loadRecentFeed();
  }"""

    if "\r\n" in content:
        old_logic = old_logic.replace("\n", "\r\n")
        new_logic = new_logic.replace("\n", "\r\n")

    if old_logic in content:
        content = content.replace(old_logic, new_logic, 1)
        print("Updated switchFeedMode logic in script.js")

    # 2. Update loadRecentFeed to populate feedRecordHistoryTable too
    old_lrf = 'const tbody = document.getElementById("feedHistoryTable");\n  if (!tbody) return;'
    old_lrf_crlf = 'const tbody = document.getElementById("feedHistoryTable");\r\n  if (!tbody) return;'

    new_lrf = """const tbody = document.getElementById("feedHistoryTable");
  const recordTbody = document.getElementById("feedRecordHistoryTable");
  if (!tbody && !recordTbody) return;"""

    if old_lrf_crlf in content:
        content = content.replace(old_lrf_crlf, new_lrf.replace("\n", "\r\n"), 1)
        print("Updated loadRecentFeed check in script.js (CRLF)")
    elif old_lrf in content:
        content = content.replace(old_lrf, new_lrf, 1)
        print("Updated loadRecentFeed check in script.js (LF)")

    # Also update tbody.innerHTML assignment in loadRecentFeed
    old_inner = "tbody.innerHTML = res.data.map(r => {"
    new_inner = """const htmlContent = res.data.map(r => {"""
    old_inner_end = '}).join("");\n      } else {'
    old_inner_end_crlf = '}).join("");\r\n      } else {'
    new_inner_end = """}).join("");
        if (tbody) tbody.innerHTML = htmlContent;
        if (recordTbody) recordTbody.innerHTML = htmlContent;
      } else {"""

    if old_inner in content and (old_inner_end in content or old_inner_end_crlf in content):
        content = content.replace(old_inner, new_inner, 1)
        if old_inner_end_crlf in content:
            content = content.replace(old_inner_end_crlf, new_inner_end.replace("\n", "\r\n"), 1)
        else:
            content = content.replace(old_inner_end, new_inner_end, 1)
        print("Updated loadRecentFeed to populate both tables!")

    with open("frontend/script.js", "w", encoding="utf-8") as f:
        f.write(content)
    print("Updated script.js successfully")

if __name__ == "__main__":
    update_author_html()
    update_script_js()
