import sys
sys.stdout.reconfigure(encoding='utf-8')
import os

sys.path.insert(0, 'backend')
import app

con = app.get_db()
cur = con.cursor(dictionary=True)

author_id = '8371834D'
user_id = '1001'
user_name = 'karthick'

records = [
    # Day 1: Oct 13
    {"date": "2026-10-13", "shift": "AM", "qty": 8.50, "fat": 4.20, "clr": 28.0, "snf": 8.60, "rate": 42.00, "amt": 357.00, "existing_id": 36},
    {"date": "2026-10-13", "shift": "PM", "qty": 11.50, "fat": 3.90, "clr": 27.5, "snf": 8.40, "rate": 38.13, "amt": 438.50},

    # Day 2: Oct 14
    {"date": "2026-10-14", "shift": "AM", "qty": 14.00, "fat": 4.10, "clr": 28.5, "snf": 8.50, "rate": 39.06, "amt": 546.84},
    {"date": "2026-10-14", "shift": "PM", "qty": 12.50, "fat": 3.90, "clr": 27.8, "snf": 8.35, "rate": 37.98, "amt": 474.75},

    # Day 3: Oct 15
    {"date": "2026-10-15", "shift": "AM", "qty": 15.00, "fat": 4.20, "clr": 28.8, "snf": 8.60, "rate": 39.68, "amt": 595.20},
    {"date": "2026-10-15", "shift": "PM", "qty": 13.00, "fat": 4.00, "clr": 28.0, "snf": 8.40, "rate": 38.44, "amt": 499.72},

    # Day 4: Oct 16
    {"date": "2026-10-16", "shift": "AM", "qty": 15.50, "fat": 4.15, "clr": 28.6, "snf": 8.55, "rate": 39.37, "amt": 610.24},
    {"date": "2026-10-16", "shift": "PM", "qty": 13.50, "fat": 3.95, "clr": 27.9, "snf": 8.40, "rate": 38.29, "amt": 516.92},

    # Day 5: Oct 17
    {"date": "2026-10-17", "shift": "AM", "qty": 16.00, "fat": 4.30, "clr": 29.0, "snf": 8.65, "rate": 40.15, "amt": 642.40},
    {"date": "2026-10-17", "shift": "PM", "qty": 14.00, "fat": 4.05, "clr": 28.2, "snf": 8.45, "rate": 38.75, "amt": 542.50},

    # Day 6: Oct 18
    {"date": "2026-10-18", "shift": "AM", "qty": 15.00, "fat": 4.20, "clr": 28.7, "snf": 8.60, "rate": 39.68, "amt": 595.20},
    {"date": "2026-10-18", "shift": "PM", "qty": 13.00, "fat": 3.90, "clr": 27.6, "snf": 8.35, "rate": 37.98, "amt": 493.74},

    # Day 7: Oct 19
    {"date": "2026-10-19", "shift": "AM", "qty": 14.50, "fat": 4.10, "clr": 28.4, "snf": 8.50, "rate": 39.06, "amt": 566.37},
    {"date": "2026-10-19", "shift": "PM", "qty": 13.50, "fat": 3.00, "clr": 25.3, "snf": 7.30, "rate": 31.41, "amt": 424.10, "existing_id": 37},

    # Day 8: Oct 20
    {"date": "2026-10-20", "shift": "AM", "qty": 14.00, "fat": 4.15, "clr": 28.5, "snf": 8.55, "rate": 39.37, "amt": 551.18},
    {"date": "2026-10-20", "shift": "PM", "qty": 10.00, "fat": 3.50, "clr": 25.6, "snf": 7.50, "rate": 33.55, "amt": 335.50, "existing_id": 43},

    # Day 9: Oct 21
    {"date": "2026-10-21", "shift": "AM", "qty": 15.00, "fat": 4.25, "clr": 28.9, "snf": 8.65, "rate": 39.99, "amt": 599.85},
    {"date": "2026-10-21", "shift": "PM", "qty": 13.00, "fat": 4.00, "clr": 28.0, "snf": 8.40, "rate": 38.44, "amt": 499.72},

    # Day 10: Oct 22
    {"date": "2026-10-22", "shift": "AM", "qty": 16.00, "fat": 4.20, "clr": 28.8, "snf": 8.60, "rate": 39.68, "amt": 634.88},
    {"date": "2026-10-22", "shift": "PM", "qty": 14.00, "fat": 3.95, "clr": 27.8, "snf": 8.40, "rate": 38.29, "amt": 536.06},

    # Day 11: Oct 23
    {"date": "2026-10-23", "shift": "AM", "qty": 15.50, "fat": 4.15, "clr": 28.6, "snf": 8.55, "rate": 39.37, "amt": 610.24},
    {"date": "2026-10-23", "shift": "PM", "qty": 4.00, "fat": 4.00, "clr": 27.5, "snf": 8.00, "rate": 37.20, "amt": 148.80, "existing_id": 148},

    # Day 12: Oct 24
    {"date": "2026-10-24", "shift": "AM", "qty": 16.50, "fat": 4.30, "clr": 29.1, "snf": 8.70, "rate": 40.30, "amt": 664.95},
    {"date": "2026-10-24", "shift": "PM", "qty": 14.50, "fat": 4.05, "clr": 28.2, "snf": 8.45, "rate": 38.75, "amt": 561.88},

    # Day 13: Oct 25
    {"date": "2026-10-25", "shift": "AM", "qty": 16.00, "fat": 4.25, "clr": 28.9, "snf": 8.65, "rate": 39.99, "amt": 639.84},
    {"date": "2026-10-25", "shift": "PM", "qty": 14.00, "fat": 4.00, "clr": 28.1, "snf": 8.40, "rate": 38.44, "amt": 538.16},

    # Day 14: Oct 26
    {"date": "2026-10-26", "shift": "AM", "qty": 17.00, "fat": 4.20, "clr": 28.7, "snf": 8.60, "rate": 39.68, "amt": 674.56},
    {"date": "2026-10-26", "shift": "PM", "qty": 14.50, "fat": 3.90, "clr": 27.7, "snf": 8.35, "rate": 37.98, "amt": 550.71},

    # Day 15: Oct 27
    {"date": "2026-10-27", "shift": "AM", "qty": 17.50, "fat": 4.30, "clr": 29.0, "snf": 8.65, "rate": 40.15, "amt": 702.63},
    {"date": "2026-10-27", "shift": "PM", "qty": 15.00, "fat": 4.05, "clr": 28.2, "snf": 8.45, "rate": 38.75, "amt": 581.25},
]

# Update id 36 to shift='AM'
cur.execute("UPDATE milk_records SET shift = 'AM' WHERE id = 36 AND author_id = %s", (author_id,))

# Update id 148 to have clr=27.5 if null
cur.execute("UPDATE milk_records SET clr = 27.5 WHERE id = 148 AND author_id = %s AND clr IS NULL", (author_id,))

inserted = 0
for r in records:
    if "existing_id" in r:
        continue
    
    # Check if record already exists for this author, date, shift
    cur.execute("""
        SELECT id FROM milk_records 
        WHERE author_id = %s AND date = %s AND shift = %s
    """, (author_id, r["date"], r["shift"]))
    row = cur.fetchone()
    
    ts_val = round(r["fat"] * 0.25 + r["snf"], 3)
    if row:
        cur.execute("""
            UPDATE milk_records
            SET user_id=%s, user_name=%s, milk_type='Cow', quantity=%s, clr=%s, fat=%s, snf=%s,
                per_litre=%s, total_amount=%s, ts_value=%s
            WHERE id=%s
        """, (user_id, user_name, r["qty"], r["clr"], r["fat"], r["snf"], r["rate"], r["amt"], ts_val, row["id"]))
    else:
        cur.execute("""
            INSERT INTO milk_records
            (author_id, user_id, user_name, date, shift, milk_type, quantity, clr, fat, snf, per_litre, total_amount,
             adulteration_urea, adulteration_starch, adulteration_detergent, adulteration_water, ts_value, payment_status, source)
            VALUES (%s, %s, %s, %s, %s, 'Cow', %s, %s, %s, %s, %s, %s, 'Negative', 'Negative', 'Negative', 0.00, %s, 'Pending', 'MANUAL')
        """, (author_id, user_id, user_name, r["date"], r["shift"], r["qty"], r["clr"], r["fat"], r["snf"], r["rate"], r["amt"], ts_val))
        inserted += 1

con.commit()

# Verify total count in database
cur.execute("""
    SELECT count(*), shift, sum(quantity), sum(total_amount),
           sum(fat * quantity)/sum(quantity) as avg_fat,
           sum(snf * quantity)/sum(quantity) as avg_snf,
           sum(total_amount)/sum(quantity) as avg_rate
    FROM milk_records
    WHERE author_id = %s AND date BETWEEN '2026-10-13' AND '2026-10-27'
    GROUP BY shift
""", (author_id,))

print(f"Committed successfully! Inserted: {inserted} records.")
for row in cur.fetchall():
    print(row)

cur.execute("""
    SELECT count(*), sum(quantity), sum(total_amount),
           sum(fat * quantity)/sum(quantity) as avg_fat,
           sum(snf * quantity)/sum(quantity) as avg_snf,
           sum(total_amount)/sum(quantity) as avg_rate
    FROM milk_records
    WHERE author_id = %s AND date BETWEEN '2026-10-13' AND '2026-10-27'
""", (author_id,))
print("Grand Total:", cur.fetchone())

con.close()
