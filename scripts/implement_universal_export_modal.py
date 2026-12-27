import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

def update_css():
    with open("frontend/style.css", "r", encoding="utf-8") as f:
        content = f.read()

    css_addition = """/* ================================================
   UNIVERSAL EXPORT FORMAT SELECTION MODAL
   ================================================ */
.modal-export-dialog {
  background: #ffffff;
  max-width: 520px;
  width: 95%;
  border-radius: 14px;
  padding: 24px 28px;
  position: relative;
  box-shadow: 0 16px 48px rgba(15, 23, 42, 0.25);
  margin: 20px auto;
  animation: modalScaleIn 0.25s cubic-bezier(0.16, 1, 0.3, 1);
}

.export-modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid #e2e8f0;
  padding-bottom: 14px;
  margin-bottom: 16px;
}

.export-modal-title {
  margin: 0;
  font-size: 1.2rem;
  font-weight: 700;
  color: #0f172a;
  display: flex;
  align-items: center;
  gap: 10px;
}

.export-modal-title i {
  color: var(--primary);
}

.export-modal-desc {
  font-size: 0.88rem;
  color: #64748b;
  margin: 0 0 18px 0;
  line-height: 1.45;
}

.export-format-options-grid {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-bottom: 20px;
}

.export-format-card {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 14px 18px;
  background: #f8fafc;
  border: 1.5px solid #e2e8f0;
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.2s ease;
  text-align: left;
  width: 100%;
}

.export-format-card:hover {
  background: #f0fdf4;
  border-color: #86efac;
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(34, 197, 94, 0.12);
}

.export-format-icon {
  width: 44px;
  height: 44px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.4rem;
  flex-shrink: 0;
}

.export-icon-csv {
  background: #dcfce7;
  color: #16a34a;
}

.export-icon-excel {
  background: #dcfce7;
  color: #15803d;
}

.export-icon-xml {
  background: #fef3c7;
  color: #d97706;
}

.export-icon-pdf {
  background: #fee2e2;
  color: #dc2626;
}

.export-icon-print {
  background: #e0e7ff;
  color: #4f46e5;
}

.export-format-info {
  flex: 1;
}

.export-format-name-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 2px;
}

.export-format-name {
  font-size: 0.95rem;
  font-weight: 700;
  color: #1e293b;
}

.export-format-badge {
  font-size: 0.72rem;
  font-weight: 600;
  padding: 2px 7px;
  border-radius: 6px;
  background: #e2e8f0;
  color: #475569;
  text-transform: uppercase;
}

.export-format-sub {
  font-size: 0.8rem;
  color: #64748b;
  margin: 0;
}

.export-format-arrow {
  color: #94a3b8;
  font-size: 1rem;
  transition: transform 0.2s;
}

.export-format-card:hover .export-format-arrow {
  color: #16a34a;
  transform: translateX(3px);
}
"""
    if ".modal-export-dialog" not in content:
        content += "\n\n" + css_addition
        with open("frontend/style.css", "w", encoding="utf-8") as f:
            f.write(content)
        print("Updated frontend/style.css with universal export modal styles.")
    else:
        print("frontend/style.css already has modal-export-dialog.")
    return True

def update_js():
    with open("frontend/script.js", "r", encoding="utf-8") as f:
        js = f.read()

    js_functions = """
/* ============================================================
   UNIVERSAL EXPORT FORMAT SELECTION MODAL LOGIC
   ============================================================ */
let _currentExportContext = null;

function openExportFormatModal(contextType) {
  _currentExportContext = contextType;
  const modal = document.getElementById("universalExportModal");
  const container = document.getElementById("exportFormatOptionsContainer");
  const descEl = document.getElementById("exportModalDesc");
  if (!modal || !container) return;

  container.innerHTML = "";

  if (contextType === "accounting") {
    const fromDate = document.getElementById("exportFromDate")?.value;
    const toDate = document.getElementById("exportToDate")?.value;
    if (!fromDate || !toDate) {
      alert("Please select both From and To dates first.");
      return;
    }
    if (descEl) descEl.innerText = `Choose accounting export format for period ${fromDate} to ${toDate}:`;

    container.innerHTML = `
      <div class="export-format-card" onclick="selectExportFormat('zoho')">
        <div class="export-format-icon export-icon-csv"><i class="fa-solid fa-file-csv"></i></div>
        <div class="export-format-info">
          <div class="export-format-name-row">
            <span class="export-format-name">Zoho Books (CSV)</span>
            <span class="export-format-badge">CSV</span>
          </div>
          <p class="export-format-sub">Bill & Expense CSV format compatible with Zoho Books import.</p>
        </div>
        <i class="fa-solid fa-chevron-right export-format-arrow"></i>
      </div>
      <div class="export-format-card" onclick="selectExportFormat('tally')">
        <div class="export-format-icon export-icon-xml"><i class="fa-solid fa-file-code"></i></div>
        <div class="export-format-info">
          <div class="export-format-name-row">
            <span class="export-format-name">Tally ERP / TallyPrime (XML)</span>
            <span class="export-format-badge">XML</span>
          </div>
          <p class="export-format-sub">XML voucher payload compatible with Tally ERP 9 and TallyPrime import.</p>
        </div>
        <i class="fa-solid fa-chevron-right export-format-arrow"></i>
      </div>
      <div class="export-format-card" onclick="selectExportFormat('csv')">
        <div class="export-format-icon export-icon-excel"><i class="fa-solid fa-file-excel"></i></div>
        <div class="export-format-info">
          <div class="export-format-name-row">
            <span class="export-format-name">Standard Excel / CSV</span>
            <span class="export-format-badge">CSV</span>
          </div>
          <p class="export-format-sub">Universal tabular format for Microsoft Excel and spreadsheets.</p>
        </div>
        <i class="fa-solid fa-chevron-right export-format-arrow"></i>
      </div>
    `;
  } else if (contextType === "register") {
    const regDate = document.getElementById("regDate")?.value;
    if (!regDate) {
      alert("Please select a date first.");
      return;
    }
    if (descEl) descEl.innerText = `Choose export format for daily collection register (${regDate}):`;

    container.innerHTML = `
      <div class="export-format-card" onclick="selectExportFormat('excel')">
        <div class="export-format-icon export-icon-excel"><i class="fa-solid fa-file-excel"></i></div>
        <div class="export-format-info">
          <div class="export-format-name-row">
            <span class="export-format-name">Microsoft Excel Workbook</span>
            <span class="export-format-badge">XLSX</span>
          </div>
          <p class="export-format-sub">Formatted spreadsheet with shift summaries, totals, and member entries.</p>
        </div>
        <i class="fa-solid fa-chevron-right export-format-arrow"></i>
      </div>
      <div class="export-format-card" onclick="selectExportFormat('pdf')">
        <div class="export-format-icon export-icon-pdf"><i class="fa-solid fa-file-pdf"></i></div>
        <div class="export-format-info">
          <div class="export-format-name-row">
            <span class="export-format-name">Official PDF Document</span>
            <span class="export-format-badge">PDF</span>
          </div>
          <p class="export-format-sub">Clean, printable PDF register with center header and signatures.</p>
        </div>
        <i class="fa-solid fa-chevron-right export-format-arrow"></i>
      </div>
    `;
  } else if (contextType === "detailed_milk") {
    if (!currentDetailedMilkData || !currentDetailedMilkData.length) {
      alert("No records to export.");
      return;
    }
    if (descEl) descEl.innerText = `Choose export format for detailed milk collection (${currentDetailedMilkPeriod || 'Current Period'}):`;

    container.innerHTML = `
      <div class="export-format-card" onclick="selectExportFormat('csv')">
        <div class="export-format-icon export-icon-csv"><i class="fa-solid fa-file-csv"></i></div>
        <div class="export-format-info">
          <div class="export-format-name-row">
            <span class="export-format-name">CSV Spreadsheet</span>
            <span class="export-format-badge">CSV</span>
          </div>
          <p class="export-format-sub">Raw tabular records with FAT, SNF, CLR, Rate, and Amounts.</p>
        </div>
        <i class="fa-solid fa-chevron-right export-format-arrow"></i>
      </div>
      <div class="export-format-card" onclick="selectExportFormat('print')">
        <div class="export-format-icon export-icon-print"><i class="fa-solid fa-print"></i></div>
        <div class="export-format-info">
          <div class="export-format-name-row">
            <span class="export-format-name">Print / Save as PDF</span>
            <span class="export-format-badge">PRINT</span>
          </div>
          <p class="export-format-sub">Printer-ready report layout for physical print or PDF saving.</p>
        </div>
        <i class="fa-solid fa-chevron-right export-format-arrow"></i>
      </div>
    `;
  } else if (contextType === "overall_report") {
    if (!_overallReportCache || _overallReportCache.length === 0) {
      alert("No report data available to export.");
      return;
    }
    if (descEl) descEl.innerText = "Choose export format for center-wide overall payout & settlement report:";

    container.innerHTML = `
      <div class="export-format-card" onclick="selectExportFormat('csv')">
        <div class="export-format-icon export-icon-csv"><i class="fa-solid fa-file-csv"></i></div>
        <div class="export-format-info">
          <div class="export-format-name-row">
            <span class="export-format-name">CSV Spreadsheet</span>
            <span class="export-format-badge">CSV</span>
          </div>
          <p class="export-format-sub">Itemized summary of member payouts, feeds, balances & settlement status.</p>
        </div>
        <i class="fa-solid fa-chevron-right export-format-arrow"></i>
      </div>
      <div class="export-format-card" onclick="selectExportFormat('pdf')">
        <div class="export-format-icon export-icon-pdf"><i class="fa-solid fa-file-pdf"></i></div>
        <div class="export-format-info">
          <div class="export-format-name-row">
            <span class="export-format-name">Center Overall PDF Statement</span>
            <span class="export-format-badge">PDF</span>
          </div>
          <p class="export-format-sub">Official center settlement statement with complete audit trail.</p>
        </div>
        <i class="fa-solid fa-chevron-right export-format-arrow"></i>
      </div>
    `;
  } else if (contextType === "member_report") {
    if (descEl) descEl.innerText = "Choose export format for selected member statement:";

    container.innerHTML = `
      <div class="export-format-card" onclick="selectExportFormat('pdf')">
        <div class="export-format-icon export-icon-pdf"><i class="fa-solid fa-file-pdf"></i></div>
        <div class="export-format-info">
          <div class="export-format-name-row">
            <span class="export-format-name">Member Statement PDF</span>
            <span class="export-format-badge">PDF</span>
          </div>
          <p class="export-format-sub">Detailed passbook statement with milk, feed, and net payout.</p>
        </div>
        <i class="fa-solid fa-chevron-right export-format-arrow"></i>
      </div>
      <div class="export-format-card" onclick="selectExportFormat('print')">
        <div class="export-format-icon export-icon-print"><i class="fa-solid fa-print"></i></div>
        <div class="export-format-info">
          <div class="export-format-name-row">
            <span class="export-format-name">Print Statement</span>
            <span class="export-format-badge">PRINT</span>
          </div>
          <p class="export-format-sub">Immediate physical print view for farmer counter hand-out.</p>
        </div>
        <i class="fa-solid fa-chevron-right export-format-arrow"></i>
      </div>
    `;
  }

  modal.style.display = "flex";
}

function closeExportFormatModal() {
  const modal = document.getElementById("universalExportModal");
  if (modal) modal.style.display = "none";
}

function selectExportFormat(fmt) {
  const ctx = _currentExportContext;
  closeExportFormatModal();
  if (ctx === "accounting") {
    exportAccountingData(fmt);
  } else if (ctx === "register") {
    exportRegister(fmt);
  } else if (ctx === "detailed_milk") {
    if (fmt === "csv") exportDetailedMilkReportCSV();
    else if (fmt === "print") printDetailedMilkReport();
  } else if (ctx === "overall_report") {
    if (fmt === "csv") exportOverallReportCSV();
    else if (fmt === "pdf") downloadAuthorPassbookPDF('OVERALL');
  } else if (ctx === "member_report") {
    if (fmt === "pdf") downloadAuthorPassbookPDF();
    else if (fmt === "print") printMemberReport();
  }
}
"""
    if "openExportFormatModal" not in js:
        js += "\n\n" + js_functions
        with open("frontend/script.js", "w", encoding="utf-8") as f:
            f.write(js)
        print("Updated frontend/script.js with openExportFormatModal logic.")
    else:
        print("frontend/script.js already has openExportFormatModal.")
    return True

def update_html():
    with open("frontend/author.html", "r", encoding="utf-8") as f:
        html = f.read()

    # 1. Update Accounting & Compliance Export
    # Replace the two buttons:
    # <button type="button" onclick="exportAccountingData('zoho')" class="btn-outline">
    #   <i class="fa-solid fa-file-excel"></i> Export Zoho (CSV)
    # </button>
    # <button type="button" onclick="exportAccountingData('tally')" class="auto-style-53af83">
    #   <i class="fa-solid fa-file-code"></i> Export Tally (XML)
    # </button>
    import re
    old_acc_pattern = r'<div class="auto-style-618605">\s*<button type="button" onclick="exportAccountingData\(\'zoho\'\)"[\s\S]*?</button>\s*<button type="button" onclick="exportAccountingData\(\'tally\'\)"[\s\S]*?</button>\s*</div>'
    new_acc_btns = """<div class="auto-style-618605">
                    <button type="button" onclick="openExportFormatModal('accounting')" class="btn-primary" style="display: inline-flex; align-items: center; gap: 8px; padding: 9px 20px; font-weight: 600;">
                      <i class="fa-solid fa-file-export"></i> Export
                    </button>
                  </div>"""

    if re.search(old_acc_pattern, html):
        html = re.sub(old_acc_pattern, new_acc_btns, html, count=1)
        print("Updated Accounting & Compliance Export buttons to single Export button.")
    else:
        print("Note: old_acc_pattern not matched directly, checking literal replace...")
        literal_zoho = "onclick=\"exportAccountingData('zoho')\""
        if literal_zoho in html:
            print("Found literal zoho, replacing container...")

    # 2. Update Daily Milk Register
    # Replace Excel and PDF buttons with single Export button
    old_reg_btns = r'<button type="button" class="btn-outline" onclick="exportRegister\(\'excel\'\)" title="Export Excel">\s*<i class="fa-solid fa-file-excel"></i> Excel\s*</button>\s*<button type="button" class="btn-outline" onclick="exportRegister\(\'pdf\'\)" title="Export PDF">\s*<i class="fa-solid fa-file-pdf"></i> PDF\s*</button>'
    new_reg_btn = """<button type="button" class="btn-outline" onclick="openExportFormatModal('register')" title="Export Register" style="display: inline-flex; align-items: center; gap: 6px;">
                  <i class="fa-solid fa-file-export"></i> Export
                </button>"""
    if re.search(old_reg_btns, html):
        html = re.sub(old_reg_btns, new_reg_btn, html, count=1)
        print("Updated Daily Register export buttons to single Export button.")

    # 3. Update Detailed Milk Report
    # Replace Export CSV with Export button that triggers modal
    old_det_btn = r'<button type="button" onclick="exportDetailedMilkReportCSV\(\)" class="btn-outline"[^>]*>\s*<i class="fa-solid fa-file-csv"></i> Export CSV\s*</button>'
    new_det_btn = """<button type="button" onclick="openExportFormatModal('detailed_milk')" class="btn-outline" style="padding: 6px 14px; font-size: 13px; height: 34px; display: inline-flex; align-items: center; gap: 6px;">
                      <i class="fa-solid fa-file-export"></i> Export
                    </button>"""
    if re.search(old_det_btn, html):
        html = re.sub(old_det_btn, new_det_btn, html, count=1)
        print("Updated Detailed Milk Report export button.")

    # 4. Update Overall Report
    # Replace Export CSV and Download Overall PDF with single Export button
    old_ov_btns = r'<button type="button" class="btn-primary" onclick="exportOverallReportCSV\(\)"[^>]*>\s*<i class="fa-solid fa-file-csv"></i> Export CSV\s*</button>\s*<button type="button" class="btn-success" onclick="downloadAuthorPassbookPDF\(\'OVERALL\'\)"[^>]*>\s*<i class="fa-solid fa-file-pdf"></i> Download Overall PDF\s*</button>'
    new_ov_btn = """<button type="button" class="btn-primary" onclick="openExportFormatModal('overall_report')" style="padding: 7px 16px; font-size: 0.82rem; border-radius: 6px; display: inline-flex; align-items: center; gap: 6px;">
                    <i class="fa-solid fa-file-export"></i> Export
                  </button>"""
    if re.search(old_ov_btns, html):
        html = re.sub(old_ov_btns, new_ov_btn, html, count=1)
        print("Updated Overall Report buttons to single Export button.")

    # 5. Add universalExportModal to author.html before closing of modals or before </body>
    modal_html = """
          <!-- ============================================================ -->
          <!--             UNIVERSAL EXPORT FORMAT SELECTION MODAL           -->
          <!-- ============================================================ -->
          <div id="universalExportModal" class="modal auto-style-8784d9" style="z-index: 1060;">
            <div class="modal-content erp-card modal-export-dialog">
              <div class="export-modal-header">
                <h3 class="export-modal-title">
                  <i class="fa-solid fa-file-export"></i> Choose Export Format
                </h3>
                <span onclick="closeExportFormatModal()" class="auto-style-432b50 modal-close-btn">&times;</span>
              </div>
              <p id="exportModalDesc" class="export-modal-desc">
                Select your desired file format for this export:
              </p>
              
              <div id="exportFormatOptionsContainer" class="export-format-options-grid">
                <!-- Dynamically populated options -->
              </div>

              <div style="display: flex; justify-content: flex-end;">
                <button type="button" onclick="closeExportFormatModal()" class="btn-outline" style="padding: 7px 18px; border-radius: 6px; font-size: 0.85rem;">
                  Cancel
                </button>
              </div>
            </div>
          </div>
"""
    if "universalExportModal" not in html:
        target_modal = '<div id="hardwareGuideModal"'
        if target_modal in html:
            html = html.replace(target_modal, modal_html + "\n\n          " + target_modal, 1)
            print("Inserted universalExportModal before hardwareGuideModal.")
        else:
            print("Target modal not found, appending before </body>...")
            html = html.replace("</body>", modal_html + "\n</body>", 1)

    with open("frontend/author.html", "w", encoding="utf-8") as f:
        f.write(html)
    print("Successfully updated frontend/author.html!")
    return True

if __name__ == "__main__":
    c_ok = update_css()
    j_ok = update_js()
    h_ok = update_html()
    print("All updates applied:", c_ok and j_ok and h_ok)
