import os
from dotenv import load_dotenv
load_dotenv()
import mysql.connector

def run_migration():
    print("Starting database migration (v5) - Creating feed_types table...")
    try:
        con = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME", "milk_hub")
        )
        cur = con.cursor()

        # Create feed_types table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS feed_types (
                id INT AUTO_INCREMENT PRIMARY KEY,
                author_id VARCHAR(20) NOT NULL,
                feed_name VARCHAR(100) NOT NULL,
                feed_type VARCHAR(100) NOT NULL,
                FOREIGN KEY (author_id) REFERENCES authors(author_id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
        """)
        print("Successfully created 'feed_types' table.")

        con.commit()
        print("Database migration v5 completed successfully.")
    except Exception as e:
        print(f"Database connection or execution failed: {e}")
    finally:
        if 'cur' in locals() and cur:
            cur.close()
        if 'con' in locals() and con.is_connected():
            con.close()

if __name__ == "__main__":
    run_migration()
