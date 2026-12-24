import os
from dotenv import load_dotenv
load_dotenv()
import mysql.connector
import sys

# Force UTF-8 output for Windows
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

def run_migration():
    print("Starting database migration (v9) - Adding agent rollup + incentive tracking...")
    try:
        con = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME", "milk_hub")
        )
        cur = con.cursor()

        # 1. Add collection_agent to users
        try:
            cur.execute(
                "ALTER TABLE users ADD COLUMN collection_agent VARCHAR(100) DEFAULT NULL"
            )
            print("Added 'collection_agent' column to users table.")
        except mysql.connector.Error as err:
            if err.errno == 1060:
                print("'collection_agent' column already exists in users.")
            else:
                raise err

        # 2. Add incentive_applied to milk_records
        try:
            cur.execute(
                "ALTER TABLE milk_records ADD COLUMN incentive_applied DECIMAL(10,2) DEFAULT 0.00"
            )
            print("Added 'incentive_applied' column to milk_records table.")
        except mysql.connector.Error as err:
            if err.errno == 1060:
                print("'incentive_applied' column already exists in milk_records.")
            else:
                raise err

        # 3. Add ts_value column to milk_records for rate lookup context
        try:
            cur.execute(
                "ALTER TABLE milk_records ADD COLUMN ts_value DECIMAL(6,3) DEFAULT NULL"
            )
            print("Added 'ts_value' column to milk_records table.")
        except mysql.connector.Error as err:
            if err.errno == 1060:
                print("'ts_value' column already exists in milk_records.")
            else:
                raise err

        con.commit()
        print("Database migration v9 completed successfully.")

    except Exception as e:
        print(f"Migration failed: {e}")
    finally:
        if 'cur' in locals() and cur:
            cur.close()
        if 'con' in locals() and con.is_connected():
            con.close()


if __name__ == "__main__":
    run_migration()
