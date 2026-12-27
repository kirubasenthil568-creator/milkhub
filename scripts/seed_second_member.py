import sys
sys.path.insert(0, "backend")
import app

print("=== SEEDING MEMBER MH-1002 FOR BOTH AUTHORS ===")
db = app.get_db()
cur = db.cursor(dictionary=True)

for aid in ["4FE3E10A", "8371834D"]:
    # 1. Check if MH-1002 exists under this author
    cur.execute("SELECT * FROM users WHERE author_id=%s AND user_id=%s", (aid, "MH-1002"))
    row = cur.fetchone()
    if not row:
        cur.execute("""
            INSERT INTO users (user_id, user_name, phone, password, author_id, login_id)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            "MH-1002",
            "karthi",
            "9876543211",
            "scrypt:32768:8:1$CTzn1FwzWCDDEPlu$76d1931e16e23e732a3d0877f11a844ee13ff4ae8b148b7c86347a7dd2c387f2f2a1288938d6b615df38e7f4ddaa1b4215e605b309160c69a3156210f03810fc",
            aid,
            "MH-1002"
        ))
        print(f"Inserted user MH-1002 for author {aid}")
    else:
        print(f"User MH-1002 already exists for author {aid}")

    # 2. Check if animal for MH-1002 exists under this author
    cur.execute("SELECT * FROM animals WHERE author_id=%s AND user_id=%s", (aid, "MH-1002"))
    a_row = cur.fetchone()
    if not a_row:
        cur.execute("""
            INSERT INTO animals (author_id, user_id, tag_no, name, species, breed, lactation_no, status, last_calving_date, notes)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            aid,
            "MH-1002",
            "002",
            "Ganga",
            "COW",
            "Jersey",
            2,
            "MILKING",
            "2026-10-15",
            "Second member high-yield cow"
        ))
        print(f"Inserted animal #002 (Ganga) for MH-1002 under author {aid}")
    else:
        print(f"Animal for MH-1002 already exists under author {aid}")

db.commit()
print("Seeding completed successfully!")
