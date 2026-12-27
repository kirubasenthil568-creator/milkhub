import requests, sys
sys.path.insert(0, 'backend')
import app
serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_val = serializer.dumps({'author_id': '8371834D', 'author_name': 'kiruba', 'role': 'admin'})
r = requests.get('http://127.0.0.1:5000/api/farmer/passbook?author_id=8371834D&user_id=1001&from=2026-10-13&to=2026-10-27', cookies={'session': cookie_val})
print("status:", r.status_code)
d = r.json()
print("success:", d.get('success'))
print("is_settled:", d.get('is_settled'))
print("payment_status:", d.get('payment_status'))
print("closing_balance:", d.get('closing_balance'))
print("events count:", len(d.get('events', [])))
