with open('backend/app.py', 'r', encoding='utf-8') as f:
    text = f.read()

target1 = """SELECT id, date, 'MILK' AS type, CONCAT(shift, ' - ', quantity, ' L') AS description,
                   total_amount AS credit, 0.00 AS debit, payment_status, payment_utr, payment_date
            FROM milk_records"""
replacement1 = """SELECT id, date, 'MILK' AS type, CONCAT(shift, ' - ', quantity, ' L') AS description,
                   total_amount AS credit, 0.00 AS debit, payment_status, payment_utr, payment_date, quantity
            FROM milk_records"""

target2 = """"bank_account_no": mu.get("bank_account_no") or "-",
                    "total_litres": float(round(t_litres, 2)),"""
replacement2 = """"bank_account_no": mu.get("bank_account_no") or "-",
                    "ifsc_code": mu.get("ifsc_code") or "-",
                    "total_litres": float(round(t_litres, 2)),"""

target3 = """        # Calculate exact settlement breakdown components
        milk_total = sum(Decimal(str(m["credit"] or "0.00")) for m in period_milk)"""
replacement3 = """        # Calculate exact settlement breakdown components
        milk_total = sum(Decimal(str(m["credit"] or "0.00")) for m in period_milk)
        member_total_litres = sum(Decimal(str(m.get("quantity") or "0.00")) for m in period_milk)"""

target4 = """            # Rollup totals for overall view
            milk_total = sum(Decimal(str(m["total_milk_amount"])) for m in overall_members)"""
replacement4 = """            # Rollup totals for overall view
            member_total_litres = sum(Decimal(str(m["total_litres"])) for m in overall_members)
            milk_total = sum(Decimal(str(m["total_milk_amount"])) for m in overall_members)"""

target5 = """        return jsonify(
            success=True,
            from_date=from_date,
            to_date=to_date,
            opening_balance=float(round(opening_balance, 2)),
            closing_balance=float(round(closing_balance, 2)),
            total_credit=float(round(total_credits, 2)),
            total_debit=float(round(total_debits, 2)),
            milk_total=float(round(milk_total, 2)),"""
replacement5 = """        return jsonify(
            success=True,
            from_date=from_date,
            to_date=to_date,
            total_litres=float(round(member_total_litres, 2)),
            opening_balance=float(round(opening_balance, 2)),
            closing_balance=float(round(closing_balance, 2)),
            total_credit=float(round(total_credits, 2)),
            total_debit=float(round(total_debits, 2)),
            milk_total=float(round(milk_total, 2)),"""

target6 = """    status_str = clean_str(data.get("status") or ("SETTLED" if data.get("settled") else "NOT_SETTLED")).upper()
    is_settle = status_str in ("SETTLED", "PAID", "TRUE", "1")"""
replacement6 = """    if data.get("is_settled") is not None:
        is_settle = bool(data.get("is_settled"))
    else:
        status_str = clean_str(data.get("status") or ("SETTLED" if data.get("settled") else "NOT_SETTLED")).upper()
        is_settle = status_str in ("SETTLED", "PAID", "TRUE", "1")"""

assert target1 in text, "target1 not found"
assert target2 in text, "target2 not found"
assert target3 in text, "target3 not found"
assert target4 in text, "target4 not found"
assert target5 in text, "target5 not found"
assert target6 in text, "target6 not found"

text = text.replace(target1, replacement1, 1)
text = text.replace(target2, replacement2, 1)
text = text.replace(target3, replacement3, 1)
text = text.replace(target4, replacement4, 1)
text = text.replace(target5, replacement5, 1)
text = text.replace(target6, replacement6, 1)

with open('backend/app.py', 'w', encoding='utf-8') as f:
    f.write(text)

print("SUCCESS: backend/app.py updated")
