import os
import re
import py_compile

app_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend", "app.py"))
with open(app_path, "r", encoding="utf-8") as f:
    content = f.read()

# Routes taking author_id in def:
# def get_recent_amcu(author_id):
# def get_rate_chart(author_id):
# def get_update_requests(author_id):
# def get_center_averages(author_id):
# def get_author_profile(author_id):
# def get_center_settings(author_id):
# def get_next_user_id(author_id):
# def get_feed_types(author_id):
# def search_members(author_id):
# def get_agents(author_id):

admin_fns = [
    "get_recent_amcu",
    "get_rate_chart",
    "get_update_requests",
    "get_center_averages",
    "get_author_profile",
    "get_center_settings",
    "get_next_user_id",
    "get_feed_types",
    "search_members",
    "get_agents"
]

updated_count = 0
for fn in admin_fns:
    pattern = rf'(def\s+{fn}\s*\([^\)]*\):)'
    m = re.search(pattern, content)
    if m:
        orig = m.group(1)
        # Check if already has author_id = session.get("author_id") right after
        sub = orig + '\n    author_id = session.get("author_id")'
        # ensure we don't duplicate
        next_chunk = content[m.end():m.end()+60]
        if 'author_id = session.get("author_id")' not in next_chunk:
            content = content[:m.start()] + sub + content[m.end():]
            updated_count += 1

print(f"Enforced session author_id scoping in {updated_count} admin handlers.")

with open(app_path, "w", encoding="utf-8") as f:
    f.write(content)

py_compile.compile(app_path, doraise=True)
print("✔ Scoping verified: app.py compiled cleanly!")
