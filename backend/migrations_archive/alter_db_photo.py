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
        
        # Add profile_photo to users
        try:
            cur.execute("ALTER TABLE users ADD COLUMN profile_photo VARCHAR(255)")
            print("Added profile_photo to users")
        except mysql.connector.Error as err:
            if err.errno == 1060: # Duplicate column name
                print("Column profile_photo already exists in users")
            else:
                print(f"Error on users: {err}")

        # Add profile_photo to authors
        try:
            cur.execute("ALTER TABLE authors ADD COLUMN profile_photo VARCHAR(255)")
            print("Added profile_photo to authors")
        except mysql.connector.Error as err:
            if err.errno == 1060:
                print("Column profile_photo already exists in authors")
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
