import sys
sys.path.insert(0, '.')
from werkzeug.security import generate_password_hash
from backend.app import get_db

con = get_db()
con.autocommit = True
cur = con.cursor(dictionary=True)

# Set clean known passwords for farmers of author 4FE3E10A
cur.execute("UPDATE users SET password = %s WHERE author_id = '4FE3E10A'", (generate_password_hash("Farmer@123"),))

# Verify admin author credentials
cur.execute("SELECT author_id, author_name, phone FROM authors WHERE author_id = '4FE3E10A'")
author = cur.fetchone()

cur.execute("SELECT user_id, user_name, phone, login_id FROM users WHERE author_id = '4FE3E10A'")
farmers = cur.fetchall()

print("AUTHOR ADMIN:", author)
print("FARMERS:", farmers)
con.close()
