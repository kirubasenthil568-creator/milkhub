import sys
sys.path.insert(0, 'backend')
import app
con = app.get_db()
cur = con.cursor(dictionary=True)
cur.execute("SELECT author_id, author_name, email, phone, password FROM authors WHERE author_id = '8371834D'")
row = cur.fetchone()
print("author row:", row)
con.close()
