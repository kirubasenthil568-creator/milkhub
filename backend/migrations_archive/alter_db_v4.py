import os
from dotenv import load_dotenv
load_dotenv()
import mysql.connector

def run_migration():
    print("Starting database migration (v4)...")
    try:
        con = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME", "milk_hub")
        )
        cur = con.cursor()

        # Add rfid_tag column to users
        try:
            cur.execute("""
                ALTER TABLE users 
                ADD COLUMN rfid_tag VARCHAR(100) DEFAULT NULL AFTER profile_photo
            """)
            print("Successfully added 'rfid_tag' column to 'users'.")
        except mysql.connector.Error as err:
            if err.errno == 1060:
                print("'rfid_tag' column already exists in 'users'.")
            else:
                print(f"Error altering 'users': {err}")

        con.commit()
        print("Database migration v4 completed successfully.")
    except Exception as e:
        print(f"Database connection or execution failed: {e}")
    finally:
        if 'cur' in locals() and cur:
            cur.close()
        if 'con' in locals() and con.is_connected():
            con.close()

if __name__ == "__main__":
    run_migration()
