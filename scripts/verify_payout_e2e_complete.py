import requests
import json
from decimal import Decimal

BASE_URL = "http://127.0.0.1:5000"
session = requests.Session()

print("--- 1. ADMIN LOGIN ---")
# Try admin credentials
login_resp = session.post(f"{BASE_URL}/author_login", json={
    "phone": "9876543210",
    "password": "Password@123"
})
if login_resp.status_code != 200 or not login_resp.json().get("success"):
    # Try alternative test admin login
    login_resp = session.post(f"{BASE_URL}/author_login", json={
        "author_id": "AUTH001",
        "password": "AdminPassword@123"
    })

print(f"Login response: {login_resp.status_code}, {login_resp.json()}")
assert login_resp.json().get("success"), "Admin login failed!"

author_id = login_resp.json().get("author_id") or "AUTH001"

print("\n--- 2. TEST CENTER-WIDE FINANCIAL OVERVIEW ---")
ov_resp = session.get(f"{BASE_URL}/api/admin/center_financial_overview?author_id={author_id}")
print(f"Overview status: {ov_resp.status_code}")
assert ov_resp.status_code == 200
ov_data = ov_resp.json()
print("Overview KPIs:", json.dumps(ov_data.get("kpis"), indent=2))
assert "milk_credits" in ov_data["kpis"]
assert "feed_deductions" in ov_data["kpis"]
assert "open_advances" in ov_data["kpis"]
assert "total_payable" in ov_data["kpis"]
assert "paid_ratio" in ov_data["kpis"]

print("\n--- 3. TEST RECENT PAYOUT ACTIVITY ---")
act_resp = session.get(f"{BASE_URL}/api/admin/payout_activity?author_id={author_id}")
print(f"Activity status: {act_resp.status_code}")
assert act_resp.status_code == 200
act_data = act_resp.json()
print(f"Total recent activities: {len(act_data.get('activities', []))}")
if act_data.get("activities"):
    print("Sample activity:", act_data["activities"][0])

print("\n--- 4. TEST MEMBERS PAYMENT DETAILS ---")
mem_resp = session.get(f"{BASE_URL}/api/admin/members_payment_details?author_id={author_id}")
print(f"Members payment details status: {mem_resp.status_code}")
assert mem_resp.status_code == 200
mem_data = mem_resp.json()
members = mem_data.get("members", [])
print(f"Total members: {len(members)}")
assert len(members) > 0, "No members found for author"
test_member = members[0]
test_user_id = test_member["user_id"]
print(f"Test member selected: {test_member['user_name']} ({test_user_id}), net_balance: {test_member['net_balance']}")

print(f"\n--- 5. TEST MEMBER BILL BREAKDOWN FOR {test_user_id} ---")
bill_resp = session.get(f"{BASE_URL}/api/admin/member_bill/{test_user_id}?author_id={author_id}")
print(f"Bill status: {bill_resp.status_code}")
assert bill_resp.status_code == 200
bill_data = bill_resp.json()
print("Member Bill Breakdown:", json.dumps({
    "opening_balance": bill_data.get("opening_balance"),
    "total_milk_amount": bill_data.get("total_milk_amount"),
    "feed_deduction": bill_data.get("feed_deduction"),
    "advance_cash_recovered": bill_data.get("advance_cash_recovered"),
    "final_amount_to_pay": bill_data.get("final_amount_to_pay"),
    "payment_status": bill_data.get("payment_status"),
    "can_disburse": bill_data.get("can_disburse"),
    "lockout_reason": bill_data.get("lockout_reason")
}, indent=2))

print(f"\n--- 6. TEST MEMBER ADVANCE DETAILS FOR {test_user_id} ---")
adv_resp = session.get(f"{BASE_URL}/api/admin/member_advance_details/{test_user_id}?author_id={author_id}")
print(f"Advance details status: {adv_resp.status_code}")
assert adv_resp.status_code == 200
adv_data = adv_resp.json()
print("Advance Details:", json.dumps({
    "earnings_15d": adv_data.get("earnings_15d"),
    "cap_percent": adv_data.get("cap_percent"),
    "gross_cap": adv_data.get("gross_cap"),
    "open_advance": adv_data.get("open_advance"),
    "eligible_ceiling": adv_data.get("eligible_ceiling"),
    "is_locked": adv_data.get("is_locked")
}, indent=2))

print("\n--- 7. TEST ADVANCE LIMIT ENFORCEMENT & DISBURSAL ---")
eligible_ceiling = adv_data.get("eligible_ceiling", 0.0)
if eligible_ceiling > 10.0:
    # Try issuing small advance of 10.0
    issue_resp = session.post(f"{BASE_URL}/api/admin/issue_advance", json={
        "author_id": author_id,
        "user_id": test_user_id,
        "amount": 10.0,
        "disbursal_mode": "CASH",
        "notes": "E2E verification advance"
    })
    print(f"Issue advance status: {issue_resp.status_code}, response: {issue_resp.json()}")
    assert issue_resp.json().get("success"), "Failed to issue test advance"
    adv_id = issue_resp.json().get("advance_id")

    # Re-check advance details
    adv_recheck = session.get(f"{BASE_URL}/api/admin/member_advance_details/{test_user_id}?author_id={author_id}").json()
    print("Updated open advance:", adv_recheck.get("open_advance"))

print("\n--- 8. TEST SAFETY LOCKOUT ON NEGATIVE/ZERO PAYOUT ---")
# If final amount <= 0, execute_payout must be rejected with 400
bad_payout_resp = session.post(f"{BASE_URL}/api/admin/execute_payout", json={
    "author_id": author_id,
    "user_id": test_user_id,
    "amount": 0.0,
    "payment_mode": "NET_BANKING",
    "bank_name": "State Bank of India"
})
print("Zero amount rejection:", bad_payout_resp.status_code, bad_payout_resp.json())
assert bad_payout_resp.status_code == 400

print("\n==========================================")
print("ALL E2E BACKEND VERIFICATION CHECKS PASSED!")
print("==========================================")
