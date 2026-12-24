import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    _env_file = os.path.join(os.path.dirname(__file__), ".env")
    if os.path.exists(_env_file):
        try:
            with open(_env_file, "r", encoding="utf-8") as _f:
                for _line in _f:
                    _line = _line.strip()
                    if _line and not _line.startswith("#") and "=" in _line:
                        _k, _v = _line.split("=", 1)
                        os.environ.setdefault(_k.strip(), _v.strip())
        except Exception:
            pass
import mysql.connector

con = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME", "milk_hub")
        )
cur = con.cursor()

with open("schema_utf8.txt", "w", encoding="utf-8") as f:
    def dump_table(name):
        f.write(f"\n--- {name} ---\n")
        cur.execute(f"SHOW CREATE TABLE {name}")
        f.write(cur.fetchone()[1] + "\n")

    dump_table("authors")
    dump_table("users")
    dump_table("milk_records")
    dump_table("feed_details")

cur.close()
con.close()
