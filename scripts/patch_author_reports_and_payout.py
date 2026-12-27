import re

with open('frontend/author.html', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update reportSection
report_regex = r'<div id="reportSection" class="section">[\s\S]*?(?=\n\s*<div id="authorPassbookSection")'

new_report_html = """<div id="reportSection" class="section auto-style-93b8ea">
            <!-- Header Bar matching report.png -->
            <div class="profiles-page-header">
              <div class="profiles-title-group">
                <div class="profiles-title-icon-box" style="background: #eff6ff; color: #2563eb;">
                  <i class="fa-solid fa-file-waveform"></i>
                </div>
                <div>
                  <h2 class="profiles-main-title">Report Dashboard</h2>
                  <p class="profiles-sub-text">Generate and filter comprehensive collection and feed reports.</p>
                </div>
              </div>
            </div>

            <!-- Filter Parameters Card matching report.png -->
            <div class="member-reg-form-card" style="margin-top: 16px;">
              <div class="reg-form-header">
                <div class="reg-form-title-left">
                  <span class="reg-plus-badge" style="background: #2563eb;"><i class="fa-solid fa-filter"></i></span>
                  <strong class="reg-title-text">Filter Parameters</strong>
                </div>
                <div class="reg-form-auto-id">
                  <span class="reg-enrollment-tag" style="background: #f1f5f9; color: #475569;">Shift &amp; Date Selection</span>
                </div>
              </div>

              <div class="reg-form-grid-4">
                <div class="reg-field-group">
                  <label class="reg-label" for="fromDate"><i class="fa-regular fa-calendar-days"></i> FROM DATE</label>
                  <input type="date" id="fromDate" title="From Date" class="reg-input-field" />
                </div>
                <div class="reg-field-group">
                  <label class="reg-label" for="toDate"><i class="fa-regular fa-calendar-days"></i> TO DATE</label>
                  <input type="date" id="toDate" title="To Date" class="reg-input-field" />
                </div>
                <div class="reg-field-group">
                  <label class="reg-label" for="reportShift"><i class="fa-regular fa-clock"></i> SHIFT / TIME</label>
                  <select id="reportShift" class="reg-input-field" title="Shift Selection">
                    <option value="both" selected>Both (AM &amp; PM)</option>
                    <option value="AM">Morning (AM)</option>
                    <option value="PM">Evening (PM)</option>
                  </select>
                </div>
                <div class="reg-field-group">
                  <label class="reg-label" for="reportUserId"><i class="fa-regular fa-user"></i> USER ID (OPTIONAL)</label>
                  <input type="text" id="reportUserId" placeholder="Enter User ID" class="reg-input-field" />
                </div>
              </div>

              <div style="display: flex; gap: 12px; margin-top: 18px; padding-top: 14px; border-top: 1px solid #f1f5f9;">
                <button type="button" onclick="loadMilkReport()" class="btn-rfid-submit" style="background: #2563eb;">
                  <i class="fa-solid fa-droplet"></i> Milk Report
                </button>
                <button type="button" onclick="loadFeedReport()" class="btn-rfid-submit" style="background: #d97706;">
                  <i class="fa-solid fa-wheat-awn"></i> Feed Report
                </button>
              </div>
            </div>

            <!-- Empty State Card matching report.png -->
            <div id="reportEmptyPlaceholder" class="member-directory-card" style="text-align: center; padding: 60px 20px; margin-top: 20px;">
              <div style="width: 56px; height: 56px; border-radius: 50%; background: #eff6ff; color: #2563eb; display: inline-flex; align-items: center; justify-content: center; font-size: 1.6rem; margin-bottom: 14px;">
                <i class="fa-solid fa-file-waveform"></i>
              </div>
              <h3 style="font-size: 1.15rem; font-weight: 700; color: #0f172a; margin-bottom: 6px;">No Report Generated Yet</h3>
              <p style="color: #64748b; font-size: 0.88rem; max-width: 480px; margin: 0 auto;">Select your date filters and click either <strong>Milk Report</strong> or <strong>Feed Report</strong> to display data.</p>
            </div>

            <!-- Milk Report Table -->
            <div id="authorMilkReportContainer" class="auto-style-93b8ea is-hidden" style="margin-top: 20px;">
              <div class="member-directory-card">
                <div class="directory-card-header">
                  <div class="directory-title-left">
                    <span class="dir-dot"><i class="fa-solid fa-droplet" style="color: #0284c7;"></i></span>
                    <strong class="dir-title">Detailed Milk Report</strong>
                    <span id="milkReportMetaBadge" class="dir-count-badge" style="display: none;"></span>
                  </div>
                  <div class="directory-toolbar-right">
                    <button type="button" onclick="printDetailedMilkReport()" class="btn-outline-subnav">
                      <i class="fa-solid fa-print"></i> Print
                    </button>
                    <button type="button" onclick="openExportFormatModal('detailed_milk')" class="btn-outline-subnav">
                      <i class="fa-solid fa-file-export"></i> Export
                    </button>
                  </div>
                </div>
                <div class="table-wrap">
                  <table class="enterprise-members-table">
                    <thead id="milkReportThead">
                      <tr>
                        <th style="width: 60px;">S.No</th>
                        <th>ID</th>
                        <th>Name</th>
                        <th>Shift</th>
                        <th>Qty (L)</th>
                        <th>Fat (%)</th>
                        <th>SNF (%)</th>
                        <th>Rate / L</th>
                        <th>Amount (₹)</th>
                      </tr>
                    </thead>
                    <tbody id="milkReportTable">
                      <tr>
                        <td colspan="9" style="text-align: center; color: #64748b; padding: 24px;">Select Date and Shift, then click Milk Report</td>
                      </tr>
                    </tbody>
                    <tfoot id="milkReportTfoot">
                      <tr style="background: #f8fafc; font-weight: 700;">
                        <th colspan="4" style="text-align: right; padding: 12px 14px;">Grand Total</th>
                        <th id="grandQty" style="padding: 12px 14px;">0.00</th>
                        <th id="grandAvgFat" style="padding: 12px 14px;">-</th>
                        <th id="grandAvgSnf" style="padding: 12px 14px;">-</th>
                        <th style="padding: 12px 14px;">-</th>
                        <th id="grandAmt" style="padding: 12px 14px; color: #059669;">₹0.00</th>
                      </tr>
                    </tfoot>
                  </table>
                </div>
              </div>
            </div>

            <!-- Feed Report Table -->
            <div id="authorFeedReportContainer" class="auto-style-93b8ea is-hidden" style="margin-top: 20px;">
              <div class="member-directory-card">
                <div class="directory-card-header">
                  <div class="directory-title-left">
                    <span class="dir-dot"><i class="fa-solid fa-wheat-awn" style="color: #d97706;"></i></span>
                    <strong class="dir-title">Detailed Feed Sales Report</strong>
                  </div>
                </div>
                <div class="table-wrap">
                  <table class="enterprise-members-table">
                    <thead>
                      <tr>
                        <th>User ID</th>
                        <th>Name</th>
                        <th>Date</th>
                        <th>Total Quantity</th>
                        <th>Total Amount</th>
                      </tr>
                    </thead>
                    <tbody id="feedReportTable">
                      <tr>
                        <td colspan="5" style="text-align: center; color: #64748b; padding: 24px;">No Data</td>
                      </tr>
                    </tbody>
                    <tfoot>
                      <tr style="background: #f8fafc; font-weight: 700;">
                        <th colspan="3" style="text-align: right; padding: 12px 14px;">Grand Total</th>
                        <th id="feedGrandQty" style="padding: 12px 14px;">0</th>
                        <th id="feedGrandAmt" style="padding: 12px 14px; color: #059669;">₹0.00</th>
                      </tr>
                    </tfoot>
                  </table>
                </div>
              </div>
            </div>
          </div>"""

m = re.search(report_regex, content)
if m:
    content = content[:m.start()] + new_report_html + content[m.end():]
    print("Replaced reportSection successfully.")
else:
    print("reportSection regex did not match.")

with open('frontend/author.html', 'w', encoding='utf-8') as f:
    f.write(content)
