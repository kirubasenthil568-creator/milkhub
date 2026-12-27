with open("backend/app.py", "r", encoding="utf-8") as f:
    lines = f.readlines()

new_lines = []
for line in lines:
    if "special character (!@#$%^&*)" in line and "if not re.search(" in lines[lines.index(line)-1]:
        pass
    if "if not re.search(" in line and "special character" in lines[lines.index(line)+1]:
        new_lines.append('        if not re.search(r"[^a-zA-Z0-9\\s]", password):\n')
    else:
        new_lines.append(line)

with open("backend/app.py", "w", encoding="utf-8") as f:
    f.writelines(new_lines)
print("Updated special character check in backend/app.py")
