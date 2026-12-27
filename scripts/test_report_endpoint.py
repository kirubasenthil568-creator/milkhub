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

print("--- Testing /milk_report?shift=AM ---")
res_am = client.get("/milk_report?author_id=8371834D&from_date=2026-10-13&to_date=2026-10-27&shift=AM")
data_am = res_am.get_json()
print("AM success:", data_am.get("success"), "Count:", len(data_am.get("data", [])))
print("AM Qty:", data_am.get("grand_total_quantity"), "Amt:", data_am.get("grand_total_amount"), "Avg Fat:", data_am.get("avg_fat"), "Avg SNF:", data_am.get("avg_snf"))

print("\n--- Testing /milk_report?shift=PM ---")
res_pm = client.get("/milk_report?author_id=8371834D&from_date=2026-10-13&to_date=2026-10-27&shift=PM")
data_pm = res_pm.get_json()
print("PM success:", data_pm.get("success"), "Count:", len(data_pm.get("data", [])))
print("PM Qty:", data_pm.get("grand_total_quantity"), "Amt:", data_pm.get("grand_total_amount"), "Avg Fat:", data_pm.get("avg_fat"), "Avg SNF:", data_pm.get("avg_snf"))

print("\n--- Testing /milk_report?shift=both ---")
res_both = client.get("/milk_report?author_id=8371834D&from_date=2026-10-13&to_date=2026-10-27&shift=both")
data_both = res_both.get_json()
print("Both success:", data_both.get("success"), "Count:", len(data_both.get("data", [])))
print("Both Qty:", data_both.get("grand_total_quantity"), "Amt:", data_both.get("grand_total_amount"), "Avg Fat:", data_both.get("avg_fat"), "Avg SNF:", data_both.get("avg_snf"))
