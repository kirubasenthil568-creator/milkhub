import sys
sys.stdout.reconfigure(encoding='utf-8')
import os

sys.path.insert(0, 'backend')
import app

con = app.get_db()
cur = con.cursor(dictionary=True)

author_id = '8371834D'
cur.execute("""
    SELECT payment_status, count(*), sum(total_amount)
    FROM milk_records
    WHERE author_id = %s
    GROUP BY payment_status
""", (author_id,))
print("Milk records payment_status for 8371834D:")
for r in cur.fetchall():
    print(r)

cur.execute("SELECT * FROM payouts WHERE author_id = %s", (author_id,))
print("\nPayouts for 8371834D:")
rows = cur.fetchall()
print(f"Count: {len(rows)}")
for r in rows:
    print(r)

con.close()
