import sys
sys.stdout.reconfigure(encoding='utf-8')

with open('backend/app.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Add set_payout_settlement_status endpoint right after record_payout
target_endpoint_insert = """        con.commit()
        return jsonify(
            success=True,
            message=f"Payout of ₹{amount:.2f} recorded successfully for member {user_id}.",
            payout_id=payout_id
        )
    except Exception as e:
        con.rollback()
        app.logger.error("Internal error in record_payout: %s", str(e))
        return jsonify(success=False, error="Something went wrong"), 500
    finally:
        cur.close()
        con.close()"""

new_endpoint_code = """        con.commit()
        return jsonify(
            success=True,
            message=f"Payout of ₹{amount:.2f} recorded successfully for member {user_id}.",
            payout_id=payout_id
        )
    except Exception as e:
        con.rollback()
        app.logger.error("Internal error in record_payout: %s", str(e))
        return jsonify(success=False, error="Something went wrong"), 500
    finally:
        cur.close()
        con.close()


@app.route("/api/admin/set_payout_settlement_status", methods=["POST"])
@role_required("admin")
def api_admin_set_payout_settlement_status():
    \"\"\"
    Sets whether a member's payment for the given period is Settled or Not Settled.
    - If status == 'SETTLED' (or True):
      Updates milk_records for author_id, user_id in date range to payment_status = 'Paid'.
    - If status == 'NOT_SETTLED' (or False):
      Updates milk_records for author_id, user_id in date range to payment_status = 'Pending'.
    \"\"\"
    data = request.get_json(silent=True) or {}
    aid, err = get_admin_tenant_id(data.get("author_id"))
    if err:
        return err
    author_id = aid

    user_id = clean_str(data.get("user_id"))
    if not user_id or user_id == "OVERALL":
        return jsonify(success=False, error="Valid Member user_id is required"), 400

    from_date = clean_str(data.get("from_date") or data.get("from"))
    to_date = clean_str(data.get("to_date") or data.get("to"))
    status_str = clean_str(data.get("status") or ("SETTLED" if data.get("settled") else "NOT_SETTLED")).upper()
    is_settle = status_str in ("SETTLED", "PAID", "TRUE", "1")

    from datetime import date as dt_date, timedelta
    today = dt_date.today()
    if not from_date:
        from_date = str(dt_date(today.year, today.month, 1))
    if not to_date:
        if today.month == 12:
            next_month = dt_date(today.year + 1, 1, 1)
        else:
            next_month = dt_date(today.year, today.month + 1, 1)
        to_date = str(next_month - timedelta(days=1))

    con = get_db()
    con.autocommit = False
    cur = con.cursor(dictionary=True)
    try:
        cur.execute("SELECT user_id, user_name FROM users WHERE author_id = %s AND user_id = %s", (author_id, user_id))
        user_row = cur.fetchone()
        if not user_row:
            return jsonify(success=False, error=f"Member {user_id} not found under your author account"), 404

        u_name = user_row["user_name"]

        if is_settle:
            ref_no = clean_str(data.get("reference_no") or f"SETTLE-{today.strftime('%Y%m%d')}")[:50]
            cur.execute(\"\"\"
                UPDATE milk_records
                SET payment_status = 'Paid',
                    payment_date = NOW(),
                    payment_utr = %s
                WHERE author_id = %s AND user_id = %s AND date BETWEEN %s AND %s AND payment_status != 'Paid'
            \"\"\", (ref_no, author_id, user_id, from_date, to_date))
            updated_count = cur.rowcount
            msg = f"Payment marked as Settled for {u_name} ({updated_count} records updated)."
        else:
            cur.execute(\"\"\"
                UPDATE milk_records
                SET payment_status = 'Pending',
                    payment_date = NULL,
                    payment_utr = NULL
                WHERE author_id = %s AND user_id = %s AND date BETWEEN %s AND %s AND payment_status = 'Paid'
            \"\"\", (author_id, user_id, from_date, to_date))
            reverted_count = cur.rowcount
            msg = f"Payment marked as Not Settled (Pending) for {u_name} ({reverted_count} records reopened)."

        con.commit()
        return jsonify(
            success=True,
            message=msg,
            user_id=user_id,
            user_name=u_name,
            is_settled=is_settle,
            payment_status="SETTLED" if is_settle else "NOT_SETTLED"
        )
    except Exception as e:
        con.rollback()
        app.logger.error("Error setting payout settlement status: %s", str(e))
        return jsonify(success=False, error="Failed to update settlement status"), 500
    finally:
        cur.close()
        con.close()"""

# 2. Update overall_members calculation in api_farmer_passbook
target_milk_map = """            cur.execute(\"\"\"
                SELECT user_id, COALESCE(SUM(quantity), 0) AS total_litres, COALESCE(SUM(total_amount), 0) AS total_milk
                FROM milk_records WHERE author_id = %s AND date BETWEEN %s AND %s
                GROUP BY user_id
            \"\"\", (author_id, from_date, to_date))
            milk_map = {str(r["user_id"]): r for r in cur.fetchall()}"""

new_milk_map = """            cur.execute(\"\"\"
                SELECT user_id, 
                       COALESCE(SUM(quantity), 0) AS total_litres, 
                       COALESCE(SUM(total_amount), 0) AS total_milk,
                       COALESCE(SUM(CASE WHEN payment_status = 'Paid' THEN total_amount ELSE 0 END), 0) AS paid_milk,
                       COALESCE(SUM(CASE WHEN payment_status != 'Paid' THEN total_amount ELSE 0 END), 0) AS unpaid_milk,
                       COUNT(CASE WHEN payment_status != 'Paid' THEN 1 END) AS unpaid_count,
                       COUNT(*) AS total_count
                FROM milk_records WHERE author_id = %s AND date BETWEEN %s AND %s
                GROUP BY user_id
            \"\"\", (author_id, from_date, to_date))
            milk_map = {str(r["user_id"]): r for r in cur.fetchall()}"""

target_overall_append = """                overall_members.append({
                    "id": u_id,
                    "user_id": u_id,
                    "name": mu.get("user_name") or "--",
                    "user_name": mu.get("user_name") or "--",
                    "phone": mu.get("phone") or "-",
                    "bank_name": mu.get("bank_name") or "-",
                    "bank_account_no": mu.get("bank_account_no") or "-",
                    "total_litres": float(round(t_litres, 2)),
                    "total_milk_amount": float(round(t_milk, 2)),
                    "feed_details": f_desc,
                    "feed_deduction": float(round(f_amt, 2)),
                    "advances_and_payouts": float(round(adv_and_pay, 2)),
                    "advances_amount": float(round(a_amt, 2)),
                    "payouts_amount": float(round(p_amt, 2)),
                    "total_amount": float(round(net_tot, 2)),
                    "net_amount": float(round(net_tot, 2))
                })"""

new_overall_append = """                unpaid_count = int(m_rec.get("unpaid_count") or 0)
                tot_count = int(m_rec.get("total_count") or 0)
                paid_milk = Decimal(str(m_rec.get("paid_milk") or "0.00"))

                if tot_count > 0:
                    is_settled = (unpaid_count == 0) or (p_amt >= t_milk and net_tot <= 0)
                else:
                    is_settled = (net_tot <= 0)
                
                pay_status = "SETTLED" if is_settled else "NOT_SETTLED"

                overall_members.append({
                    "id": u_id,
                    "user_id": u_id,
                    "name": mu.get("user_name") or "--",
                    "user_name": mu.get("user_name") or "--",
                    "phone": mu.get("phone") or "-",
                    "bank_name": mu.get("bank_name") or "-",
                    "bank_account_no": mu.get("bank_account_no") or "-",
                    "total_litres": float(round(t_litres, 2)),
                    "total_milk_amount": float(round(t_milk, 2)),
                    "feed_details": f_desc,
                    "feed_deduction": float(round(f_amt, 2)),
                    "advances_and_payouts": float(round(adv_and_pay, 2)),
                    "advances_amount": float(round(a_amt, 2)),
                    "payouts_amount": float(round(p_amt, 2)),
                    "total_amount": float(round(net_tot, 2)),
                    "net_amount": float(round(net_tot, 2)),
                    "is_settled": bool(is_settled),
                    "payment_status": pay_status,
                    "paid_milk": float(round(paid_milk, 2)),
                    "unpaid_count": unpaid_count,
                    "total_count": tot_count
                })"""

# 3. Add single-member settlement calculation
target_single_member_return = """        closing_balance = running_balance
        cash_to_hand_over = closing_balance"""

new_single_member_calc = """        closing_balance = running_balance
        cash_to_hand_over = closing_balance

        # Calculate single member settlement status for this period
        cur.execute(\"\"\"
            SELECT COUNT(*) AS total_count,
                   COUNT(CASE WHEN payment_status != 'Paid' THEN 1 END) AS unpaid_count,
                   COALESCE(SUM(total_amount), 0) AS total_milk
            FROM milk_records
            WHERE author_id = %s AND user_id = %s AND date BETWEEN %s AND %s
        \"\"\", (author_id, user_id, from_date, to_date))
        s_chk = cur.fetchone() or {}
        s_tot = int(s_chk.get("total_count") or 0)
        s_unpaid = int(s_chk.get("unpaid_count") or 0)
        if s_tot > 0:
            is_single_settled = (s_unpaid == 0) or (payout_total >= milk_total and closing_balance <= 0)
        else:
            is_single_settled = (closing_balance <= 0)
        single_pay_status = "SETTLED" if is_single_settled else "NOT_SETTLED" """

target_return_dict = """            last_received_payment=last_received_payment,
            payment_schedule=payment_schedule,
            rows=ledger_rows,
            overall_members=overall_members
        )"""

new_return_dict = """            last_received_payment=last_received_payment,
            payment_schedule=payment_schedule,
            rows=ledger_rows,
            overall_members=overall_members,
            is_settled=bool(is_single_settled if user_id != "OVERALL" else False),
            payment_status=single_pay_status if user_id != "OVERALL" else "OVERALL"
        )"""

# Perform replacements
replacements = [
    (target_endpoint_insert, new_endpoint_code, "set_payout_settlement_status endpoint"),
    (target_milk_map, new_milk_map, "overall milk map with settlement counts"),
    (target_overall_append, new_overall_append, "overall_members dict with payment_status"),
    (target_single_member_return, new_single_member_calc, "single member settlement calc"),
    (target_return_dict, new_return_dict, "passbook return dict with is_settled & payment_status")
]

all_ok = True
for target, replacement, desc in replacements:
    # Try LF and CRLF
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
    print("All backend replacements succeeded!")
else:
    print("Some replacements failed. Aborting write.")
