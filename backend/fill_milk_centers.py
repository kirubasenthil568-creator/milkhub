import os
from dotenv import load_dotenv
load_dotenv()
import mysql.connector

def run():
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
        
        try:
            cur.execute("UPDATE authors SET milk_center_name = 'My Milk Centre' WHERE milk_center_name IS NULL OR milk_center_name = ''")
            print(f"Updated {cur.rowcount} authors with a default milk centre name.")
        except mysql.connector.Error as err:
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
