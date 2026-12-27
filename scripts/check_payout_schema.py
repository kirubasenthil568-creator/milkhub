import sys
sys.stdout.reconfigure(encoding='utf-8')
import os

sys.path.insert(0, 'backend')
import app

con = app.get_db()
cur = con.cursor(dictionary=True)

print("--- Describe payouts table ---")
cur.execute("DESCRIBE payouts")
for col in cur.fetchall():
    print(col['Field'], col['Type'])

print("\n--- Describe milk_records table (payment columns) ---")
cur.execute("DESCRIBE milk_records")
for col in cur.fetchall():
    if 'pay' in col['Field'] or 'status' in col['Field']:
        print(col['Field'], col['Type'])

print("\n--- Existing payouts in DB ---")
cur.execute("SELECT * FROM payouts LIMIT 10")
for r in cur.fetchall():
    print(r)

con.close()
