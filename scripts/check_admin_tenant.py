import sys
with open('backend/app.py', encoding='utf-8') as f:
    text = f.read()
idx = text.find('def get_admin_tenant_id')
print(text[idx:idx+800])
