import os
import sys
import json
from datetime import datetime

sys.path.insert(0, "backend")
import app

os.makedirs("backups", exist_ok=True)
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
backup_file = f"backups/milk_hub_backup_{timestamp}.json"

con = app.get_db()
cur = con.cursor(dictionary=True)
cur.execute("SHOW TABLES")
tables = [list(r.values())[0] for r in cur.fetchall()]

backup_data = {}
for t in tables:
    cur.execute(f"SELECT * FROM `{t}`")
    rows = cur.fetchall()
    # Serialize datetime/date/decimal
    for r in rows:
        for k, v in r.items():
            if hasattr(v, "isoformat"):
                r[k] = v.isoformat()
            elif hasattr(v, "__float__"):
                r[k] = float(v)
            elif isinstance(v, bytes):
                r[k] = v.decode("utf-8", errors="ignore")
    backup_data[t] = rows

with open(backup_file, "w", encoding="utf-8") as f:
    json.dump(backup_data, f, indent=2, default=str)

print(f"Database successfully backed up to {backup_file}")
print(f"Total tables: {len(tables)}, total records: {sum(len(v) for v in backup_data.values())}")
cur.close()
con.close()
