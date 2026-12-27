import os

app_path = os.path.join(os.path.dirname(__file__), "..", "backend", "app.py")
with open(app_path, "r", encoding="utf-8") as f:
    lines = f.readlines()

targets = [3000, 3017, 3034, 3225, 3323, 4602, 6794, 7276]

for t in targets:
    print(f"\n=================== Line {t} ===================")
    start = max(0, t - 20)
    end = min(len(lines), t + 3)
    for i in range(start, end):
        safe_line = lines[i].encode("ascii", "replace").decode("ascii")
        print(f"{i+1:4d}: {safe_line}", end="")
