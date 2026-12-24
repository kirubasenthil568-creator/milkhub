import os
from dotenv import load_dotenv
load_dotenv()
import mysql.connector

def run_migration():
    print("Starting database migration (v3)...")
    try:
        con = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME", "milk_hub")
        )
        cur = con.cursor()

        # Alter authors to add sms_enabled
        try:
            cur.execute("""
                ALTER TABLE authors 
                ADD COLUMN sms_enabled TINYINT DEFAULT 0 AFTER milk_center_name
            """)
            print("Successfully added 'sms_enabled' column to 'authors'.")
        except mysql.connector.Error as err:
            if err.errno == 1060:
                print("'sms_enabled' column already exists in 'authors'.")
            else:
                print(f"Error altering 'authors': {err}")

        con.commit()
        print("Database migration v3 completed successfully.")
    except Exception as e:
        print(f"Database connection or execution failed: {e}")
    finally:
        if 'cur' in locals() and cur:
            cur.close()
        if 'con' in locals() and con.is_connected():
            con.close()

if __name__ == "__main__":
    run_migration()
