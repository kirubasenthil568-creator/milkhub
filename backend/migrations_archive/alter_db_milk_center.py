import os
from dotenv import load_dotenv
load_dotenv()
import mysql.connector

def run():
    try:
        con = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME", "milk_hub")
        )
        cur = con.cursor()
        
        try:
            cur.execute("ALTER TABLE authors ADD COLUMN milk_center_name VARCHAR(255)")
            print("Added milk_center_name to authors")
        except mysql.connector.Error as err:
            if err.errno == 1060: # Duplicate column name
                print("Column milk_center_name already exists in authors")
            else:
                print(f"Error on authors: {err}")

        con.commit()
    except Exception as e:
        print(f"Connection error: {e}")
    finally:
        if 'cur' in locals():
            cur.close()
        if 'con' in locals():
            con.close()

if __name__ == "__main__":
    run()
