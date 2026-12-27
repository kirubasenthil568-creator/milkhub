app_path = "backend/app.py"
content = open(app_path, "r", encoding="utf-8").read()

target1 = '''        cur.execute("""
            SELECT COALESCE(SUM(GREATEST(0, amount - recovered)), 0) AS open_advance
            FROM advances
            WHERE author_id = %s AND user_id = %s AND status = 'OPEN'
        """, (author_id, user_id))
        m_open_adv = Decimal(str((cur.fetchone() or {}).get("open_advance") or "0.00"))

        cur.execute("""
            SELECT COALESCE(SUM(amount), 0) AS cycle_payouts
            FROM payouts
            WHERE author_id = %s AND user_id = %s AND date >= %s AND date <= %s
        """, (author_id, user_id, start_date, end_date))
        m_cycle_pay = Decimal(str((cur.fetchone() or {}).get("cycle_payouts") or "0.00"))

        closing_balance = m_milk - m_feed - m_open_adv - m_cycle_pay'''

replacement1 = '''        cur.execute("""
            SELECT COALESCE(SUM(GREATEST(0, amount - recovered)), 0) AS open_adv,
                   COALESCE(SUM(recovered), 0) AS rec_adv
            FROM advances
            WHERE author_id = %s AND user_id = %s
        """, (author_id, user_id))
        adv_res = cur.fetchone() or {}
        m_open_adv = Decimal(str(adv_res.get("open_adv") or "0.00"))
        m_rec_adv = Decimal(str(adv_res.get("rec_adv") or "0.00"))

        cur.execute("""
            SELECT COALESCE(SUM(amount), 0) AS cycle_payouts
            FROM payouts
            WHERE author_id = %s AND user_id = %s AND date >= %s AND date <= %s
        """, (author_id, user_id, start_date, end_date))
        m_cycle_pay = Decimal(str((cur.fetchone() or {}).get("cycle_payouts") or "0.00"))

        closing_balance = m_milk - m_feed - m_open_adv - m_rec_adv - m_cycle_pay'''

if target1 in content:
    content = content.replace(target1, replacement1)
    print("Replaced in execute_payout!")

target2 = '''        # Open advances to be recovered
        cur.execute("SELECT COALESCE(SUM(GREATEST(0, amount - recovered)), 0) AS open_advance FROM advances WHERE author_id=%s AND user_id=%s AND status = 'OPEN'", (author_id, user_id))
        advance_recovered = Decimal(str((cur.fetchone() or {}).get("open_advance") or "0.00"))'''

replacement2 = '''        # Advances to be recovered / already recovered
        cur.execute("SELECT COALESCE(SUM(GREATEST(0, amount - recovered)), 0) AS open_adv, COALESCE(SUM(recovered), 0) AS rec_adv FROM advances WHERE author_id=%s AND user_id=%s", (author_id, user_id))
        adv_row = cur.fetchone() or {}
        advance_recovered = Decimal(str(adv_row.get("open_adv") or "0.00")) + Decimal(str(adv_row.get("rec_adv") or "0.00"))'''

if target2 in content:
    content = content.replace(target2, replacement2)
    print("Replaced in member_bill!")

open(app_path, "w", encoding="utf-8").write(content)
print("Updated backend/app.py successfully!")
