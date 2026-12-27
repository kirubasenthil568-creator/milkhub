import sys
sys.stdout.reconfigure(encoding='utf-8')
from datetime import date, timedelta
from decimal import Decimal

# Let's define the 15 days
start_date = date(2026, 10, 13)
dates = [start_date + timedelta(days=i) for i in range(15)]
print(f"Total days: {len(dates)} from {dates[0]} to {dates[-1]}")

# Existing records in database:
# 2026-10-13 Morning: qty 8.50, fat 4.20, clr 28.0, snf 8.60, per_litre 42.00, total_amount 357.00
# 2026-10-19 PM: qty 13.50, fat 3.00, clr 25.3, snf 7.30, per_litre 31.41, total_amount 424.10
# 2026-10-20 PM: qty 10.00, fat 3.50, clr 25.6, snf 7.50, per_litre 33.55, total_amount 335.50
# 2026-10-23 PM: qty 4.00, fat 4.00, clr None, snf 8.00, per_litre 37.20, total_amount 148.80

# We can keep the existing 4 records and create the other 26 records so that all 30 records exist.
# Let's inspect what values we should give for each day AM and PM:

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

print(f"Total defined records: {len(records)}")

am_records = [r for r in records if r["shift"] == "AM"]
pm_records = [r for r in records if r["shift"] == "PM"]

def stats(recs, name):
    qty = sum(r["qty"] for r in recs)
    amt = sum(r["amt"] for r in recs)
    fat_w = sum(r["fat"] * r["qty"] for r in recs) / qty
    snf_w = sum(r["snf"] * r["qty"] for r in recs) / qty
    rate_w = amt / qty
    print(f"\n=== {name} ({len(recs)} records) ===")
    print(f"Total Litres: {qty:.2f} L")
    print(f"Avg FAT: {fat_w:.2f}%")
    print(f"Avg SNF: {snf_w:.2f}%")
    print(f"Avg Rate: Rs. {rate_w:.2f} / L")
    print(f"Total Amount: Rs. {amt:.2f}")
    return qty, fat_w, snf_w, rate_w, amt

stats(am_records, "AM Shift (Morning)")
stats(pm_records, "PM Shift (Evening)")
stats(records, "Overall (15 Days Total - AM + PM)")
