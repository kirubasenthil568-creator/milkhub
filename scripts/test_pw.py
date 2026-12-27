import sys
from werkzeug.security import check_password_hash
sys.path.insert(0, 'backend')
import app
con = app.get_db()
cur = con.cursor(dictionary=True)
cur.execute("SELECT password FROM authors WHERE author_id = '8371834D'")
p_hash = cur.fetchone()['password']
for test_pw in ['password', '123456', 'admin', 'kiruba', 'Kiruba@123', 'kiruba123', '8754825767', 'password123', 'admin123']:
    if check_password_hash(p_hash, test_pw):
        print("MATCH FOUND:", test_pw)
        break
else:
    print("No common password match")
con.close()
