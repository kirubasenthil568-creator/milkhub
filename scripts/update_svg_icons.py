import sys

sys.stdout.reconfigure(encoding="utf-8")

with open("frontend/script.js", "r", encoding="utf-8") as f:
    js = f.read()

start_marker = "/* ============================================================\n   UNIVERSAL EXPORT FORMAT SELECTION MODAL LOGIC\n   ============================================================ */"
if start_marker not in js:
    start_marker = "/* ============================================================\r\n   UNIVERSAL EXPORT FORMAT SELECTION MODAL LOGIC\r\n   ============================================================ */"

new_logic = """/* ============================================================
   UNIVERSAL EXPORT FORMAT SELECTION MODAL LOGIC
   ============================================================ */
let _currentExportContext = null;

const _exportSvgs = {
  csv: `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><path d="M8 13h2"></path><path d="M8 17h2"></path><path d="M14 13h2"></path><path d="M14 17h2"></path></svg>`,
  xml: `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="16 18 22 12 16 6"></polyline><polyline points="8 6 2 12 8 18"></polyline><line x1="14" y1="4" x2="10" y2="20"></line></svg>`,
  excel: `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><line x1="8" y1="13" x2="16" y2="17"></line><line x1="16" y1="13" x2="8" y2="17"></line></svg>`,
  pdf: `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><path d="M9 13h2a1.5 1.5 0 0 0 0-3H9v6"></path><path d="M15 10v6"></path></svg>`,
  print: `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 6 2 18 2 18 9"></polyline><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"></path><rect x="6" y="14" width="12" height="8"></rect></svg>`,
  arrow: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 18 15 12 9 6"></polyline></svg>`
};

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
        <div class="export-format-icon export-icon-csv">${_exportSvgs.csv}</div>
        <div class="export-format-info">
          <div class="export-format-name-row">
            <span class="export-format-name">Zoho Books (CSV)</span>
            <span class="export-format-badge">CSV</span>
          </div>
          <p class="export-format-sub">Bill & Expense CSV format compatible with Zoho Books import.</p>
        </div>
        <div class="export-format-arrow">${_exportSvgs.arrow}</div>
      </div>
      <div class="export-format-card" onclick="selectExportFormat('tally')">
        <div class="export-format-icon export-icon-xml">${_exportSvgs.xml}</div>
        <div class="export-format-info">
          <div class="export-format-name-row">
            <span class="export-format-name">Tally ERP / TallyPrime (XML)</span>
            <span class="export-format-badge">XML</span>
          </div>
          <p class="export-format-sub">XML voucher payload compatible with Tally ERP 9 and TallyPrime import.</p>
        </div>
        <div class="export-format-arrow">${_exportSvgs.arrow}</div>
      </div>
      <div class="export-format-card" onclick="selectExportFormat('csv')">
        <div class="export-format-icon export-icon-excel">${_exportSvgs.excel}</div>
        <div class="export-format-info">
          <div class="export-format-name-row">
            <span class="export-format-name">Standard Excel / CSV</span>
            <span class="export-format-badge">CSV</span>
          </div>
          <p class="export-format-sub">Universal tabular format for Microsoft Excel and spreadsheets.</p>
        </div>
        <div class="export-format-arrow">${_exportSvgs.arrow}</div>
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
        <div class="export-format-icon export-icon-excel">${_exportSvgs.excel}</div>
        <div class="export-format-info">
          <div class="export-format-name-row">
            <span class="export-format-name">Microsoft Excel Workbook</span>
            <span class="export-format-badge">XLSX</span>
          </div>
          <p class="export-format-sub">Formatted spreadsheet with shift summaries, totals, and member entries.</p>
        </div>
        <div class="export-format-arrow">${_exportSvgs.arrow}</div>
      </div>
      <div class="export-format-card" onclick="selectExportFormat('pdf')">
        <div class="export-format-icon export-icon-pdf">${_exportSvgs.pdf}</div>
        <div class="export-format-info">
          <div class="export-format-name-row">
            <span class="export-format-name">Official PDF Document</span>
            <span class="export-format-badge">PDF</span>
          </div>
          <p class="export-format-sub">Clean, printable PDF register with center header and signatures.</p>
        </div>
        <div class="export-format-arrow">${_exportSvgs.arrow}</div>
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
        <div class="export-format-icon export-icon-csv">${_exportSvgs.csv}</div>
        <div class="export-format-info">
          <div class="export-format-name-row">
            <span class="export-format-name">CSV Spreadsheet</span>
            <span class="export-format-badge">CSV</span>
          </div>
          <p class="export-format-sub">Raw tabular records with FAT, SNF, CLR, Rate, and Amounts.</p>
        </div>
        <div class="export-format-arrow">${_exportSvgs.arrow}</div>
      </div>
      <div class="export-format-card" onclick="selectExportFormat('print')">
        <div class="export-format-icon export-icon-print">${_exportSvgs.print}</div>
        <div class="export-format-info">
          <div class="export-format-name-row">
            <span class="export-format-name">Print / Save as PDF</span>
            <span class="export-format-badge">PRINT</span>
          </div>
          <p class="export-format-sub">Printer-ready report layout for physical print or PDF saving.</p>
        </div>
        <div class="export-format-arrow">${_exportSvgs.arrow}</div>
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
        <div class="export-format-icon export-icon-csv">${_exportSvgs.csv}</div>
        <div class="export-format-info">
          <div class="export-format-name-row">
            <span class="export-format-name">CSV Spreadsheet</span>
            <span class="export-format-badge">CSV</span>
          </div>
          <p class="export-format-sub">Itemized summary of member payouts, feeds, balances & settlement status.</p>
        </div>
        <div class="export-format-arrow">${_exportSvgs.arrow}</div>
      </div>
      <div class="export-format-card" onclick="selectExportFormat('pdf')">
        <div class="export-format-icon export-icon-pdf">${_exportSvgs.pdf}</div>
        <div class="export-format-info">
          <div class="export-format-name-row">
            <span class="export-format-name">Center Overall PDF Statement</span>
            <span class="export-format-badge">PDF</span>
          </div>
          <p class="export-format-sub">Official center settlement statement with complete audit trail.</p>
        </div>
        <div class="export-format-arrow">${_exportSvgs.arrow}</div>
      </div>
    `;
  } else if (contextType === "member_report") {
    if (descEl) descEl.innerText = "Choose export format for selected member statement:";

    container.innerHTML = `
      <div class="export-format-card" onclick="selectExportFormat('pdf')">
        <div class="export-format-icon export-icon-pdf">${_exportSvgs.pdf}</div>
        <div class="export-format-info">
          <div class="export-format-name-row">
            <span class="export-format-name">Member Statement PDF</span>
            <span class="export-format-badge">PDF</span>
          </div>
          <p class="export-format-sub">Detailed passbook statement with milk, feed, and net payout.</p>
        </div>
        <div class="export-format-arrow">${_exportSvgs.arrow}</div>
      </div>
      <div class="export-format-card" onclick="selectExportFormat('print')">
        <div class="export-format-icon export-icon-print">${_exportSvgs.print}</div>
        <div class="export-format-info">
          <div class="export-format-name-row">
            <span class="export-format-name">Print Statement</span>
            <span class="export-format-badge">PRINT</span>
          </div>
          <p class="export-format-sub">Immediate physical print view for farmer counter hand-out.</p>
        </div>
        <div class="export-format-arrow">${_exportSvgs.arrow}</div>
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

if start_marker in js:
    js = js[:js.index(start_marker)] + new_logic
    with open("frontend/script.js", "w", encoding="utf-8") as f:
        f.write(js)
    print("Updated frontend/script.js with SVG icons.")
else:
    print("Could not find start_marker in frontend/script.js")
