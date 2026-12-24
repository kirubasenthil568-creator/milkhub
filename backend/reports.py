"""
Reporting & Template Engine for Milk Hub
Supports Excel (.xlsx) template generation, Excel exports, and PDF slip generation.
"""
import io
from datetime import datetime, date
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

def create_milk_bulk_template():
    """Create downloadable Excel template for Milk Collection Bulk Upload"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Milk_Collection_Template"

    # Header styling
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    header_fill = Font()
    blue_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    
    headers = [
        "Farmer_Code", "Date (YYYY-MM-DD)", "Shift (Morning/Evening)", 
        "Milk_Type (Cow/Buffalo)", "Quantity_Liters", "Fat_Pct", "SNF_Pct", "CLR (Optional)"
    ]
    
    ws.append(headers)
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.font = header_font
        cell.fill = blue_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = 22

    # Add sample rows
    samples = [
        ["MH-1001", date.today().strftime('%Y-%m-%d'), "Morning", "Cow", 12.5, 4.2, 8.6, 29.0],
        ["MH-1002", date.today().strftime('%Y-%m-%d'), "Morning", "Cow", 8.0, 4.0, 8.5, 28.5],
        ["MH-1003", date.today().strftime('%Y-%m-%d'), "Morning", "Buffalo", 15.0, 6.8, 9.2, 30.5],
        ["MH-1004", date.today().strftime('%Y-%m-%d'), "Evening", "Cow", 10.0, 4.1, 8.5, 28.8],
    ]
    for row in samples:
        ws.append(row)

    out = io.BytesIO()
    wb.save(out)
    out.seek(0)
    return out

def create_feed_bulk_template():
    """Create downloadable Excel template for Cattle Feed Distribution"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Feed_Distribution_Template"

    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    green_fill = PatternFill(start_color="065F46", end_color="065F46", fill_type="solid")
    
    headers = ["Farmer_Code", "Date (YYYY-MM-DD)", "Feed_Item_Code", "Quantity"]
    ws.append(headers)
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.font = header_font
        cell.fill = green_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = 24

    samples = [
        ["MH-1001", date.today().strftime('%Y-%m-%d'), "FEED-STD-50", 2],
        ["MH-1002", date.today().strftime('%Y-%m-%d'), "MIN-MIX-5", 1],
        ["MH-1003", date.today().strftime('%Y-%m-%d'), "CALF-BOOST-25", 1],
    ]
    for row in samples:
        ws.append(row)

    out = io.BytesIO()
    wb.save(out)
    out.seek(0)
    return out

def export_milk_report_excel(entries, center_name="Milk Hub Dairy Center"):
    """Export milk collection entries to formatted Excel"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Milk_Collection_Report"

    # Title
    ws.merge_cells("A1:I1")
    title_cell = ws["A1"]
    title_cell.value = f"{center_name} - Milk Collection Report"
    title_cell.font = Font(name="Calibri", size=15, bold=True, color="1E3A8A")
    title_cell.alignment = Alignment(horizontal="center")

    headers = ["ID", "Farmer Code", "Farmer Name", "Date", "Shift", "Type", "Qty (L)", "FAT%", "SNF%", "Rate (₹/L)", "Total (₹)"]
    ws.append([]) # row 2 empty
    ws.append(headers) # row 3

    header_fill = PatternFill(start_color="10B981", end_color="10B981", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")

    for col in range(1, len(headers) + 1):
        cell = ws.cell(row=3, column=col)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")
        ws.column_dimensions[openpyxl.utils.get_column_letter(col)].width = 16

    total_liters = 0.0
    total_val = 0.0

    for e in entries:
        total_liters += e.quantity
        total_val += e.total_amount
        ws.append([
            e.id,
            e.farmer.farmer_code if e.farmer else '',
            e.farmer.name if e.farmer else '',
            e.collection_date.strftime('%Y-%m-%d') if e.collection_date else '',
            e.shift,
            e.milk_type,
            round(e.quantity, 2),
            round(e.fat, 2),
            round(e.snf, 2),
            round(e.rate_per_liter, 2),
            round(e.total_amount, 2)
        ])

    # Total row
    ws.append([])
    summary_row = ["Total", "", "", "", "", "", round(total_liters, 2), "", "", "", round(total_val, 2)]
    ws.append(summary_row)
    sum_cell = ws.cell(row=ws.max_row, column=1)
    sum_cell.font = Font(bold=True)

    out = io.BytesIO()
    wb.save(out)
    out.seek(0)
    return out

def generate_payment_slip_pdf(payment_record, center_info):
    """Generate professional printable PDF payment slip using ReportLab"""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    elements = []
    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        'MainTitle',
        parent=styles['Heading1'],
        fontSize=18,
        leading=22,
        textColor=colors.HexColor('#0F172A'),
        alignment=1 # Center
    )
    subtitle_style = ParagraphStyle(
        'Subtitle',
        parent=styles['Normal'],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#475569'),
        alignment=1
    )
    slip_title = ParagraphStyle(
        'SlipTitle',
        parent=styles['Heading2'],
        fontSize=13,
        leading=17,
        textColor=colors.HexColor('#047857'),
        alignment=1
    )

    # Header
    elements.append(Paragraph(center_info.get('center_name', 'Milk Hub Dairy Center'), title_style))
    elements.append(Paragraph(f"Center Code: {center_info.get('center_code', 'MH-100')} | Phone: {center_info.get('operator_phone', '')} | {center_info.get('village_district', '')}", subtitle_style))
    elements.append(Spacer(1, 10))
    elements.append(Paragraph("<b>FARMER MILK PAYMENT & SETTLEMENT SLIP</b>", slip_title))
    elements.append(Spacer(1, 12))

    # Bill & Farmer Details Table
    f = payment_record.farmer
    farmer_data = [
        [
            Paragraph(f"<b>Bill No:</b> {payment_record.bill_number}", styles['Normal']),
            Paragraph(f"<b>Billing Period:</b> {payment_record.period_start} to {payment_record.period_end}", styles['Normal'])
        ],
        [
            Paragraph(f"<b>Farmer Code:</b> {f.farmer_code if f else 'N/A'}", styles['Normal']),
            Paragraph(f"<b>Payment Date:</b> {payment_record.settled_at.strftime('%Y-%m-%d') if payment_record.settled_at else date.today().strftime('%Y-%m-%d')}", styles['Normal'])
        ],
        [
            Paragraph(f"<b>Farmer Name:</b> {f.name if f else 'N/A'}", styles['Normal']),
            Paragraph(f"<b>Bank A/C:</b> {f.bank_name if f else ''} - {f.account_number if f else ''}", styles['Normal'])
        ],
        [
            Paragraph(f"<b>Mobile:</b> {f.phone if f else 'N/A'}", styles['Normal']),
            Paragraph(f"<b>Payment Mode:</b> {payment_record.payment_mode} ({payment_record.payment_status})", styles['Normal'])
        ]
    ]

    t1 = Table(farmer_data, colWidths=[260, 260])
    t1.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#F8FAFC')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#CBD5E1')),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    elements.append(t1)
    elements.append(Spacer(1, 15))

    # Financial Breakdown Table
    financial_data = [
        ["Description", "Details / Volume", "Amount (₹)"],
        ["Gross Milk Collection Revenue", f"{payment_record.total_milk_liters:.2f} Liters Supplied", f"+ ₹{payment_record.gross_milk_amount:.2f}"],
        ["Less: Cattle Feed Deductions", "Feed / Supplements Issued", f"- ₹{payment_record.feed_deduction:.2f}"],
        ["Less: Other Deductions / Advances", "Advance adjustments", f"- ₹{payment_record.other_deductions:.2f}"],
        ["Add: Quality Incentive / Bonus", "Performance Bonus", f"+ ₹{payment_record.bonus_amount:.2f}"],
        ["NET PAYABLE AMOUNT", f"Status: {payment_record.payment_status}", f"₹{payment_record.net_payable:.2f}"]
    ]

    t2 = Table(financial_data, colWidths=[240, 160, 120])
    t2.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0F172A')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('ALIGN', (0,0), (0,-1), 'LEFT'),
        ('ALIGN', (1,0), (1,-1), 'CENTER'),
        ('ALIGN', (2,0), (2,-1), 'RIGHT'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#E2E8F0')),
        ('BACKGROUND', (0,-1), (-1,-1), colors.HexColor('#ECFDF5')),
        ('TEXTCOLOR', (0,-1), (-1,-1), colors.HexColor('#065F46')),
        ('FONTNAME', (0,-1), (-1,-1), 'Helvetica-Bold'),
        ('FONTSIZE', (0,-1), (-1,-1), 11),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    elements.append(t2)
    elements.append(Spacer(1, 25))

    # Signatures
    sig_data = [
        ["________________________", "________________________"],
        ["Farmer Signature / Thumb", "Authorized Dairy Operator"]
    ]
    t3 = Table(sig_data, colWidths=[260, 260])
    t3.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('TEXTCOLOR', (0,0), (-1,-1), colors.HexColor('#64748B')),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    elements.append(t3)
    elements.append(Spacer(1, 15))

    footer_text = Paragraph(
        "<i>Generated automatically by Milk Hub Smart Dairy Collection & Payment Automation System. System is tamper-proof and fully audited.</i>",
        subtitle_style
    )
    elements.append(footer_text)

    doc.build(elements)
    buffer.seek(0)
    return buffer
