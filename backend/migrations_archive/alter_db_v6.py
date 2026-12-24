import os
from dotenv import load_dotenv
load_dotenv()
import mysql.connector

def run_migration():
    print("Starting database migration (v6) - Adding adulteration columns to milk_records...")
    try:
        con = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME", "milk_hub")
        )
        cur = con.cursor()

        # Alter table milk_records
        columns_to_add = [
            ("adulteration_urea", "VARCHAR(20) DEFAULT 'Negative'"),
            ("adulteration_starch", "VARCHAR(20) DEFAULT 'Negative'"),
            ("adulteration_detergent", "VARCHAR(20) DEFAULT 'Negative'"),
            ("adulteration_water", "DECIMAL(5,2) DEFAULT 0.0")
        ]

        for col_name, col_type in columns_to_add:
            try:
                cur.execute(f"ALTER TABLE milk_records ADD COLUMN {col_name} {col_type}")
                print(f"Successfully added '{col_name}' column.")
            except mysql.connector.Error as err:
                if err.errno == 1060:
                    print(f"'{col_name}' column already exists.")
                else:
                    raise err

        con.commit()
        print("Database migration v6 completed successfully.")
    except Exception as e:
        print(f"Database connection or execution failed: {e}")
    finally:
        if 'cur' in locals() and cur:
            cur.close()
        if 'con' in locals() and con.is_connected():
            con.close()

if __name__ == "__main__":
    run_migration()
