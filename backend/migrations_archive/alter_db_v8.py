import os
from dotenv import load_dotenv
load_dotenv()
import mysql.connector

def run_migration():
    print("Starting database migration (v8) - Adding Aadhaar and Bank details to users...")
    try:
        con = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME", "milk_hub")
        )
        cur = con.cursor()

        # Alter table users
        columns_to_add = [
            ("aadhar_no", "VARCHAR(20) DEFAULT NULL"),
            ("bank_account_no", "VARCHAR(50) DEFAULT NULL"),
            ("ifsc_code", "VARCHAR(20) DEFAULT NULL"),
            ("bank_name", "VARCHAR(100) DEFAULT NULL")
        ]

        for col_name, col_type in columns_to_add:
            try:
                cur.execute(f"ALTER TABLE users ADD COLUMN {col_name} {col_type}")
                print(f"Successfully added '{col_name}' column to users table.")
            except mysql.connector.Error as err:
                if err.errno == 1060:
                    print(f"'{col_name}' column already exists in users table.")
                else:
                    raise err

        con.commit()
        print("Database migration v8 completed successfully.")
    except Exception as e:
        print(f"Database connection or execution failed: {e}")
    finally:
        if 'cur' in locals() and cur:
            cur.close()
        if 'con' in locals() and con.is_connected():
            con.close()

if __name__ == "__main__":
    run_migration()
