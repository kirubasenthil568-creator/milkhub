import re

app_path = "backend/app.py"
content = open(app_path, "r", encoding="utf-8").read()

endpoint_code = '''
@app.route("/api/admin/member_bill/<user_id>", methods=["GET"])
@role_required("admin")
def api_admin_member_bill(user_id):
    """
    Returns itemized bill breakdown for a specific member:
    Opening balance + Total milk amount - Feed deduction - Advance cash recovered = Final amount to pay
    """
    aid, err = get_admin_tenant_id(request.args.get("author_id"))
    if err:
        return err
    author_id = aid
    user_id = clean_str(user_id)

    from datetime import date as dt_date, timedelta
    today = dt_date.today()
    start_date = clean_str(request.args.get("start_date") or request.args.get("from_date") or request.args.get("from"))
    end_date = clean_str(request.args.get("end_date") or request.args.get("to_date") or request.args.get("to"))
    if not start_date:
        start_date = str(dt_date(today.year, today.month, 1))
    if not end_date:
        if today.month == 12:
            next_month = dt_date(today.year + 1, 1, 1)
        else:
            next_month = dt_date(today.year, today.month + 1, 1)
        end_date = str(next_month - timedelta(days=1))

    con = get_db()
    cur = con.cursor(dictionary=True)
    try:
        _ensure_financial_columns(cur)
        cur.execute("SELECT user_id, user_name, phone, bank_name, bank_account_no, ifsc_code FROM users WHERE author_id = %s AND user_id = %s", (author_id, user_id))
        user_row = cur.fetchone()
        if not user_row:
            return jsonify(status="error", success=False, error="Member not found under your center"), 404

        # Opening balance before start_date
        cur.execute("SELECT COALESCE(SUM(total_amount), 0) AS m_prior FROM milk_records WHERE author_id=%s AND user_id=%s AND date < %s", (author_id, user_id, start_date))
        m_prior = Decimal(str((cur.fetchone() or {}).get("m_prior") or "0.00"))

        cur.execute("SELECT COALESCE(SUM(amount), 0) AS p_prior FROM payouts WHERE author_id=%s AND user_id=%s AND date < %s", (author_id, user_id, start_date))
        p_prior = Decimal(str((cur.fetchone() or {}).get("p_prior") or "0.00"))

        cur.execute("""
            SELECT COUNT(*) AS cnt FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'feed_details' AND COLUMN_NAME = 'author_id'
        """)
        has_feed_aid = int((cur.fetchone() or {}).get("cnt") or 0) > 0

        if has_feed_aid:
            cur.execute("SELECT COALESCE(SUM(amount), 0) AS f_prior FROM feed_details WHERE author_id=%s AND user_id=%s AND date < %s", (author_id, user_id, start_date))
        else:
            cur.execute("SELECT COALESCE(SUM(f.amount), 0) AS f_prior FROM feed_details f JOIN users u ON f.user_id=u.user_id WHERE u.author_id=%s AND f.user_id=%s AND f.date < %s", (author_id, user_id, start_date))
        f_prior = Decimal(str((cur.fetchone() or {}).get("f_prior") or "0.00"))

        opening_balance = m_prior - p_prior - f_prior

        # Total milk in period
        cur.execute("SELECT COALESCE(SUM(total_amount), 0) AS total_milk FROM milk_records WHERE author_id=%s AND user_id=%s AND date >= %s AND date <= %s", (author_id, user_id, start_date, end_date))
        total_milk = Decimal(str((cur.fetchone() or {}).get("total_milk") or "0.00"))

        # Feed in period
        if has_feed_aid:
            cur.execute("SELECT COALESCE(SUM(amount), 0) AS total_feed FROM feed_details WHERE author_id=%s AND user_id=%s AND date >= %s AND date <= %s", (author_id, user_id, start_date, end_date))
        else:
            cur.execute("SELECT COALESCE(SUM(f.amount), 0) AS total_feed FROM feed_details f JOIN users u ON f.user_id=u.user_id WHERE u.author_id=%s AND f.user_id=%s AND f.date >= %s AND f.date <= %s", (author_id, user_id, start_date, end_date))
        total_feed = Decimal(str((cur.fetchone() or {}).get("total_feed") or "0.00"))

        # Open advances to be recovered
        cur.execute("SELECT COALESCE(SUM(GREATEST(0, amount - recovered)), 0) AS open_advance FROM advances WHERE author_id=%s AND user_id=%s AND status = 'OPEN'", (author_id, user_id))
        advance_recovered = Decimal(str((cur.fetchone() or {}).get("open_advance") or "0.00"))

        # Already paid in this cycle
        cur.execute("SELECT COALESCE(SUM(amount), 0) AS paid_cycle FROM payouts WHERE author_id=%s AND user_id=%s AND date >= %s AND date <= %s", (author_id, user_id, start_date, end_date))
        paid_cycle = Decimal(str((cur.fetchone() or {}).get("paid_cycle") or "0.00"))

        final_amount = opening_balance + total_milk - total_feed - advance_recovered - paid_cycle
        final_amount_rounded = round(float(final_amount), 2)

        if final_amount_rounded <= 0.0:
            if total_milk > 0 or paid_cycle > 0:
                payment_status = "Paid"
            else:
                payment_status = "No dues"
            can_disburse = False
            lockout_reason = "Member has no dues or owes money to the center. Payout cannot be disbursed."
        else:
            payment_status = "Not paid"
            can_disburse = True
            lockout_reason = None

        return jsonify(
            status="success",
            success=True,
            user_id=user_id,
            user_name=user_row.get("user_name") or user_id,
            phone=user_row.get("phone") or "",
            bank_name=user_row.get("bank_name") or "",
            bank_account_no=mask(user_row.get("bank_account_no"), keep=4) if user_row.get("bank_account_no") else "--",
            ifsc_code=user_row.get("ifsc_code") or "",
            start_date=start_date,
            end_date=end_date,
            opening_balance=round(float(opening_balance), 2),
            total_milk_amount=round(float(total_milk), 2),
            feed_deduction=round(float(total_feed), 2),
            advance_cash_recovered=round(float(advance_recovered), 2),
            paid_cycle=round(float(paid_cycle), 2),
            final_amount_to_pay=final_amount_rounded,
            payment_status=payment_status,
            can_disburse=can_disburse,
            lockout_reason=lockout_reason
        )
    except Exception as e:
        app.logger.error("Error in api_admin_member_bill: %s", str(e))
        return jsonify(status="error", success=False, error="Something went wrong"), 500
    finally:
        cur.close()
        con.close()
'''

marker = "# ============================================================\n# \u2705 PAYOUT & ADVANCE ACTIVITY STREAM"
if "/api/admin/member_bill/<user_id>" not in content:
    content = content.replace(marker, endpoint_code + "\n\n" + marker)
    open(app_path, "w", encoding="utf-8").write(content)
    print("Added api_admin_member_bill successfully!")
else:
    print("Already present!")
