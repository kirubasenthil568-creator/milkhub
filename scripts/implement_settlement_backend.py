import os
import sys

with open('backend/app.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Add api_admin_set_payout_settlement_status right after api_admin_record_payout
endpoint_code = """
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
        con.close()
"""

# 2. Update api_farmer_passbook return block
old_return_block = """        member_details = {
            "user_id": user_row.get("user_id") or user_id,
            "user_name": user_row.get("user_name") or "--",
            "phone": user_row.get("phone") or "Not Provided"
        }

        return jsonify(
            success=True,
            from_date=from_date,
            to_date=to_date,
            opening_balance=float(round(opening_balance, 2)),
            closing_balance=float(round(closing_balance, 2)),
            total_credit=float(round(total_credits, 2)),
            total_debit=float(round(total_debits, 2)),
            milk_total=float(round(milk_total, 2)),
            feed_total=float(round(feed_total, 2)),
            final_amount=float(round(final_amount, 2)),
            advance_total=float(round(advance_total, 2)),
            payout_total=float(round(payout_total, 2)),
            cash_to_hand_over=float(round(cash_to_hand_over, 2)),
            member_details=member_details,
            bank_details=bank_details,
            last_received_payment=last_received_payment,
            payment_schedule=payment_schedule,
            rows=ledger_rows
        )"""

new_passbook_block = """        member_details = {
            "user_id": user_row.get("user_id") or user_id,
            "user_name": user_row.get("user_name") or "--",
            "phone": user_row.get("phone") or "Not Provided"
        }

        # Calculate member-wise rollups for Overall Record view
        overall_members = []
        if user_id == "OVERALL":
            cur.execute(\"\"\"
                SELECT user_id, user_name, phone, bank_name, bank_account_no, ifsc_code
                FROM users WHERE author_id = %s
                ORDER BY CAST(user_id AS UNSIGNED) ASC, user_id ASC
            \"\"\", (author_id,))
            mem_users = cur.fetchall()

            cur.execute(\"\"\"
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
            milk_map = {str(r["user_id"]): r for r in cur.fetchall()}

            if has_author_feed:
                cur.execute(\"\"\"
                    SELECT user_id, feed_type, COALESCE(SUM(quantity), 0) AS qty, COALESCE(SUM(amount), 0) AS amt
                    FROM feed_details WHERE author_id = %s AND date BETWEEN %s AND %s
                    GROUP BY user_id, feed_type
                \"\"\", (author_id, from_date, to_date))
            else:
                cur.execute(\"\"\"
                    SELECT f.user_id, f.feed_type, COALESCE(SUM(f.quantity), 0) AS qty, COALESCE(SUM(f.amount), 0) AS amt
                    FROM feed_details f
                    JOIN users u ON f.user_id = u.user_id
                    WHERE u.author_id = %s AND f.date BETWEEN %s AND %s
                    GROUP BY f.user_id, f.feed_type
                \"\"\", (author_id, from_date, to_date))
            feed_rows = cur.fetchall()
            feed_map = {}
            for fr in feed_rows:
                u_id = str(fr["user_id"])
                if u_id not in feed_map:
                    feed_map[u_id] = {"items": [], "total_amt": Decimal("0.00")}
                item_str = f"{fr['feed_type']} ({float(fr['qty']):g})" if fr.get("feed_type") else f"{float(fr['qty']):g}"
                feed_map[u_id]["items"].append(item_str)
                feed_map[u_id]["total_amt"] += Decimal(str(fr["amt"] or "0.00"))

            cur.execute(\"\"\"
                SELECT user_id, COALESCE(SUM(amount), 0) AS total_adv
                FROM advances WHERE author_id = %s AND date BETWEEN %s AND %s
                GROUP BY user_id
            \"\"\", (author_id, from_date, to_date))
            adv_map = {str(r["user_id"]): Decimal(str(r["total_adv"] or "0.00")) for r in cur.fetchall()}

            cur.execute(\"\"\"
                SELECT user_id, COALESCE(SUM(amount), 0) AS total_pay
                FROM payouts WHERE author_id = %s AND date BETWEEN %s AND %s
                GROUP BY user_id
            \"\"\", (author_id, from_date, to_date))
            pay_map = {str(r["user_id"]): Decimal(str(r["total_pay"] or "0.00")) for r in cur.fetchall()}

            cur.execute(\"\"\"
                SELECT user_id, COALESCE(SUM(total_amount), 0) AS total_leg
                FROM milk_records WHERE author_id = %s AND payment_status = 'Paid'
                  AND ((payment_date IS NOT NULL AND DATE(payment_date) BETWEEN %s AND %s) OR (payment_date IS NULL AND date BETWEEN %s AND %s))
                GROUP BY user_id
            \"\"\", (author_id, from_date, to_date, from_date, to_date))
            leg_map = {str(r["user_id"]): Decimal(str(r["total_leg"] or "0.00")) for r in cur.fetchall()}

            for mu in mem_users:
                u_id = str(mu["user_id"])
                m_rec = milk_map.get(u_id, {})
                t_litres = Decimal(str(m_rec.get("total_litres") or "0.00"))
                t_milk = Decimal(str(m_rec.get("total_milk") or "0.00"))

                f_info = feed_map.get(u_id, {"items": [], "total_amt": Decimal("0.00")})
                f_desc = ", ".join(f_info["items"]) if f_info["items"] else "-"
                f_amt = f_info["total_amt"]

                a_amt = adv_map.get(u_id, Decimal("0.00"))
                p_amt = pay_map.get(u_id, Decimal("0.00")) + leg_map.get(u_id, Decimal("0.00"))
                adv_and_pay = a_amt + p_amt

                net_tot = t_milk - f_amt - adv_and_pay

                unpaid_count = int(m_rec.get("unpaid_count") or 0)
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
                })

            # Rollup totals for overall view
            milk_total = sum(Decimal(str(m["total_milk_amount"])) for m in overall_members)
            feed_total = sum(Decimal(str(m["feed_deduction"])) for m in overall_members)
            final_amount = milk_total - feed_total
            advance_total = sum(Decimal(str(m["advances_amount"])) for m in overall_members)
            payout_total = sum(Decimal(str(m["payouts_amount"])) for m in overall_members)
            closing_balance = sum(Decimal(str(m["net_amount"])) for m in overall_members)
            cash_to_hand_over = closing_balance
            is_single_settled = False
            single_pay_status = "OVERALL"
        else:
            # Single member settlement calculation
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
            single_pay_status = "SETTLED" if is_single_settled else "NOT_SETTLED"

        return jsonify(
            success=True,
            from_date=from_date,
            to_date=to_date,
            opening_balance=float(round(opening_balance, 2)),
            closing_balance=float(round(closing_balance, 2)),
            total_credit=float(round(total_credits, 2)),
            total_debit=float(round(total_debits, 2)),
            milk_total=float(round(milk_total, 2)),
            feed_total=float(round(feed_total, 2)),
            final_amount=float(round(final_amount, 2)),
            advance_total=float(round(advance_total, 2)),
            payout_total=float(round(payout_total, 2)),
            cash_to_hand_over=float(round(cash_to_hand_over, 2)),
            member_details=member_details,
            bank_details=bank_details,
            last_received_payment=last_received_payment,
            payment_schedule=payment_schedule,
            rows=ledger_rows,
            overall_members=overall_members,
            is_settled=bool(is_single_settled if user_id != "OVERALL" else False),
            payment_status=single_pay_status if user_id != "OVERALL" else "OVERALL"
        )"""

content_norm = content.replace('\r\n', '\n')

# Check insertion point for endpoint
target_record_payout_end = """        payout_id = cur.lastrowid

        con.commit()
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

if target_record_payout_end not in content_norm:
    print("ERROR: Could not find target_record_payout_end!")
    sys.exit(1)

content_norm = content_norm.replace(
    target_record_payout_end,
    target_record_payout_end + "\n" + endpoint_code,
    1
)
print("[OK] Injected api_admin_set_payout_settlement_status endpoint")

# Check replacement for passbook return block
if old_return_block not in content_norm:
    print("ERROR: Could not find old_return_block in content!")
    sys.exit(1)

content_norm = content_norm.replace(old_return_block, new_passbook_block, 1)
print("[OK] Updated api_farmer_passbook with overall_members and settlement status")

with open('backend/app.py', 'w', encoding='utf-8') as f:
    f.write(content_norm)

print("SUCCESS: backend/app.py patched completely!")
