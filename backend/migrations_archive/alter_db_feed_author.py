import os
from dotenv import load_dotenv
load_dotenv()
import mysql.connector

con = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME", "milk_hub")
        )
cur = con.cursor()

def run_query(q):
    try:
        cur.execute(q)
        print(f"Success: {q}")
    except Exception as e:
        print(f"Error on '{q}': {e}")

run_query("ALTER TABLE feed_details ADD COLUMN author_id VARCHAR(255) AFTER id;")
run_query("ALTER TABLE update_requests ADD COLUMN author_id VARCHAR(255) AFTER id;")

con.commit()
cur.close()
con.close()
print("Migration completed.")
