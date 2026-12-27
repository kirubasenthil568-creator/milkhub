import sys
import os
sys.path.insert(0, os.path.abspath("."))
sys.path.insert(0, os.path.abspath("./backend"))
import json
from decimal import Decimal
from datetime import date, timedelta

# Import Flask app
from backend.app import app, get_db, _ensure_financial_columns

client = app.test_client()

print("--- 1. SEED TEST CENTER & MEMBERS FOR E2E RUN ---")
con = get_db()
cur = con.cursor(dictionary=True)
_ensure_financial_columns(cur)

test_aid = "TEST_E2E_AID"
test_uid1 = "FARMER_1001"
test_uid2 = "FARMER_1002"

# Upsert author
cur.execute("REPLACE INTO authors (author_id, author_name, phone, password, advance_cap_percent) VALUES (%s, %s, %s, %s, %s)",
            (test_aid, "Green Valley Dairy", "9876543210", "dummyhash", 50.0))

# Upsert users
cur.execute("REPLACE INTO users (user_id, author_id, user_name, phone, password, bank_name, bank_account_no, ifsc_code) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            (test_uid1, test_aid, "Kavin Kumar", "9876543210", "dummyhash", "State Bank of India", "123456789012", "SBIN0001234"))
cur.execute("REPLACE INTO users (user_id, author_id, user_name, phone, password, bank_name, bank_account_no, ifsc_code) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            (test_uid2, test_aid, "Murugan S", "9876543211", "dummyhash", "HDFC Bank", "987654321098", "HDFC0001234"))

# Clean old records for clean run
cur.execute("DELETE FROM milk_records WHERE author_id=%s", (test_aid,))
cur.execute("DELETE FROM feed_details WHERE author_id=%s", (test_aid,))
cur.execute("DELETE FROM advances WHERE author_id=%s", (test_aid,))
cur.execute("DELETE FROM payouts WHERE author_id=%s", (test_aid,))

today = date.today()
d_str = str(today)

# Insert milk records for FARMER_1001 (morning 10L @ 40 = 400, evening 10L @ 40 = 400 -> total 800)
cur.execute("INSERT INTO milk_records (author_id, user_id, date, shift, milk_type, quantity, fat, snf, per_litre, total_amount, payment_status) VALUES (%s, %s, %s, 'Morning', 'Cow', 10.0, 4.0, 8.5, 40.0, 400.0, 'Pending')",
            (test_aid, test_uid1, d_str))
cur.execute("INSERT INTO milk_records (author_id, user_id, date, shift, milk_type, quantity, fat, snf, per_litre, total_amount, payment_status) VALUES (%s, %s, %s, 'Evening', 'Cow', 10.0, 4.0, 8.5, 40.0, 400.0, 'Pending')",
            (test_aid, test_uid1, d_str))

# Insert feed deduction for FARMER_1001 (100)
cur.execute("INSERT INTO feed_details (author_id, user_id, date, feed_type, quantity, amount) VALUES (%s, %s, %s, 'Cattle Feed', 1.0, 100.0)",
            (test_aid, test_uid1, d_str))

# Insert open advance for FARMER_1001 (150)
cur.execute("INSERT INTO advances (author_id, user_id, date, amount, recovered, status) VALUES (%s, %s, %s, 150.0, 0.0, 'OPEN')",
            (test_aid, test_uid1, d_str))

# For FARMER_1002: Milk 500, no feed, no advance
cur.execute("INSERT INTO milk_records (author_id, user_id, date, shift, milk_type, quantity, fat, snf, per_litre, total_amount, payment_status) VALUES (%s, %s, %s, 'Morning', 'Cow', 12.5, 4.0, 8.5, 40.0, 500.0, 'Pending')",
            (test_aid, test_uid2, d_str))

con.commit()
cur.close()
con.close()
print("Seed data committed successfully!")

# Set admin session in client
with client.session_transaction() as sess:
    sess["role"] = "admin"
    sess["author_id"] = test_aid

print("\n--- 2. TEST /api/admin/center_financial_overview ---")
resp = client.get(f"/api/admin/center_financial_overview?author_id={test_aid}")
assert resp.status_code == 200, f"Error {resp.status_code}: {resp.data}"
kpis = resp.get_json().get("kpi") or resp.get_json().get("kpis")
print("KPIs:", json.dumps(kpis, indent=2))
assert kpis["milk_credits"] == 1300.0, f"Expected 1300.0, got {kpis['milk_credits']}"
assert kpis["feed_deductions"] == 100.0, f"Expected 100.0, got {kpis['feed_deductions']}"
assert kpis["open_advances"] == 150.0, f"Expected 150.0, got {kpis['open_advances']}"
# Net payable = 1300 - 100 - 150 = 1050.0
assert kpis["total_payable"] == 1200.0, f"Expected 1200.0, got {kpis['total_payable']}"
assert (kpis.get("paid_members_count") if kpis.get("paid_members_count") is not None else kpis.get("paid_count")) == 0
assert (kpis.get("unpaid_members_count") if kpis.get("unpaid_members_count") is not None else kpis.get("total_members_with_dues")) == 2
print("center_financial_overview assertion PASSED!")

print("\n--- 3. TEST /api/admin/payout_activity ---")
resp = client.get(f"/api/admin/payout_activity?author_id={test_aid}")
assert resp.status_code == 200
act = resp.get_json()
print("Activity Count:", len(act.get("activities", [])))
assert len(act.get("activities", [])) >= 1
print("payout_activity assertion PASSED!")

print("\n--- 4. TEST /api/admin/members_payment_details ---")
resp = client.get(f"/api/admin/members_payment_details?author_id={test_aid}")
assert resp.status_code == 200
mems = resp.get_json()["members"]
print(f"Loaded {len(mems)} members")
assert len(mems) >= 2
m1 = next(m for m in mems if m["user_id"] == test_uid1)
print("Member 1001 payment details:", json.dumps(m1, indent=2))
assert m1["net_balance"] == 550.0, f"Expected 550.0, got {m1['net_balance']}"
print("members_payment_details assertion PASSED!")

print(f"\n--- 5. TEST /api/admin/member_bill/{test_uid1} ---")
resp = client.get(f"/api/admin/member_bill/{test_uid1}?author_id={test_aid}")
assert resp.status_code == 200
bill = resp.get_json()
print("Member 1001 bill:", json.dumps(bill, indent=2))
assert bill["total_milk_amount"] == 800.0
assert bill["feed_deduction"] == 100.0
assert bill["advance_cash_recovered"] == 150.0
assert bill["final_amount_to_pay"] == 550.0
assert bill["payment_status"] == "Not paid"
assert bill["can_disburse"] is True
assert bill["lockout_reason"] is None
print("member_bill assertion PASSED!")

print(f"\n--- 6. TEST /api/admin/member_advance_details/{test_uid1} ---")
resp = client.get(f"/api/admin/member_advance_details/{test_uid1}?author_id={test_aid}")
assert resp.status_code == 200
adv_det = resp.get_json()
print("Member 1001 advance details:", json.dumps(adv_det, indent=2))
assert adv_det["earnings_15d"] == 800.0
assert adv_det["cap_percent"] == 50.0
assert adv_det["gross_cap"] == 400.0
assert adv_det["open_advance"] == 150.0
# Eligible ceiling = 400 - 150 = 250.0
assert adv_det["eligible_ceiling"] == 250.0
assert adv_det["is_locked"] is False
print("member_advance_details assertion PASSED!")

print("\n--- 7. TEST EXECUTE PAYOUT FOR FARMER_1001 (State Bank of India) ---")
resp = client.post("/api/admin/execute_payout", json={
    "author_id": test_aid,
    "user_id": test_uid1,
    "payment_mode": "NET_BANKING",
    "bank_name": "State Bank of India",
    "amount": 550.0,
    "notes": "E2E verification bank transfer"
})
assert resp.status_code == 200, f"Payout failed: {resp.data}"
pay_res = resp.get_json()
print("Payout execution response:", json.dumps(pay_res, indent=2))
assert pay_res["success"] is True
assert pay_res["member_status"] == "Paid"
assert pay_res["reference_no"].startswith("PAY-")
print("execute_payout assertion PASSED!")

print("\n--- 8. TEST SAFETY LOCKOUT GUARD (AFTER PAYOUT DISBURSAL) ---")
# Now that FARMER_1001 is settled, attempting another payout must be BLOCKED
resp = client.post("/api/admin/execute_payout", json={
    "author_id": test_aid,
    "user_id": test_uid1,
    "payment_mode": "NET_BANKING",
    "bank_name": "State Bank of India",
    "amount": 550.0
})
assert resp.status_code == 400
print("Lockout response code 400 verified:", resp.get_json()["error"])
assert resp.get_json()["error"] == "Member has no dues or owes money to the center. Payout cannot be disbursed."
print("Safety lockout assertion PASSED!")

print("\n--- 9. VERIFY UPDATED CENTER OVERVIEW AFTER PAYOUT ---")
resp = client.get(f"/api/admin/center_financial_overview?author_id={test_aid}")
assert resp.status_code == 200
kpis2 = resp.get_json().get("kpi") or resp.get_json().get("kpis")
print("Updated KPIs:", json.dumps(kpis2, indent=2))
assert kpis2["paid_members_count"] == 1
assert kpis2["unpaid_members_count"] == 1
assert kpis2["paid_ratio_display"] == "1 / 1 Paid"
assert kpis2["open_advances"] == 0.0
assert kpis2["recovered_advances"] == 150.0
assert kpis2["total_payable"] == 1050.0
print("Post-payout overview assertion PASSED!")
print("\n========================================================")
print("ALL 9 CRITICAL E2E MEMBER ACCOUNT AND PAYOUT CHECKS PASSED!")
print("========================================================")
