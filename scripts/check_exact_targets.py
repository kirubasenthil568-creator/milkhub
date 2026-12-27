import sys
sys.stdout.reconfigure(encoding='utf-8')

with open('frontend/user.html', 'r', encoding='utf-8') as f:
    lines = f.readlines()

print("Sidebar target:")
for j in range(103, 112):
    print(f"{j+1}: {lines[j]}", end="")

print("\nSection target:")
for j in range(510, 566):
    print(f"{j+1}: {lines[j]}", end="")
