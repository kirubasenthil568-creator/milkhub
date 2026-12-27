# scripts/apply_daily_register_totals.py
import re

def update_backend():
    with open("backend/app.py", "r", encoding="utf-8") as f:
        content = f.read()

    # Locate export_register function
    old_export_register_start = '@app.route("/export_register", methods=["GET"])'
    assert old_export_register_start in content, "export_register route not found in app.py"

    # Find where export_register begins and ends
    start_idx = content.find(old_export_register_start)
    next_route_idx = content.find('@app.route("/delete_milk_record", methods=["POST"])', start_idx)
    assert next_route_idx != -1, "delete_milk_record not found"

    new_export_register = '''@app.route("/export_register", methods=["GET"])
@role_required("admin")
def export_register():
    """
    Exports the daily register for a given date as Excel (.xlsx), PDF, or CSV.
    Includes shift totals (Total Litres, Total Milk Collection, Avg FAT, Avg SNF).
    format=excel (default) | format=pdf | format=csv
    """
    aid, err = get_admin_tenant_id(request.args.get("author_id"))
    if err:
        return err
    author_id = aid
    reg_date = request.args.get("date", "").strip()
    fmt = request.args.get("format", "excel").lower()
    shift_filter = request.args.get("shift", "").strip().upper()

    if not author_id or not reg_date:
        return jsonify(success=False, message="author_id and date are required"), 400

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        # Fetch author info for header
        cur.execute("SELECT author_name, milk_center_name, phone FROM authors WHERE author_id=%s", (author_id,))
        author = cur.fetchone() or {}

        # Fetch records
        query = """
            SELECT
                mr.user_id AS "Mem.No",
                mr.user_name AS "Member Name",
                COALESCE(u.collection_agent, 'Direct') AS "Agent",
                mr.shift AS "Shift",
                mr.milk_type AS "Type",
                mr.quantity AS "Qty (L)",
                mr.fat AS "FAT%",
                mr.snf AS "SNF%",
                mr.clr AS "CLR",
                mr.per_litre AS "Rate",
                mr.incentive_applied AS "INC",
                mr.total_amount AS "Amount",
                mr.payment_status AS "Pay Status",
                mr.payment_utr AS "UTR"
            FROM milk_records mr
            LEFT JOIN users u ON mr.user_id = u.user_id AND mr.author_id = u.author_id
            WHERE mr.author_id=%s AND mr.date=%s
        """
        params = [author_id, reg_date]
        if shift_filter:
            query += " AND mr.shift=%s"
            params.append(shift_filter)
        query += " ORDER BY CAST(mr.user_id AS UNSIGNED) ASC, mr.user_id ASC, mr.id ASC"
        cur.execute(query, params)
        records = cur.fetchall()

        if not records:
            return jsonify(success=False, message="No records found for this date"), 404

        center_name = author.get("milk_center_name") or "Milk Collection Centre"
        total_members = len(records)
        total_qty = round(sum(float(r.get("Qty (L)") or 0) for r in records), 2)
        total_amount = round(sum(float(r.get("Amount") or 0) for r in records), 2)
        total_inc = round(sum(float(r.get("INC") or 0) for r in records), 2)

        sum_fat_qty = sum(float(r.get("Qty (L)") or 0) * float(r.get("FAT%") or 0) for r in records)
        sum_snf_qty = sum(float(r.get("Qty (L)") or 0) * float(r.get("SNF%") or 0) for r in records)
        avg_fat = round(sum_fat_qty / total_qty, 2) if total_qty > 0 else 0.0
        avg_snf = round(sum_snf_qty / total_qty, 2) if total_qty > 0 else 0.0
        avg_rate = round(total_amount / total_qty, 2) if total_qty > 0 else 0.0

        shift_title = "Morning (AM) Shift" if shift_filter == "AM" else ("Evening (PM) Shift" if shift_filter == "PM" else "All Shifts (AM & PM)")

        import io
        if fmt == "excel":
            buffer = io.BytesIO()
            with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
                df = pd.DataFrame(records)

                # Format totals row
                totals_row = {col: "" for col in df.columns}
                totals_row["Mem.No"] = "TOTAL"
                totals_row["Member Name"] = f"SHIFT TOTAL ({shift_title})"
                totals_row["Agent"] = f"{total_members} Members"
                totals_row["Shift"] = shift_filter or "ALL"
                totals_row["Type"] = "--"
                totals_row["Qty (L)"] = total_qty
                totals_row["FAT%"] = avg_fat
                totals_row["SNF%"] = avg_snf
                totals_row["Rate"] = avg_rate
                totals_row["INC"] = total_inc
                totals_row["Amount"] = total_amount
                totals_row["Pay Status"] = "SHIFT TOTAL"

                df = pd.concat([df, pd.DataFrame([totals_row])], ignore_index=True)

                # Write data starting at row 5
                df.to_excel(writer, index=False, sheet_name="Daily Register", startrow=4)
                ws = writer.sheets["Daily Register"]

                # Row 1: Center Name
                ws.cell(row=1, column=1, value=center_name)
                # Row 2: Date & Shift
                ws.cell(row=2, column=1, value=f"Daily Milk Collection Register — Date: {reg_date} | Shift: {shift_title}")
                # Row 3: Prominent Shift Summary Banner
                ws.cell(row=3, column=1, value=f"Shift Summary: Total Litres: {total_qty:.2f} L | Total Milk Collection: Rs. {total_amount:.2f} | Members: {total_members} | Avg FAT: {avg_fat:.2f}% | Avg SNF: {avg_snf:.2f}%")

                from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
                ws["A1"].font = Font(bold=True, size=14, color="1E3A8A")
                ws["A2"].font = Font(bold=True, size=11, color="334155")
                ws["A3"].font = Font(bold=True, size=10, color="065F46")
                ws["A3"].fill = PatternFill("solid", fgColor="ECFDF5")

                # Header row (row 5)
                for cell in ws[5]:
                    cell.fill = PatternFill("solid", fgColor="1E3A8A")
                    cell.font = Font(bold=True, color="FFFFFF", size=10)
                    cell.alignment = Alignment(horizontal="center", vertical="center")

                # Totals row (last row)
                last_row = ws.max_row
                thin_line = Side(border_style="thin", color="0F172A")
                double_line = Side(border_style="double", color="0F172A")
                for cell in ws[last_row]:
                    cell.font = Font(bold=True, size=10, color="0F172A")
                    cell.fill = PatternFill("solid", fgColor="F1F5F9")
                    cell.border = Border(top=thin_line, bottom=double_line)

                # Auto-fit column widths
                for col in ws.columns:
                    max_len = max((len(str(cell.value or "")) for cell in col), default=10)
                    ws.column_dimensions[col[0].column_letter].width = min(max(max_len + 3, 12), 35)

            buffer.seek(0)
            filename = f"register_{reg_date.replace('-','')}_{shift_filter or 'ALL'}.xlsx"
            return send_file(buffer, as_attachment=True,
                             download_name=filename,
                             mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

        elif fmt == "pdf":
            from reportlab.lib.pagesizes import A4, landscape
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.lib import colors

            buf = io.BytesIO()
            doc = SimpleDocTemplate(buf, pagesize=landscape(A4),
                                    rightMargin=20, leftMargin=20,
                                    topMargin=20, bottomMargin=20)
            styles = getSampleStyleSheet()
            story = []

            # Main Header
            story.append(Paragraph(f"<b><font size=14 color='#1E3A8A'>{center_name}</font></b>", styles["Normal"]))
            story.append(Paragraph(f"<b><font size=11 color='#334155'>Daily Milk Collection Register — {reg_date}</font></b>", styles["Normal"]))
            story.append(Spacer(1, 6))

            # Prominent Shift Summary KPI Box
            summary_table_data = [
                [
                    f"Shift: {shift_title}",
                    f"Total Members: {total_members}",
                    f"Total Litres: {total_qty:.2f} L",
                    f"Avg FAT: {avg_fat:.2f}% | SNF: {avg_snf:.2f}%",
                    f"Total Collection: Rs. {total_amount:.2f}"
                ]
            ]
            st = Table(summary_table_data, colWidths=[170, 110, 120, 170, 170])
            st.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#ECFDF5")),
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#065F46")),
                ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#A7F3D0")),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]))
            story.append(st)
            story.append(Spacer(1, 10))

            # Table columns & records
            cols = ["Mem.No", "Member Name", "Agent", "Shift", "Type",
                    "Qty(L)", "FAT%", "SNF%", "CLR", "Rate", "INC", "Amount", "Status"]
            tbl_data = [cols]
            for r in records:
                tbl_data.append([
                    str(r.get("Mem.No") or ""),
                    str(r.get("Member Name") or ""),
                    str(r.get("Agent") or "Direct"),
                    str(r.get("Shift") or ""),
                    str(r.get("Type") or ""),
                    f"{float(r.get('Qty (L)') or 0):.2f}",
                    f"{float(r.get('FAT%') or 0):.1f}",
                    f"{float(r.get('SNF%') or 0):.2f}",
                    f"{float(r.get('CLR') or 0):.1f}" if r.get('CLR') is not None else "-",
                    f"{float(r.get('Rate') or 0):.2f}",
                    f"{float(r.get('INC') or 0):.2f}",
                    f"Rs.{float(r.get('Amount') or 0):.2f}",
                    str(r.get("Pay Status") or "Pending")
                ])

            # Totals row in PDF Table
            tbl_data.append([
                "TOTAL",
                f"SHIFT TOTAL ({shift_title})",
                f"{total_members} Mems",
                shift_filter or "ALL",
                "--",
                f"{total_qty:.2f} L",
                f"{avg_fat:.2f}%",
                f"{avg_snf:.2f}%",
                "--",
                f"{avg_rate:.2f}",
                f"{total_inc:.2f}",
                f"Rs.{total_amount:.2f}",
                "SHIFT TOTAL"
            ])

            t = Table(tbl_data, repeatRows=1)
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                ("GRID", (0, 0), (-1, -2), 0.4, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, colors.HexColor("#F8FAFC")]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (5, 1), (11, -1), "RIGHT"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                # Totals row styling
                ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#E2E8F0")),
                ("TEXTCOLOR", (0, -1), (-1, -1), colors.HexColor("#0F172A")),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("LINEABOVE", (0, -1), (-1, -1), 1.2, colors.HexColor("#0F172A")),
                ("LINEBELOW", (0, -1), (-1, -1), 1.5, colors.HexColor("#0F172A")),
            ]))
            story.append(t)
            doc.build(story)
            buf.seek(0)
            return send_file(buf, as_attachment=True,
                             download_name=f"register_{reg_date.replace('-','')}_{shift_filter or 'ALL'}.pdf",
                             mimetype="application/pdf")

        else: # CSV format
            import csv
            buf = io.StringIO()
            writer = csv.writer(buf)
            writer.writerow([center_name])
            writer.writerow([f"Daily Milk Collection Register - Date: {reg_date} | Shift: {shift_title}"])
            writer.writerow([f"Shift Summary: Total Litres: {total_qty:.2f} L | Total Milk Collection: Rs. {total_amount:.2f} | Members: {total_members} | Avg FAT: {avg_fat:.2f}% | Avg SNF: {avg_snf:.2f}%"])
            writer.writerow([])
            cols = ["Mem.No", "Member Name", "Agent", "Shift", "Type", "Qty (L)", "FAT%", "SNF%", "CLR", "Rate", "INC", "Amount", "Pay Status", "UTR"]
            writer.writerow(cols)
            for r in records:
                writer.writerow([
                    r.get("Mem.No") or "",
                    r.get("Member Name") or "",
                    r.get("Agent") or "Direct",
                    r.get("Shift") or "",
                    r.get("Type") or "",
                    f"{float(r.get('Qty (L)') or 0):.2f}",
                    f"{float(r.get('FAT%') or 0):.1f}",
                    f"{float(r.get('SNF%') or 0):.2f}",
                    f"{float(r.get('CLR') or 0):.1f}" if r.get('CLR') is not None else "-",
                    f"{float(r.get('Rate') or 0):.2f}",
                    f"{float(r.get('INC') or 0):.2f}",
                    f"{float(r.get('Amount') or 0):.2f}",
                    r.get("Pay Status") or "Pending",
                    r.get("UTR") or ""
                ])
            writer.writerow([
                "TOTAL",
                f"SHIFT TOTAL ({shift_title})",
                f"{total_members} Members",
                shift_filter or "ALL",
                "--",
                f"{total_qty:.2f}",
                f"{avg_fat:.2f}",
                f"{avg_snf:.2f}",
                "--",
                f"{avg_rate:.2f}",
                f"{total_inc:.2f}",
                f"{total_amount:.2f}",
                "SHIFT TOTAL",
                ""
            ])
            buf.seek(0)
            bytes_io = io.BytesIO(buf.getvalue().encode('utf-8'))
            filename = f"register_{reg_date.replace('-','')}_{shift_filter or 'ALL'}.csv"
            return send_file(bytes_io, as_attachment=True, download_name=filename, mimetype="text/csv")

    except Exception as e:
        app.logger.error("Internal error in export_register: %s", str(e))
        return jsonify(success=False, message=f"Export failed: {str(e)}"), 500
    finally:
        cur.close()
        con.close()
\n\n'''

    content = content[:start_idx] + new_export_register + content[next_route_idx:]
    with open("backend/app.py", "w", encoding="utf-8") as f:
        f.write(content)
    print("Updated backend/app.py export_register successfully.")

def update_frontend():
    with open("frontend/script.js", "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Update renderRegisterTable to compute and render tfoot with Shift Total Litres and Total Collection
    old_render = """function renderRegisterTable(records) {
  const body = document.getElementById("regTableBody");
  if (!body) return;
  if (!records || records.length === 0) {
    body.innerHTML = `<tr><td colspan="15" style="text-align:center;padding:30px;color:#64748b;">No entries found for this date.</td></tr>`;
    return;
  }"""

    new_render = """function renderRegisterTable(records) {
  const body = document.getElementById("regTableBody");
  const foot = document.getElementById("regTableFoot");
  if (!body) return;
  if (!records || records.length === 0) {
    body.innerHTML = `<tr><td colspan="15" style="text-align:center;padding:30px;color:#64748b;">No entries found for this date.</td></tr>`;
    if (foot) foot.innerHTML = "";
    return;
  }

  const shiftEl = document.getElementById("regShift");
  const shiftVal = shiftEl ? shiftEl.value : "";
  const shiftLabel = shiftVal === "AM" ? "Morning (AM) Shift" : (shiftVal === "PM" ? "Evening (PM) Shift" : "All Shifts");

  let totQty = 0;
  let totAmt = 0;
  let totInc = 0;
  let sumFatQty = 0;
  let sumSnfQty = 0;

  records.forEach(r => {
    const q = parseFloat(r.quantity || 0);
    const a = parseFloat(r.total_amount || 0);
    const inc = parseFloat(r.incentive_applied || 0);
    const f = parseFloat(r.fat || 0);
    const s = parseFloat(r.snf || 0);
    totQty += q;
    totAmt += a;
    totInc += inc;
    sumFatQty += (q * f);
    sumSnfQty += (q * s);
  });

  const avgFat = totQty > 0 ? (sumFatQty / totQty) : 0;
  const avgSnf = totQty > 0 ? (sumSnfQty / totQty) : 0;
  const avgRate = totQty > 0 ? (totAmt / totQty) : 0;"""

    if "\r\n" in content:
        old_render = old_render.replace("\n", "\r\n")
        new_render = new_render.replace("\n", "\r\n")

    if old_render in content:
        content = content.replace(old_render, new_render, 1)
        print("Updated start of renderRegisterTable with stats calculation")

    # Now add rendering of foot at end of renderRegisterTable
    old_end = '    </tr>\n  `).join("");\n}'
    if old_end not in content:
        old_end = old_end.replace("\n", "\r\n")

    new_end = """    </tr>
  `).join("");

  if (foot) {
    foot.innerHTML = `
      <tr style="background:#f1f5f9; border-top:2px solid #94a3b8; font-weight:800; font-size:0.92rem; color:#0f172a;">
        <td colspan="5" style="padding:12px 14px; text-align:left;">
          <span style="display:inline-flex; align-items:center; gap:8px;">
            <i class="fa-solid fa-calculator" style="color:#0284c7;"></i>
            <span>TOTAL (${shiftLabel}) — ${records.length} Members</span>
          </span>
        </td>
        <td style="text-align:right; font-weight:800; color:#0f172a; font-size:0.95rem;">${totQty.toFixed(2)} L</td>
        <td style="text-align:right; color:#475569;">${avgFat.toFixed(2)}%</td>
        <td style="text-align:right; color:#475569;">${avgSnf.toFixed(2)}%</td>
        <td style="text-align:right; color:#94a3b8;">—</td>
        <td style="text-align:right; color:#94a3b8;">—</td>
        <td style="text-align:right; color:#475569;">₹${avgRate.toFixed(2)}</td>
        <td style="text-align:right; color:#059669;">${totInc > 0 ? '+₹' + totInc.toFixed(2) : '—'}</td>
        <td style="text-align:right; font-weight:800; color:#1e3a8a; font-size:1.02rem;">₹${totAmt.toFixed(2)}</td>
        <td colspan="2" style="text-align:center; color:#059669; font-size:0.85rem; font-weight:700;">Shift Total</td>
      </tr>
    `;
  }
}"""
    if "\r\n" in content:
        new_end = new_end.replace("\n", "\r\n")

    if old_end in content:
        content = content.replace(old_end, new_end, 1)
        print("Updated end of renderRegisterTable to render regTableFoot")

    # 2. Add CSV card to openExportFormatModal for contextType === "register"
    old_reg_modal = """      <div class="export-format-card" onclick="selectExportFormat('pdf')">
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
    `;"""

    new_reg_modal = """      <div class="export-format-card" onclick="selectExportFormat('pdf')">
        <div class="export-format-icon export-icon-pdf">${_exportSvgs.pdf}</div>
        <div class="export-format-info">
          <div class="export-format-name-row">
            <span class="export-format-name">Official PDF Document</span>
            <span class="export-format-badge">PDF</span>
          </div>
          <p class="export-format-sub">Clean, printable PDF register with shift summary banner, totals, and signatures.</p>
        </div>
        <div class="export-format-arrow">${_exportSvgs.arrow}</div>
      </div>
      <div class="export-format-card" onclick="selectExportFormat('csv')">
        <div class="export-format-icon export-icon-csv">${_exportSvgs.csv}</div>
        <div class="export-format-info">
          <div class="export-format-name-row">
            <span class="export-format-name">CSV Spreadsheet</span>
            <span class="export-format-badge">CSV</span>
          </div>
          <p class="export-format-sub">Raw CSV data with shift collection totals, total litres, and member rows.</p>
        </div>
        <div class="export-format-arrow">${_exportSvgs.arrow}</div>
      </div>
    `;"""

    if "\r\n" in content:
        old_reg_modal = old_reg_modal.replace("\n", "\r\n")
        new_reg_modal = new_reg_modal.replace("\n", "\r\n")

    if old_reg_modal in content:
        content = content.replace(old_reg_modal, new_reg_modal, 1)
        print("Added CSV export option to register export modal in script.js")

    with open("frontend/script.js", "w", encoding="utf-8") as f:
        f.write(content)
    print("Updated frontend/script.js successfully.")

if __name__ == "__main__":
    update_backend()
    update_frontend()
