import sys
sys.stdout.reconfigure(encoding='utf-8')
import os

sys.path.insert(0, 'backend')
import app

client = app.app.test_client()
with client.session_transaction() as sess:
    sess["user_id"] = "kiruba"
    sess["author_id"] = "8371834D"
    sess["role"] = "admin"

author_id = "8371834D"
from_date = "2026-10-13"
to_date = "2026-10-27"

print("1. Testing Single Member Passbook before settlement:")
res1 = client.get(f"/api/farmer/passbook?author_id={author_id}&user_id=1001&from={from_date}&to={to_date}")
d1 = res1.get_json()
print("   is_settled:", d1.get("is_settled"), "payment_status:", d1.get("payment_status"))

print("\n2. Testing OVERALL Passbook before settlement:")
res_ov1 = client.get(f"/api/farmer/passbook?author_id={author_id}&user_id=OVERALL&from={from_date}&to={to_date}")
d_ov1 = res_ov1.get_json()
for m in d_ov1.get("overall_members", []):
    print(f"   Member #{m['user_id']} ({m['name']}): is_settled={m.get('is_settled')}, payment_status={m.get('payment_status')}")

print("\n3. Calling /api/admin/set_payout_settlement_status -> SETTLED:")
post_res = client.post("/api/admin/set_payout_settlement_status", json={
    "author_id": author_id,
    "user_id": "1001",
    "from_date": from_date,
    "to_date": to_date,
    "status": "SETTLED"
})
print("   Response:", post_res.get_json())

print("\n4. Testing Single Member Passbook after settlement:")
res2 = client.get(f"/api/farmer/passbook?author_id={author_id}&user_id=1001&from={from_date}&to={to_date}")
d2 = res2.get_json()
print("   is_settled:", d2.get("is_settled"), "payment_status:", d2.get("payment_status"))

print("\n5. Testing OVERALL Passbook after settlement (Verifying reflection in Overall Report):")
res_ov2 = client.get(f"/api/farmer/passbook?author_id={author_id}&user_id=OVERALL&from={from_date}&to={to_date}")
d_ov2 = res_ov2.get_json()
for m in d_ov2.get("overall_members", []):
    print(f"   Member #{m['user_id']} ({m['name']}): is_settled={m.get('is_settled')}, payment_status={m.get('payment_status')}")

print("\n6. Calling /api/admin/set_payout_settlement_status -> NOT_SETTLED (Reverting):")
post_revert = client.post("/api/admin/set_payout_settlement_status", json={
    "author_id": author_id,
    "user_id": "1001",
    "from_date": from_date,
    "to_date": to_date,
    "status": "NOT_SETTLED"
})
print("   Response:", post_revert.get_json())

print("\n7. Testing OVERALL Passbook after revert:")
res_ov3 = client.get(f"/api/farmer/passbook?author_id={author_id}&user_id=OVERALL&from={from_date}&to={to_date}")
d_ov3 = res_ov3.get_json()
for m in d_ov3.get("overall_members", []):
    print(f"   Member #{m['user_id']} ({m['name']}): is_settled={m.get('is_settled')}, payment_status={m.get('payment_status')}")
