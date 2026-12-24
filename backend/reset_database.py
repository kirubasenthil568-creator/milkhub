import os
from dotenv import load_dotenv
load_dotenv()

import mysql.connector

def reset_database():
    print("Connecting to the database...")
    try:
        db_url = os.getenv("DATABASE_URL") or os.getenv("MYSQL_URL")
        if db_url:
            from urllib.parse import urlparse
            parsed = urlparse(db_url)
            con = mysql.connector.connect(
                host=parsed.hostname,
                port=parsed.port or 3306,
                user=parsed.username,
                password=parsed.password,
                database=parsed.path.lstrip("/"),
                ssl_disabled=os.getenv("DB_SSL_DISABLED", "False").lower() in ["true", "1"]
            )
        else:
            con = mysql.connector.connect(
                host=os.getenv("DB_HOST", "localhost"),
                port=int(os.getenv("DB_PORT", 3306)),
                user=os.getenv("DB_USER", "root"),
                password=os.getenv("DB_PASSWORD"),
                database=os.getenv("DB_NAME", "milk_hub")
            )
        cur = con.cursor()
        
        # Turn off foreign key checks temporarily if any exist
        cur.execute("SET FOREIGN_KEY_CHECKS = 0;")
        
        # Get list of all tables
        cur.execute("SHOW TABLES")
        tables = [row[0] for row in cur.fetchall()]
        
        print(f"Found tables: {tables}")
        for table in tables:
            print(f"Clearing table: {table}...")
            cur.execute(f"TRUNCATE TABLE {table}")
            
        cur.execute("SET FOREIGN_KEY_CHECKS = 1;")
        con.commit()
        print("All database tables cleared successfully.")
        
    except Exception as e:
        print(f"Error while resetting database tables: {e}")
    finally:
        if 'cur' in locals() and cur:
            cur.close()
        if 'con' in locals() and con.is_connected():
            con.close()

def clear_profile_images():
    profile_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "uploads", "profiles")
    if os.path.exists(profile_dir):
        print(f"Clearing files in profile directory: {profile_dir}...")
        for filename in os.listdir(profile_dir):
            file_path = os.path.join(profile_dir, filename)
            try:
                if os.path.isfile(file_path):
                    os.unlink(file_path)
                    print(f"Deleted profile image: {filename}")
            except Exception as e:
                print(f"Failed to delete {filename}: {e}")
    else:
        print("Profile directory not found, skipping.")

if __name__ == "__main__":
    print("=== STARTING APPLICATION RESET ===")
    reset_database()
    clear_profile_images()
    print("=== RESET COMPLETED ===")
