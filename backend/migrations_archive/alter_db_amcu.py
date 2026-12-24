import os
from dotenv import load_dotenv
load_dotenv()
import mysql.connector

def alter_db():
    try:
        con = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME", "milk_hub")
        )
        cur = con.cursor()

        # Add author_id column to milk_records table
        cur.execute("""
            ALTER TABLE milk_records
            ADD COLUMN IF NOT EXISTS author_id VARCHAR(255) AFTER id
        """)
        print("Column 'author_id' added successfully to 'milk_records'.")

        con.commit()

    except mysql.connector.Error as err:
        print(f"Error: {err}")
    finally:
        if 'cur' in locals() and cur:
            cur.close()
        if 'con' in locals() and con.is_connected():
            con.close()

if __name__ == "__main__":
    alter_db()
