# scripts/apply_overall_report_fix.py
import re

def update_author_html():
    with open("frontend/author.html", "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Add Overall Report button right beside Download PDF in Action Buttons Group
    old_btn_group = (
        '<button type="button" class="btn-success passbook-pdf-btn" style="height: 38px; border-radius: 8px; font-size: 0.82rem;" onclick="downloadAuthorPassbookPDF()" title="Download PDF Passbook statement">\n'
        '                    <i class="fa-solid fa-file-pdf"></i> Download PDF\n'
        '                  </button>'
    )
    # Check if CRLF
    if old_btn_group not in content:
        old_btn_group = old_btn_group.replace("\n", "\r\n")
    
    new_btn_group = (
        '<button type="button" class="btn-success passbook-pdf-btn" id="btnDownloadPassbookPDF" style="height: 38px; border-radius: 8px; font-size: 0.82rem;" onclick="downloadAuthorPassbookPDF()" title="Download PDF Passbook statement">\n'
        '                    <i class="fa-solid fa-file-pdf"></i> Download PDF\n'
        '                  </button>\n'
        '                  <button type="button" class="btn-primary passbook-pdf-btn" id="btnAuthorOverallReportTop" style="height: 38px; border-radius: 8px; font-size: 0.82rem; background: #6366f1; border-color: #6366f1; color: #ffffff; display: inline-flex; align-items: center; gap: 6px; font-weight: 600;" onclick="switchPortalTab(\'overallReport\')" title="View Center-Wide Overall Report">\n'
        '                    <i class="fa-solid fa-chart-pie"></i> Overall Report\n'
        '                  </button>'
    )
    if "\r\n" in content:
        new_btn_group = new_btn_group.replace("\n", "\r\n")

    if old_btn_group in content:
        content = content.replace(old_btn_group, new_btn_group, 1)
        print("Updated action buttons group with Overall Report beside Download PDF in author.html")
    else:
        print("Warning: old_btn_group not found directly, checking regex...")
        pat = r'(<button[^>]*onclick="downloadAuthorPassbookPDF\(\)"[^>]*>[\s\S]*?Download PDF[\s\S]*?</button>)'
        m = re.search(pat, content)
        if m:
            matched = m.group(1)
            btn_with_id = matched
            if 'id="btnDownloadPassbookPDF"' not in btn_with_id:
                btn_with_id = re.sub(r'<button\s+', '<button id="btnDownloadPassbookPDF" ', matched, count=1)
            sep = "\r\n                  " if "\r\n" in content else "\n                  "
            addon = sep + '<button type="button" class="btn-primary passbook-pdf-btn" id="btnAuthorOverallReportTop" style="height: 38px; border-radius: 8px; font-size: 0.82rem; background: #6366f1; border-color: #6366f1; color: #ffffff; display: inline-flex; align-items: center; gap: 6px; font-weight: 600;" onclick="switchPortalTab(\'overallReport\')" title="View Center-Wide Overall Report"><i class="fa-solid fa-chart-pie"></i> Overall Report</button>'
            content = content.replace(matched, btn_with_id + addon, 1)
            print("Regex replacement succeeded for top Overall Report button!")

    # 2. Inside portalTabOverallReport header bar, also include Download PDF right beside Export
    old_ov_header = '<button type="button" class="btn-primary" onclick="openExportFormatModal(\'overall_report\')"'
    if old_ov_header in content:
        pdf_btn_ov = '<button type="button" class="btn-success" onclick="downloadAuthorPassbookPDF(\'OVERALL\')" style="padding: 7px 16px; font-size: 0.82rem; border-radius: 6px; display: inline-flex; align-items: center; gap: 6px;" title="Download Center-Wide PDF Summary"><i class="fa-solid fa-file-pdf"></i> Download PDF</button>\n                  '
        if "\r\n" in content:
            pdf_btn_ov = pdf_btn_ov.replace("\n", "\r\n")
        # Ensure it's not already added
        if 'onclick="downloadAuthorPassbookPDF(\'OVERALL\')"' not in content:
            content = content.replace(old_ov_header, pdf_btn_ov + old_ov_header, 1)
            print("Added Download PDF beside Export inside Overall Report header in author.html")

    with open("frontend/author.html", "w", encoding="utf-8") as f:
        f.write(content)

def update_script_js():
    with open("frontend/script.js", "r", encoding="utf-8") as f:
        content = f.read()

    # Update switchPortalTab to handle btnAuthorOverallReportTop active styling
    old_btn_decl = 'const btnOverallReport = document.getElementById("tabBtnOverallReport");'
    new_btn_decl = (
        'const btnOverallReport = document.getElementById("tabBtnOverallReport");\n'
        '  const btnOverallReportTop = document.getElementById("btnAuthorOverallReportTop");'
    )
    if "\r\n" in content:
        new_btn_decl = new_btn_decl.replace("\n", "\r\n")

    if old_btn_decl in content and 'btnAuthorOverallReportTop' not in content:
        content = content.replace(old_btn_decl, new_btn_decl, 1)

    # In switchPortalTab, clear top button active
    old_clear = 'if (btn) btn.classList.remove("active");\n  });'
    if old_clear not in content:
        old_clear = old_clear.replace("\n", "\r\n")
    
    new_clear = (
        'if (btn) btn.classList.remove("active");\n'
        '  });\n'
        '  if (btnOverallReportTop) {\n'
        '    btnOverallReportTop.classList.remove("active");\n'
        '    btnOverallReportTop.style.boxShadow = "none";\n'
        '    btnOverallReportTop.style.background = "#6366f1";\n'
        '  }'
    )
    if "\r\n" in content:
        new_clear = new_clear.replace("\n", "\r\n")

    if old_clear in content and 'btnOverallReportTop.classList.remove("active")' not in content:
        content = content.replace(old_clear, new_clear, 1)

    # In switchPortalTab overallReport branch, add active styling to btnOverallReportTop
    old_ov_active = 'if (btnOverallReport) btnOverallReport.classList.add("active");'
    new_ov_active = (
        'if (btnOverallReport) btnOverallReport.classList.add("active");\n'
        '    if (btnOverallReportTop) {\n'
        '      btnOverallReportTop.classList.add("active");\n'
        '      btnOverallReportTop.style.boxShadow = "0 0 0 3px rgba(99, 102, 241, 0.4)";\n'
        '      btnOverallReportTop.style.background = "#4f46e5";\n'
        '    }'
    )
    if "\r\n" in content:
        new_ov_active = new_ov_active.replace("\n", "\r\n")

    if old_ov_active in content and 'btnOverallReportTop.classList.add("active")' not in content:
        content = content.replace(old_ov_active, new_ov_active, 1)

    # In downloadAuthorPassbookPDF, if no userId and overall tab is visible, default to 'OVERALL'
    old_dl = (
        '  const select = document.getElementById("authorPassbookSupplierSelect");\n'
        '  const userId = (typeof overrideUserId === "string" && overrideUserId) ? overrideUserId : (select ? select.value.trim() : "");\n'
        '\n'
        '  if (!userId) {\n'
        '    alert("Please select a member first.");\n'
        '    return;\n'
        '  }'
    )
    if old_dl not in content:
        old_dl = old_dl.replace("\n", "\r\n")

    new_dl = (
        '  const select = document.getElementById("authorPassbookSupplierSelect");\n'
        '  let userId = (typeof overrideUserId === "string" && overrideUserId) ? overrideUserId : (select ? select.value.trim() : "");\n'
        '\n'
        '  if (!userId) {\n'
        '    const ovTab = document.getElementById("portalTabOverallReport");\n'
        '    if (ovTab && ovTab.style.display !== "none" && !ovTab.classList.contains("is-hidden")) {\n'
        '      userId = "OVERALL";\n'
        '    } else {\n'
        '      alert("Please select a member first.");\n'
        '      return;\n'
        '    }\n'
        '  }'
    )
    if "\r\n" in content:
        new_dl = new_dl.replace("\n", "\r\n")

    if old_dl in content:
        content = content.replace(old_dl, new_dl, 1)
        print("Updated downloadAuthorPassbookPDF in script.js to support OVERALL report automatically")

    with open("frontend/script.js", "w", encoding="utf-8") as f:
        f.write(content)
    print("Updated script.js successfully")

if __name__ == "__main__":
    update_author_html()
    update_script_js()
