import requests, sys
sys.path.insert(0, 'backend')
import app
serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_val = serializer.dumps({'author_id': '8371834D', 'author_name': 'kiruba', 'role': 'admin'})
r = requests.get('http://127.0.0.1:5000/get_author_profile/8371834D', cookies={'session': cookie_val})
print("get_author_profile status:", r.status_code, r.text)
