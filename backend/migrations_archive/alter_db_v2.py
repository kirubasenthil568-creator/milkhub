import os
from dotenv import load_dotenv
load_dotenv()
import mysql.connector

def run_migration():
    print("Starting database migration (v2)...")
    try:
        con = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME", "milk_hub")
        )
        cur = con.cursor()

        # 1. Alter milk_records to add milk_type
        try:
            cur.execute("""
                ALTER TABLE milk_records 
                ADD COLUMN milk_type VARCHAR(20) DEFAULT 'Cow' AFTER shift
            """)
            print("Successfully added 'milk_type' column to 'milk_records'.")
        except mysql.connector.Error as err:
            if err.errno == 1060:
                print("'milk_type' column already exists in 'milk_records'.")
            else:
                print(f"Error altering 'milk_records': {err}")

        # 2. Create rate_charts if it does not exist (safety check)
        try:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS rate_charts (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    author_id VARCHAR(20) NOT NULL,
                    ts1 DECIMAL(5,2) NOT NULL,
                    ts2 DECIMAL(5,2) NOT NULL,
                    kgfat DECIMAL(5,2) NOT NULL,
                    rate_inc DECIMAL(5,2) DEFAULT 0.00
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)
            print("Table 'rate_charts' checked/created.")
        except mysql.connector.Error as err:
            print(f"Error creating 'rate_charts': {err}")

        # 3. Alter rate_charts to add milk_type
        try:
            cur.execute("""
                ALTER TABLE rate_charts 
                ADD COLUMN milk_type VARCHAR(20) DEFAULT 'Cow' AFTER author_id
            """)
            print("Successfully added 'milk_type' column to 'rate_charts'.")
        except mysql.connector.Error as err:
            if err.errno == 1060:
                print("'milk_type' column already exists in 'rate_charts'.")
            else:
                print(f"Error altering 'rate_charts': {err}")

        # 4. Create milk_records_audit table
        try:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS milk_records_audit (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    record_id INT NOT NULL,
                    changed_by VARCHAR(100) NOT NULL,
                    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    field_name VARCHAR(50) NOT NULL,
                    old_value VARCHAR(100) NOT NULL,
                    new_value VARCHAR(100) NOT NULL
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)
            print("Table 'milk_records_audit' checked/created.")
        except mysql.connector.Error as err:
            print(f"Error creating 'milk_records_audit': {err}")

        # 5. Create disputes table
        try:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS disputes (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    record_id INT NOT NULL,
                    user_id VARCHAR(50) NOT NULL,
                    author_id VARCHAR(50) NOT NULL,
                    query_text TEXT NOT NULL,
                    status VARCHAR(20) DEFAULT 'open',
                    resolution_note TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    resolved_at TIMESTAMP NULL
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)
            print("Table 'disputes' checked/created.")
        except mysql.connector.Error as err:
            print(f"Error creating 'disputes': {err}")

        con.commit()
        print("Database migration completed successfully.")
    except Exception as e:
        print(f"Database connection or execution failed: {e}")
    finally:
        if 'cur' in locals() and cur:
            cur.close()
        if 'con' in locals() and con.is_connected():
            con.close()

if __name__ == "__main__":
    run_migration()
