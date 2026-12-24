import os
from dotenv import load_dotenv
load_dotenv()
import mysql.connector

con = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME", "milk_hub")
        )
cur = con.cursor()

def run_query(q):
    try:
        cur.execute(q)
        print(f"Success: {q}")
    except Exception as e:
        print(f"Error on '{q}': {e}")

# In the database, authors and users have user_id/author_id as primary keys.
# We will drop the PRIMARY KEY on users and add a new auto-increment ID
print("Modifying users table...")

run_query("ALTER TABLE users DROP PRIMARY KEY;")

# Re-adding a surrogate primary key
run_query("ALTER TABLE users ADD COLUMN id INT AUTO_INCREMENT PRIMARY KEY FIRST;")

# Ensuring user_id is scoped to an author_id uniquely. (They share the same underlying ID logic, but contextually).
# We also have phone, phone_2, phone_3 and login_id UNIQUE KEYs currently. They should be dropped to allow the same numbers or IDs across different milk centers.

run_query("ALTER TABLE users DROP INDEX phone;")
run_query("ALTER TABLE users DROP INDEX phone_2;")
run_query("ALTER TABLE users DROP INDEX phone_3;")
run_query("ALTER TABLE users DROP INDEX login_id;")

run_query("ALTER TABLE users ADD UNIQUE KEY author_user_unique (author_id, user_id);")

con.commit()
cur.close()
con.close()
print("Migration completed.")
