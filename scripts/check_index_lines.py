with open('frontend/index.html', 'r', encoding='utf-8') as f:
    lines = f.readlines()

print("Around line 86:")
for j in range(80, 92):
    if j < len(lines):
        print(f"{j+1}: {lines[j]}", end="")

print("\nAround line 143:")
for j in range(138, 148):
    if j < len(lines):
        print(f"{j+1}: {lines[j]}", end="")
