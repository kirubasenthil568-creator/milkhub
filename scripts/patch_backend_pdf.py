import sys
sys.stdout.reconfigure(encoding='utf-8')

with open('backend/app.py', 'r', encoding='utf-8') as f:
    content = f.read()

target_pdf_query = """            cur.execute(\"\"\"
                SELECT user_id, COALESCE(SUM(quantity), 0) AS total_litres, COALESCE(SUM(total_amount), 0) AS total_milk
                FROM milk_records WHERE author_id = %s AND date BETWEEN %s AND %s
                GROUP BY user_id
            \"\"\", (author_id, from_date, to_date))"""

replacement_pdf_query = """            cur.execute(\"\"\"
                SELECT user_id, 
                       COALESCE(SUM(quantity), 0) AS total_litres, 
                       COALESCE(SUM(total_amount), 0) AS total_milk,
                       COUNT(CASE WHEN payment_status != 'Paid' THEN 1 END) AS unpaid_count,
                       COUNT(*) AS total_count
                FROM milk_records WHERE author_id = %s AND date BETWEEN %s AND %s
                GROUP BY user_id
            \"\"\", (author_id, from_date, to_date))"""

target_pdf_table = """            table_data = [
                ["ID", "Name", "Total Litres", "Feed Details", "Feed Ded (₹)", "Adv/Pay (-)", "Total Amt (₹)"]
            ]
            pdf_col_widths = [40, 115, 65, 110, 65, 65, 60]"""

replacement_pdf_table = """            table_data = [
                ["ID", "Name", "Total Litres", "Feed Details", "Feed Ded (₹)", "Adv/Pay (-)", "Total Amt (₹)", "Status"]
            ]
            pdf_col_widths = [35, 100, 60, 95, 55, 55, 60, 60]"""

target_pdf_row = """                table_data.append([
                    f"#{u_id}",
                    mu.get("user_name") or "--",
                    f"{float(t_litres):.2f} L",
                    f_desc[:25] + ('...' if len(f_desc) > 25 else ''),
                    f"₹{float(f_amt):.2f}" if f_amt > 0 else "-",
                    f"₹{float(adv_and_pay):.2f}" if adv_and_pay > 0 else "-",
                    f"₹{float(net_tot):.2f}"
                ])"""

replacement_pdf_row = """                unpaid_count = int(m_rec.get("unpaid_count") or 0)
                tot_count = int(m_rec.get("total_count") or 0)
                if tot_count > 0:
                    is_set = (unpaid_count == 0) or (p_amt >= t_milk and net_tot <= 0)
                else:
                    is_set = (net_tot <= 0)
                status_str = "Settled" if is_set else "Not Settled"

                table_data.append([
                    f"#{u_id}",
                    mu.get("user_name") or "--",
                    f"{float(t_litres):.2f} L",
                    f_desc[:25] + ('...' if len(f_desc) > 25 else ''),
                    f"₹{float(f_amt):.2f}" if f_amt > 0 else "-",
                    f"₹{float(adv_and_pay):.2f}" if adv_and_pay > 0 else "-",
                    f"₹{float(net_tot):.2f}",
                    status_str
                ])"""

target_pdf_tot = """            table_data.append([
                "Total",
                f"{len(mem_users)} Members",
                f"{float(tot_l_sum):.2f} L",
                "-",
                f"₹{float(tot_f_sum):.2f}",
                f"₹{float(tot_ap_sum):.2f}",
                f"₹{float(tot_net_sum):.2f}"
            ])"""

replacement_pdf_tot = """            table_data.append([
                "Total",
                f"{len(mem_users)} Members",
                f"{float(tot_l_sum):.2f} L",
                "-",
                f"₹{float(tot_f_sum):.2f}",
                f"₹{float(tot_ap_sum):.2f}",
                f"₹{float(tot_net_sum):.2f}",
                "—"
            ])"""

replacements = [
    (target_pdf_query, replacement_pdf_query, "pdf overall query with settlement counts"),
    (target_pdf_table, replacement_pdf_table, "pdf table header with Status column"),
    (target_pdf_row, replacement_pdf_row, "pdf table row with status"),
    (target_pdf_tot, replacement_pdf_tot, "pdf table total row with status dash")
]

all_ok = True
for target, replacement, desc in replacements:
    if target in content:
        content = content.replace(target, replacement, 1)
        print(f"[OK] Replaced {desc} (LF)")
    elif target.replace("\n", "\r\n") in content:
        content = content.replace(target.replace("\n", "\r\n"), replacement.replace("\n", "\r\n"), 1)
        print(f"[OK] Replaced {desc} (CRLF)")
    else:
        print(f"[FAIL] Could not find target for {desc}")
        all_ok = False

if all_ok:
    with open('backend/app.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print("All backend PDF replacements succeeded!")
else:
    print("Aborting backend PDF replacements.")
