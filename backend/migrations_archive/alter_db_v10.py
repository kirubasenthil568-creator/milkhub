import os
from dotenv import load_dotenv
load_dotenv()
import mysql.connector

def run_migration():
    con = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME", "milk_hub")
        )
    cur = con.cursor()
    
    print("Running v10 Database Migration...")
    
    # Add new columns if they don't exist
    commands = [
        # 1. Users table additions
        "ALTER TABLE users ADD COLUMN user_name_local VARCHAR(150) NULL;",
        
        # 2. Authors table additions (needed for receipts)
        "ALTER TABLE authors ADD COLUMN address VARCHAR(255) NULL;",
        "ALTER TABLE authors ADD COLUMN gstin VARCHAR(20) NULL;",
        "ALTER TABLE authors ADD COLUMN bank_account_no VARCHAR(50) NULL;",
        "ALTER TABLE authors ADD COLUMN ifsc_code VARCHAR(20) NULL;",
        "ALTER TABLE authors ADD COLUMN bank_name VARCHAR(100) NULL;",
        
        # 3. Rate Charts additions
        "ALTER TABLE rate_charts ADD COLUMN deleted_at TIMESTAMP NULL;",
        
        # 4. Indexes for faster reporting (Ledger and Rollups)
        "CREATE INDEX idx_milk_records_user_date ON milk_records (user_id, date);",
        "CREATE INDEX idx_milk_records_author_date ON milk_records (author_id, date);"
    ]
    
    for cmd in commands:
        try:
            cur.execute(cmd)
            print(f"Success: {cmd}")
        except mysql.connector.Error as err:
            if err.errno in (1060, 1061): # Duplicate column name, duplicate key name
                print(f"Skipping (already exists): {cmd}")
            else:
                print(f"Error on '{cmd}': {err}")

    con.commit()
    cur.close()
    con.close()
    print("v10 Migration Completed.")

if __name__ == "__main__":
    run_migration()
