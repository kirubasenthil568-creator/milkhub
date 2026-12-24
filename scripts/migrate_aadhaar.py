#!/usr/bin/env python3
"""
scripts/migrate_aadhaar.py - Aadhaar Encryption Migration Script
Milk Hub ERP - Security Hardening Pass

Usage:
    # 1. Preview changes (DRY RUN by default, no changes made):
    python scripts/migrate_aadhaar.py

    # 2. Encrypt legacy plaintext Aadhaar values and populate last 4 digits:
    python scripts/migrate_aadhaar.py --apply

    # 3. Clear legacy plaintext aadhar_no column (run only AFTER verification and backup):
    python scripts/migrate_aadhaar.py --null-legacy

Prerequisites:
    Ensure AADHAAR_ENC_KEY is set in your environment or .env file.
    To generate a key, run:
        python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
"""

import os
import sys
import argparse
from urllib.parse import urlparse

# Ensure clean UTF-8 output on Windows terminals
if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

try:
    from dotenv import load_dotenv
    # Load from root directory or backend directory
    load_dotenv()
    _backend_env = os.path.join(os.path.dirname(__file__), "..", "backend", ".env")
    if os.path.exists(_backend_env):
        load_dotenv(_backend_env)
except ImportError:
    pass

try:
    import mysql.connector
except ImportError:
    print("❌ Error: mysql-connector-python is required. Install via: pip install mysql-connector-python")
    sys.exit(1)

try:
    from cryptography.fernet import Fernet
except ImportError:
    print("❌ Error: cryptography package is required. Install via: pip install cryptography")
    sys.exit(1)


def get_db_connection():
    db_url = os.getenv("DATABASE_URL") or os.getenv("MYSQL_URL")
    if db_url:
        parsed = urlparse(db_url)
        return mysql.connector.connect(
            host=parsed.hostname,
            port=parsed.port or 3306,
            user=parsed.username,
            password=parsed.password,
            database=parsed.path.lstrip("/"),
            ssl_disabled=os.getenv("DB_SSL_DISABLED", "False").lower() in ["true", "1"]
        )
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", 3306)),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME", "milk_hub")
    )


def main():
    parser = argparse.ArgumentParser(description="Migrate legacy plaintext Aadhaar numbers to encrypted at-rest storage.")
    parser.add_argument("--apply", action="store_true", help="Apply encryption to legacy plain-text Aadhaar records.")
    parser.add_argument("--null-legacy", action="store_true", help="Nullify legacy plaintext aadhar_no column for encrypted rows (run only after verified backup).")
    args = parser.parse_args()

    enc_key = os.getenv("AADHAAR_ENC_KEY")
    if not enc_key:
        print("❌ Error: AADHAAR_ENC_KEY environment variable is not set.")
        print("   Generate a valid key using:")
        print("   python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\"")
        print("   Then add it to your .env file as AADHAAR_ENC_KEY=<generated_key>")
        sys.exit(1)

    try:
        cipher = Fernet(enc_key.encode("utf-8"))
    except Exception as e:
        print(f"❌ Error initializing Fernet cipher with AADHAAR_ENC_KEY: {e}")
        sys.exit(1)

    try:
        con = get_db_connection()
        cur = con.cursor(dictionary=True)
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        sys.exit(1)

    print("=" * 60)
    print(" Milk Hub ERP - Aadhaar Encryption Migration")
    print("=" * 60)

    # 1. Nullify legacy mode
    if args.null_legacy:
        cur.execute("""
            SELECT COUNT(*) AS total
            FROM users
            WHERE aadhar_enc IS NOT NULL AND aadhar_no IS NOT NULL
        """)
        count_to_null = cur.fetchone()["total"]
        print(f"Found {count_to_null} user records with encrypted Aadhaar where legacy plain column is still populated.")

        if count_to_null == 0:
            print("✔ No records require legacy nullification.")
            return

        print("\n⚠️ WARNING: You are about to NULLIFY legacy plaintext aadhar_no values.")
        print("   Ensure you have taken a full database backup with mysqldump before proceeding.")
        cur.execute("""
            UPDATE users
            SET aadhar_no = NULL
            WHERE aadhar_enc IS NOT NULL AND aadhar_no IS NOT NULL
        """)
        con.commit()
        print(f"✔ Successfully cleared plain-text aadhar_no for {cur.rowcount} rows.")
        cur.close()
        con.close()
        return

    # 2. Scan for unencrypted records
    cur.execute("""
        SELECT id, user_id, aadhar_no, aadhar_enc, aadhar_last4
        FROM users
        WHERE aadhar_no IS NOT NULL AND aadhar_no != '' AND (aadhar_enc IS NULL OR aadhar_enc = '')
    """)
    records = cur.fetchall()
    total_found = len(records)

    print(f"Found {total_found} user record(s) with unencrypted plaintext Aadhaar.")

    if not args.apply:
        print("\n[DRY RUN MODE] No changes will be written to the database.")
        print("To encrypt these records, run this script with --apply:")
        print("    python scripts/migrate_aadhaar.py --apply")
        if total_found > 0:
            print("\nPreview of first 5 records:")
            for r in records[:5]:
                raw = str(r["aadhar_no"]).strip()
                last4 = raw[-4:] if len(raw) >= 4 else raw
                print(f"  User ID: {r['user_id']:<10} Raw length: {len(raw):<4} Last 4: ••••{last4}")
        cur.close()
        con.close()
        return

    # 3. Apply encryption
    print(f"\n[APPLY MODE] Encrypting {total_found} records...")
    updated_count = 0
    error_count = 0

    for r in records:
        raw = str(r["aadhar_no"]).strip()
        if not raw:
            continue
        try:
            encrypted_val = cipher.encrypt(raw.encode("utf-8")).decode("utf-8")
            last4 = raw[-4:] if len(raw) >= 4 else raw

            cur.execute("""
                UPDATE users
                SET aadhar_enc = %s, aadhar_last4 = %s
                WHERE id = %s
            """, (encrypted_val, last4, r["id"]))
            updated_count += 1
        except Exception as e:
            print(f"  ❌ Error encrypting user {r['user_id']} (id {r['id']}): {e}")
            error_count += 1

    con.commit()
    cur.close()
    con.close()

    print("\n" + "=" * 60)
    print(f"✔ Migration complete. Successfully encrypted {updated_count} record(s).")
    if error_count > 0:
        print(f"⚠ Encountered errors on {error_count} record(s).")
    print("=" * 60)
    print("Reminder: Test your application thoroughly. Once verified, run:")
    print("    python scripts/migrate_aadhaar.py --null-legacy")
    print("to clear the legacy plain-text column.")


if __name__ == "__main__":
    main()
