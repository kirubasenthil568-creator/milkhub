"""
================================================================================
Milk Hub ERP - Consolidated Database Migration & Schema Setup
================================================================================
This script automates database schema initialization, table provisioning,
incremental column updates, security credential widening, and performance indexing.
"""

import os
import sys
import mysql.connector

# ==============================================================================
# SECTION 1: SYSTEM & CONSOLE ENCODING
# ==============================================================================

# Ensure standard UTF-8 stream encoding on Windows console terminals
if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass  # Fall back to default terminal encoding if reconfigure is unsupported


# ==============================================================================
# SECTION 2: ENVIRONMENT CONFIGURATION
# ==============================================================================

# Load environment variables from .env file using python-dotenv
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # Fallback parser: Read .env line by line if python-dotenv is not installed
    _env_file = os.path.join(os.path.dirname(__file__), ".env")
    if os.path.exists(_env_file):
        try:
            with open(_env_file, "r", encoding="utf-8") as _f:
                for _line in _f:
                    _line = _line.strip()
                    if _line and not _line.startswith("#") and "=" in _line:
                        _k, _v = _line.split("=", 1)
                        os.environ.setdefault(_k.strip(), _v.strip())
        except Exception:
            pass  # Ignore file read errors and continue with system environment


# ==============================================================================
# SECTION 3: DATABASE CONNECTION FACTORY
# ==============================================================================

def get_connection():
    """Create and return an active MySQL database connection."""
    # Check for unified cloud database connection URL (e.g., Railway, Heroku, Render)
    db_url = os.getenv("DATABASE_URL") or os.getenv("MYSQL_URL")
    if db_url:
        from urllib.parse import urlparse
        parsed = urlparse(db_url)
        # Connect using parsed URL credentials
        return mysql.connector.connect(
            host=parsed.hostname,
            port=parsed.port or 3306,
            user=parsed.username,
            password=parsed.password,
            database=parsed.path.lstrip("/"),
            ssl_disabled=os.getenv("DB_SSL_DISABLED", "False").lower() in ["true", "1"]
        )

    # Standard connection using individual environment variables with safe defaults
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", 3306)),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME", "milk_hub")
    )


# ==============================================================================
# SECTION 4: DATABASE SCHEMA DEFINITIONS (TABLE DDL SPECIFICATIONS)
# ==============================================================================

# List of all primary and auxiliary application tables
TABLES = [
    # 1. authors: Milk collection center owners, credentials, banking info, and settings
    ("authors", """
        CREATE TABLE IF NOT EXISTS authors (
            author_id VARCHAR(20) NOT NULL,
            author_name VARCHAR(100) NOT NULL,
            phone VARCHAR(20) NOT NULL,
            password VARCHAR(255) NOT NULL,
            email VARCHAR(100) DEFAULT NULL,
            profile_photo VARCHAR(255) DEFAULT NULL,
            milk_center_name VARCHAR(255) DEFAULT NULL,
            sms_enabled TINYINT DEFAULT 0,
            address VARCHAR(255) DEFAULT NULL,
            gstin VARCHAR(20) DEFAULT NULL,
            bank_account_no VARCHAR(50) DEFAULT NULL,
            ifsc_code VARCHAR(20) DEFAULT NULL,
            bank_name VARCHAR(100) DEFAULT NULL,
            PRIMARY KEY (author_id),
            UNIQUE KEY phone (phone),
            UNIQUE KEY email (email)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
    """),

    # 2. users: Supplier farmers, credentials, KYC details, bank accounts, and RFID tags
    ("users", """
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id VARCHAR(20) NOT NULL,
            user_name VARCHAR(100) NOT NULL,
            phone VARCHAR(20) NOT NULL,
            password VARCHAR(255) NOT NULL,
            author_id VARCHAR(20) DEFAULT NULL,
            login_id VARCHAR(30) DEFAULT NULL,
            profile_photo VARCHAR(255) DEFAULT NULL,
            rfid_tag VARCHAR(100) DEFAULT NULL,
            aadhar_no VARCHAR(20) DEFAULT NULL,
            aadhar_enc TEXT DEFAULT NULL,
            aadhar_last4 CHAR(4) DEFAULT NULL,
            bank_account_no VARCHAR(50) DEFAULT NULL,
            ifsc_code VARCHAR(20) DEFAULT NULL,
            bank_name VARCHAR(100) DEFAULT NULL,
            collection_agent VARCHAR(100) DEFAULT NULL,
            user_name_local VARCHAR(150) DEFAULT NULL,
            KEY idx_users_phone (phone)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
    """),

    # 3. milk_records: Daily milk intake entries, quality testing, and payout status
    ("milk_records", """
        CREATE TABLE IF NOT EXISTS milk_records (
            id INT AUTO_INCREMENT PRIMARY KEY,
            author_id VARCHAR(255) DEFAULT NULL,
            user_id VARCHAR(50) DEFAULT NULL,
            user_name VARCHAR(100) DEFAULT NULL,
            date DATE DEFAULT NULL,
            shift VARCHAR(10) DEFAULT NULL,
            milk_type VARCHAR(20) DEFAULT 'Cow',
            quantity DECIMAL(10,2) DEFAULT NULL,
            fat DECIMAL(5,2) DEFAULT NULL,
            clr FLOAT DEFAULT NULL,
            snf DECIMAL(5,2) DEFAULT NULL,
            per_litre DECIMAL(10,2) DEFAULT NULL,
            total_amount DECIMAL(10,2) DEFAULT NULL,
            adulteration_urea VARCHAR(20) DEFAULT 'Negative',
            adulteration_starch VARCHAR(20) DEFAULT 'Negative',
            adulteration_detergent VARCHAR(20) DEFAULT 'Negative',
            adulteration_water DECIMAL(5,2) DEFAULT 0.00,
            payment_status VARCHAR(20) DEFAULT 'Pending',
            payment_utr VARCHAR(50) DEFAULT NULL,
            payment_date TIMESTAMP NULL DEFAULT NULL,
            incentive_applied DECIMAL(10,2) DEFAULT 0.00,
            ts_value DECIMAL(6,3) DEFAULT NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
    """),

    # 4. feed_details: Cattle feed sales and purchase debit transactions against farmers
    ("feed_details", """
        CREATE TABLE IF NOT EXISTS feed_details (
            id INT AUTO_INCREMENT PRIMARY KEY,
            author_id VARCHAR(255) DEFAULT NULL,
            user_id VARCHAR(50) DEFAULT NULL,
            date DATE DEFAULT NULL,
            feed_type VARCHAR(100) DEFAULT NULL,
            quantity DECIMAL(10,2) DEFAULT NULL,
            amount DECIMAL(10,2) DEFAULT NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
    """),

    # 5. rate_charts: Quality price calculation charts based on Total Solids (TS) and KGFAT slabs
    ("rate_charts", """
        CREATE TABLE IF NOT EXISTS rate_charts (
            id INT AUTO_INCREMENT PRIMARY KEY,
            author_id VARCHAR(20) NOT NULL,
            milk_type VARCHAR(20) DEFAULT 'Cow',
            ts1 DECIMAL(5,2) NOT NULL,
            ts2 DECIMAL(5,2) NOT NULL,
            kgfat DECIMAL(5,2) NOT NULL,
            rate_inc DECIMAL(5,2) DEFAULT 0.00,
            deleted_at TIMESTAMP NULL DEFAULT NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """),

    # 6. feed_types: Cattle feed product inventory catalog, unit prices, and stock bag counts
    ("feed_types", """
        CREATE TABLE IF NOT EXISTS feed_types (
            id INT AUTO_INCREMENT PRIMARY KEY,
            author_id VARCHAR(20) NOT NULL,
            feed_name VARCHAR(100) NOT NULL,
            feed_type VARCHAR(100) NOT NULL,
            stock_quantity DECIMAL(10,2) DEFAULT 100.00,
            unit_price DECIMAL(10,2) DEFAULT 0.00,
            FOREIGN KEY (author_id) REFERENCES authors(author_id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
    """),

    # 7. milk_records_audit: Detailed audit trail tracking every modification to milk records
    ("milk_records_audit", """
        CREATE TABLE IF NOT EXISTS milk_records_audit (
            id INT AUTO_INCREMENT PRIMARY KEY,
            record_id INT NOT NULL,
            changed_by VARCHAR(100) NOT NULL,
            changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            field_name VARCHAR(50) NOT NULL,
            old_value VARCHAR(100) NOT NULL,
            new_value VARCHAR(100) NOT NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """),

    # 8. disputes: Formal farmer complaints on milk intake readings and admin resolution records
    ("disputes", """
        CREATE TABLE IF NOT EXISTS disputes (
            id INT AUTO_INCREMENT PRIMARY KEY,
            record_id INT NOT NULL,
            user_id VARCHAR(50) NOT NULL,
            author_id VARCHAR(50) NOT NULL,
            query_text TEXT NOT NULL,
            status VARCHAR(20) DEFAULT 'open',
            resolution_note TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            resolved_at TIMESTAMP NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """),

    # 9. update_requests: Farmer profile KYC change requests awaiting administrator approval
    ("update_requests", """
        CREATE TABLE IF NOT EXISTS update_requests (
            id INT AUTO_INCREMENT PRIMARY KEY,
            author_id VARCHAR(255) DEFAULT NULL,
            user_id VARCHAR(50) NOT NULL,
            field_name VARCHAR(50) NOT NULL,
            new_value VARCHAR(255) NOT NULL,
            status VARCHAR(20) DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """),

    # 10. farmer_notifications: Dedicated push/inbox alert logs for supplier farmers
    ("farmer_notifications", """
        CREATE TABLE IF NOT EXISTS farmer_notifications (
            id INT AUTO_INCREMENT PRIMARY KEY,
            author_id VARCHAR(20) NOT NULL,
            user_id VARCHAR(50) NOT NULL,
            title VARCHAR(150) NOT NULL,
            message TEXT NOT NULL,
            notification_type VARCHAR(50) DEFAULT 'info',
            is_read TINYINT DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_farmer_notif (author_id, user_id, is_read)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """),

    # 11. farmer_requests: Farmer self-service requests for cash advances and cattle feed orders
    ("farmer_requests", """
        CREATE TABLE IF NOT EXISTS farmer_requests (
            id INT AUTO_INCREMENT PRIMARY KEY,
            author_id VARCHAR(50),
            user_id VARCHAR(50),
            request_type ENUM('CASH_ADVANCE','FEED_ORDER'),
            feed_type VARCHAR(100) NULL,
            quantity DECIMAL(10,2) NULL,
            amount DECIMAL(10,2) NULL,
            note VARCHAR(255),
            status ENUM('PENDING','APPROVED','REJECTED','CANCELLED') DEFAULT 'PENDING',
            admin_note VARCHAR(255),
            decided_at DATETIME NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_farmer_req_author (author_id),
            INDEX idx_farmer_req_user (user_id, status)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """),

    # 12. advances: Direct and requested cash advances disbursed to farmers with recovery tracking
    ("advances", """
        CREATE TABLE IF NOT EXISTS advances (
            id INT AUTO_INCREMENT PRIMARY KEY,
            author_id VARCHAR(50),
            user_id VARCHAR(50),
            date DATE,
            amount DECIMAL(10,2),
            recovered DECIMAL(10,2) DEFAULT 0,
            status ENUM('OPEN','CLEARED') DEFAULT 'OPEN',
            request_id INT NULL,
            INDEX idx_advances_author_user (author_id, user_id, status)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """),

    # 13. animals: Cattle and livestock registry with tag numbers, breed, and lactation history
    ("animals", """
        CREATE TABLE IF NOT EXISTS animals (
            id INT AUTO_INCREMENT PRIMARY KEY,
            author_id VARCHAR(50),
            user_id VARCHAR(50),
            tag_no VARCHAR(30),
            name VARCHAR(50),
            species ENUM('COW','BUFFALO'),
            breed VARCHAR(50),
            date_of_birth DATE NULL,
            lactation_no TINYINT DEFAULT 1,
            last_calving_date DATE NULL,
            status ENUM('MILKING','DRY','PREGNANT','SOLD','DEAD') DEFAULT 'MILKING',
            notes VARCHAR(255),
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY uq_tag (author_id, user_id, tag_no),
            INDEX idx_animals_author_user (author_id, user_id, status)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """),

    # 14. animal_events: Reproductive, veterinary, vaccination, and calving scheduled milestones
    ("animal_events", """
        CREATE TABLE IF NOT EXISTS animal_events (
            id INT AUTO_INCREMENT PRIMARY KEY,
            animal_id INT NOT NULL,
            user_id VARCHAR(50) NOT NULL,
            author_id VARCHAR(50) NOT NULL,
            event_type ENUM('INSEMINATION','PREGNANCY_CHECK','EXPECTED_CALVING','CALVED','VACCINATION','DEWORMING','DRY_OFF','VET_VISIT','OTHER') NOT NULL,
            due_date DATE NOT NULL,
            done_date DATE NULL DEFAULT NULL,
            status ENUM('PLANNED','DONE','SKIPPED') DEFAULT 'PLANNED',
            notes VARCHAR(255) DEFAULT NULL,
            notified_at TIMESTAMP NULL DEFAULT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_animal_events_lookup (author_id, user_id, status, due_date),
            INDEX idx_animal_events_animal (animal_id),
            CONSTRAINT fk_animal_events_animal FOREIGN KEY (animal_id) REFERENCES animals(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """),

    # 15. notifications: Centralized multi-recipient notification center
    ("notifications", """
        CREATE TABLE IF NOT EXISTS notifications (
            id INT AUTO_INCREMENT PRIMARY KEY,
            author_id VARCHAR(50) NOT NULL,
            user_id VARCHAR(50) NOT NULL,
            type VARCHAR(50) DEFAULT 'info',
            title VARCHAR(150) NOT NULL,
            body TEXT NOT NULL,
            link VARCHAR(255) DEFAULT NULL,
            is_read TINYINT DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_notifications_user (author_id, user_id, is_read, created_at)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """),

    # 16. insight_cache: Cached AI quality, supply forecast, and advisory analysis responses
    ("insight_cache", """
        CREATE TABLE IF NOT EXISTS insight_cache (
            id INT AUTO_INCREMENT PRIMARY KEY,
            author_id VARCHAR(50) NOT NULL,
            user_id VARCHAR(50) NOT NULL,
            cache_date DATE NOT NULL,
            payload JSON NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY uq_insight_cache (author_id, user_id, cache_date)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """),

    # 17. weather_cache: Cached meteorological forecast telemetry for cattle heat-stress prevention
    ("weather_cache", """
        CREATE TABLE IF NOT EXISTS weather_cache (
            author_id VARCHAR(50) PRIMARY KEY,
            fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            payload JSON NOT NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """),

    # 18. heat_alert_log: Historical log of temperature-humidity index alerts dispatched to farmers
    ("heat_alert_log", """
        CREATE TABLE IF NOT EXISTS heat_alert_log (
            id INT AUTO_INCREMENT PRIMARY KEY,
            author_id VARCHAR(50) NOT NULL,
            alert_date DATE NOT NULL,
            level VARCHAR(20) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY uq_heat_alert_author_date (author_id, alert_date)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """),

    # 19. kyc_reveal_log: Security access audit trail tracking administrative farmer KYC unlocks
    ("kyc_reveal_log", """
        CREATE TABLE IF NOT EXISTS kyc_reveal_log (
            id INT AUTO_INCREMENT PRIMARY KEY,
            author_id VARCHAR(50) NOT NULL,
            user_id VARCHAR(50) NOT NULL,
            revealed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            ip VARCHAR(45) NOT NULL,
            INDEX idx_kyc_reveal (author_id, user_id, revealed_at)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """),

    # 20. analyzer_profiles: Serial port communication profiles for hardware milk analyzers
    ("analyzer_profiles", """
        CREATE TABLE IF NOT EXISTS analyzer_profiles (
            id INT AUTO_INCREMENT PRIMARY KEY,
            author_id VARCHAR(50) NOT NULL,
            name VARCHAR(80) NOT NULL,
            baud_rate INT DEFAULT 9600,
            data_bits TINYINT DEFAULT 8,
            parity ENUM('none','even','odd') DEFAULT 'none',
            stop_bits TINYINT DEFAULT 1,
            flow_control ENUM('none','hardware') DEFAULT 'none',
            line_ending ENUM('LF','CRLF','CR') DEFAULT 'LF',
            line_pattern VARCHAR(300) NOT NULL,
            is_active TINYINT DEFAULT 0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_analyzer_profiles_author (author_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """),

    # 21. analyzer_readings: Ingested telemetry buffer storing automated analyzer sensor lines
    ("analyzer_readings", """
        CREATE TABLE IF NOT EXISTS analyzer_readings (
            id INT AUTO_INCREMENT PRIMARY KEY,
            author_id VARCHAR(50) NOT NULL,
            profile_id INT NULL,
            received_at DATETIME(3) NOT NULL,
            raw_line VARCHAR(300) NOT NULL,
            parsed JSON NULL,
            status ENUM('PENDING','USED','EXPIRED','REJECTED') DEFAULT 'PENDING',
            reject_reason VARCHAR(120) NULL,
            used_record_id INT NULL,
            INDEX idx_analyzer_readings_lookup (author_id, status, received_at)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """),

    # 22. payouts: Reconciled farmer payday settlement records debited against the ledger
    ("payouts", """
        CREATE TABLE IF NOT EXISTS payouts (
            id INT AUTO_INCREMENT PRIMARY KEY,
            author_id VARCHAR(50) NOT NULL,
            user_id VARCHAR(50) NOT NULL,
            date DATE NOT NULL,
            amount DECIMAL(10,2) NOT NULL,
            payment_mode VARCHAR(50) DEFAULT 'CASH',
            reference_no VARCHAR(100) DEFAULT NULL,
            notes VARCHAR(255) DEFAULT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_payouts_author_user_date (author_id, user_id, date)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
    """),

    # 23. supply_certificates: Verifiable milk supply certificates with cryptographically random tokens and metrics
    ("supply_certificates", """
        CREATE TABLE IF NOT EXISTS supply_certificates (
            id INT AUTO_INCREMENT PRIMARY KEY,
            cert_code VARCHAR(32) NOT NULL,
            author_id VARCHAR(20) NOT NULL,
            user_id VARCHAR(20) NOT NULL,
            period_from DATE NOT NULL,
            period_to DATE NOT NULL,
            total_litres DECIMAL(10,2) NOT NULL DEFAULT 0.00,
            avg_fat DECIMAL(5,2) NOT NULL DEFAULT 0.00,
            avg_snf DECIMAL(5,2) NOT NULL DEFAULT 0.00,
            total_earnings DECIMAL(12,2) NOT NULL DEFAULT 0.00,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY idx_cert_code (cert_code),
            KEY idx_cert_author_user (author_id, user_id),
            FOREIGN KEY (author_id) REFERENCES authors(author_id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
    """)
]


# ==============================================================================
# SECTION 5: INCREMENTAL SCHEMA COLUMNS SPECIFICATION
# ==============================================================================

# Columns to conditionally ensure across database versions
COLUMNS_TO_ENSURE = [
    # Authors table evolutionary columns
    ("authors", "milk_center_name", "VARCHAR(255) DEFAULT NULL"),           # Collection center brand name
    ("authors", "profile_photo", "VARCHAR(255) DEFAULT NULL"),              # Admin profile picture file path
    ("authors", "sms_enabled", "TINYINT DEFAULT 0"),                        # Flag for automated supplier SMS alerts
    ("authors", "advance_cap_percent", "DECIMAL(5,2) DEFAULT 50.00"),       # Max allowable advance % against 15-day milk revenue
    ("authors", "address", "VARCHAR(255) DEFAULT NULL"),                    # Physical collection centre location
    ("authors", "gstin", "VARCHAR(20) DEFAULT NULL"),                       # Business tax registration identifier
    ("authors", "bank_account_no", "VARCHAR(50) DEFAULT NULL"),             # Center bank account number
    ("authors", "ifsc_code", "VARCHAR(20) DEFAULT NULL"),                   # Center bank branch IFSC code
    ("authors", "bank_name", "VARCHAR(100) DEFAULT NULL"),                  # Bank institutional name
    ("authors", "latitude", "DECIMAL(9,6) DEFAULT NULL"),                   # Geographic coordinate latitude
    ("authors", "longitude", "DECIMAL(9,6) DEFAULT NULL"),                  # Geographic coordinate longitude
    ("authors", "analyzer_required", "TINYINT DEFAULT 0"),                  # Enforce automated analyzer capture flag

    # Users (Farmers) table evolutionary columns
    ("users", "author_id", "VARCHAR(20) DEFAULT NULL"),                     # Multi-tenant center owner reference
    ("users", "login_id", "VARCHAR(30) DEFAULT NULL"),                      # Unique alphanumeric member login code
    ("users", "profile_photo", "VARCHAR(255) DEFAULT NULL"),                # Farmer profile photo file path
    ("users", "rfid_tag", "VARCHAR(100) DEFAULT NULL"),                     # RFID can card identifier tag
    ("users", "aadhar_no", "VARCHAR(20) DEFAULT NULL"),                     # Masked Aadhaar number for visual reference
    ("users", "aadhar_enc", "TEXT DEFAULT NULL"),                           # AES-256 encrypted sensitive Aadhaar payload
    ("users", "aadhar_last4", "CHAR(4) DEFAULT NULL"),                      # Unmasked final 4 digits for verification
    ("users", "bank_account_no", "VARCHAR(50) DEFAULT NULL"),               # Member direct deposit bank account
    ("users", "ifsc_code", "VARCHAR(20) DEFAULT NULL"),                     # Member bank branch IFSC identifier
    ("users", "bank_name", "VARCHAR(100) DEFAULT NULL"),                    # Member financial institution name
    ("users", "collection_agent", "VARCHAR(100) DEFAULT NULL"),             # Route collection agent or village society
    ("users", "user_name_local", "VARCHAR(150) DEFAULT NULL"),              # Regional script / vernacular name display

    # Milk records table evolutionary columns
    ("milk_records", "author_id", "VARCHAR(255) DEFAULT NULL"),             # Multi-tenant collection center reference
    ("milk_records", "milk_type", "VARCHAR(20) DEFAULT 'Cow'"),             # Milk species category (Cow or Buffalo)
    ("milk_records", "adulteration_urea", "VARCHAR(20) DEFAULT 'Negative'"), # Chemical adulteration test: Urea
    ("milk_records", "adulteration_starch", "VARCHAR(20) DEFAULT 'Negative'"), # Chemical adulteration test: Starch
    ("milk_records", "adulteration_detergent", "VARCHAR(20) DEFAULT 'Negative'"), # Chemical adulteration test: Detergent
    ("milk_records", "adulteration_water", "DECIMAL(5,2) DEFAULT 0.00"),    # Added water percentage estimation
    ("milk_records", "payment_status", "VARCHAR(20) DEFAULT 'Pending'"),    # Settlement state (Pending, Processing, Paid)
    ("milk_records", "payment_utr", "VARCHAR(50) DEFAULT NULL"),            # Bank transfer reference or UTR transaction number
    ("milk_records", "payment_date", "TIMESTAMP NULL DEFAULT NULL"),        # Timestamp of completed payment disbursement
    ("milk_records", "incentive_applied", "DECIMAL(10,2) DEFAULT 0.00"),    # Quality or volume bonus incentive in rupees
    ("milk_records", "ts_value", "DECIMAL(6,3) DEFAULT NULL"),              # Calculated Total Solids percentage value
    ("milk_records", "source", "ENUM('MANUAL','ANALYZER','MANUAL_OVERRIDE') NOT NULL DEFAULT 'MANUAL'"), # Entry origin
    ("milk_records", "analyzer_reading_id", "INT NULL DEFAULT NULL"),       # Foreign link to hardware telemetry stream
    ("milk_records", "override_reason", "VARCHAR(200) DEFAULT NULL"),       # Rationale for manual reading alteration

    # Feed sales details evolutionary columns
    ("feed_details", "author_id", "VARCHAR(255) DEFAULT NULL"),            # Multi-tenant center owner reference
    ("feed_details", "created_at", "DATETIME DEFAULT CURRENT_TIMESTAMP"),   # Transaction creation timestamp
    ("feed_details", "request_id", "INT DEFAULT NULL"),                     # Linked farmer feed self-order request ID

    # Feed catalog evolutionary columns
    ("feed_types", "stock_quantity", "DECIMAL(10,2) DEFAULT 100.00"),       # In-stock inventory count in bags
    ("feed_types", "unit_price", "DECIMAL(10,2) DEFAULT 0.00"),             # Retail selling price per bag in rupees

    # Rate chart evolutionary columns
    ("rate_charts", "milk_type", "VARCHAR(20) DEFAULT 'Cow'"),              # Milk species slab (Cow or Buffalo)
    ("rate_charts", "deleted_at", "TIMESTAMP NULL DEFAULT NULL"),           # Soft-deletion archive timestamp

    # Member update requests evolutionary columns
    ("update_requests", "author_id", "VARCHAR(255) DEFAULT NULL")           # Multi-tenant center owner reference
]


# ==============================================================================
# SECTION 6: MIGRATION RUNNER ENGINE
# ==============================================================================

def run_migration():
    """Execute the full database provisioning and schema migration suite."""
    print("=" * 60)
    print(" Milk Hub - Consolidated Database Migration & Schema Setup")
    print("=" * 60)

    # Establish database connection
    try:
        con = get_connection()
        cur = con.cursor()
    except Exception as e:
        print(f"❌ Failed to connect to MySQL database: {e}")
        return

    # --------------------------------------------------------------------------
    # Step 1: Ensure All Base and Auxiliary Tables Exist
    # --------------------------------------------------------------------------
    print("\n[1/4] Ensuring all tables exist...")
    for t_name, ddl in TABLES:
        try:
            cur.execute(ddl)
            print(f"  ✔ Table verified/created: {t_name}")
        except Exception as e:
            print(f"  ⚠ Notice on table {t_name}: {e}")

    con.commit()  # Persist table creations

    # --------------------------------------------------------------------------
    # Step 2: Ensure All Required Columns Exist Across Tables
    # --------------------------------------------------------------------------
    print("\n[2/4] Ensuring all columns exist across tables...")
    applied_cols = 0
    skipped_cols = 0

    for tbl, col, col_def in COLUMNS_TO_ENSURE:
        try:
            # Check existence via information_schema before attempting ALTER TABLE
            cur.execute("""
                SELECT COUNT(*) FROM information_schema.columns
                WHERE table_schema = DATABASE() AND table_name = %s AND column_name = %s
            """, (tbl, col))
            exists = cur.fetchone()[0] > 0

            if exists:
                skipped_cols += 1  # Column is already present
            else:
                cur.execute(f"ALTER TABLE {tbl} ADD COLUMN {col} {col_def}")
                print(f"  ✔ Added column: {tbl}.{col}")
                applied_cols += 1
        except mysql.connector.Error as err:
            if err.errno == 1060:  # Error 1060: Duplicate column name
                skipped_cols += 1
            else:
                print(f"  ⚠ Error adding {tbl}.{col}: {err}")

    con.commit()  # Persist added columns
    print(f"  -> Columns check done ({applied_cols} newly added, {skipped_cols} already existed).")

    # --------------------------------------------------------------------------
    # Step 2b: Verify Password Column Width for Secure Password Hashes
    # --------------------------------------------------------------------------
    print("\n[2b/4] Checking password column width (VARCHAR(255))...")
    for tbl in ["users", "authors"]:
        try:
            # Query column character length from information_schema
            cur.execute("""
                SELECT CHARACTER_MAXIMUM_LENGTH FROM information_schema.columns
                WHERE table_schema = DATABASE() AND table_name = %s AND column_name = 'password'
            """, (tbl,))
            row = cur.fetchone()

            # Widen column if smaller than 255 characters
            if row and (row[0] is None or row[0] < 255):
                cur.execute(f"ALTER TABLE {tbl} MODIFY COLUMN password VARCHAR(255) NOT NULL")
                print(f"  ✔ Widened {tbl}.password to VARCHAR(255)")
            else:
                print(f"  ✔ {tbl}.password is already VARCHAR(255) or wider")
        except Exception as e:
            print(f"  ⚠ Notice on {tbl}.password width check: {e}")

    con.commit()  # Persist password column widening

    # --------------------------------------------------------------------------
    # Step 3: Multi-Tenant Scoping Keys & Constraints
    # --------------------------------------------------------------------------
    print("\n[3/4] Checking users table constraints and keys...")
    try:
        # Check if the composite unique key author_user_unique already exists
        cur.execute("""
            SELECT COUNT(*) FROM information_schema.statistics 
            WHERE table_schema = DATABASE() AND table_name = 'users' AND index_name = 'author_user_unique'
        """)
        has_unique_key = cur.fetchone()[0] > 0

        if not has_unique_key:
            # Remove legacy global unique indexes that prevent multi-tenant membership
            for idx in ["phone", "phone_2", "phone_3", "login_id"]:
                try:
                    cur.execute(f"ALTER TABLE users DROP INDEX {idx}")
                except mysql.connector.Error as err:
                    if err.errno != 1091:  # Error 1091: Can't DROP index; doesn't exist
                        pass

            # Add composite unique constraint scoped per center author
            try:
                cur.execute("ALTER TABLE users ADD UNIQUE KEY author_user_unique (author_id, user_id)")
                print("  ✔ Added composite UNIQUE KEY author_user_unique (author_id, user_id) on users.")
            except Exception as e:
                print(f"  ⚠ Notice on author_user_unique key: {e}")
        else:
            print("  ✔ author_user_unique index is already configured.")
    except Exception as e:
        print(f"  ⚠ Key check notice: {e}")

    con.commit()  # Persist key changes

    # --------------------------------------------------------------------------
    # Step 4: Performance Indexes for Reporting and Telemetry
    # --------------------------------------------------------------------------
    print("\n[4/4] Checking performance indexes on milk_records...")
    performance_indexes = [
        # Optimized lookup for farmer-specific date range queries
        ("idx_milk_records_user_date", "CREATE INDEX idx_milk_records_user_date ON milk_records (user_id, date);"),
        # Optimized lookup for center-wide date range aggregations
        ("idx_milk_records_author_date", "CREATE INDEX idx_milk_records_author_date ON milk_records (author_id, date);"),
        # Optimized lookup for real-time hardware telemetry streams
        ("idx_analyzer_readings_lookup", "CREATE INDEX idx_analyzer_readings_lookup ON analyzer_readings (author_id, status, received_at);")
    ]

    for idx_name, idx_ddl in performance_indexes:
        try:
            cur.execute(idx_ddl)
            print(f"  ✔ Created index: {idx_name}")
        except mysql.connector.Error as err:
            if err.errno == 1061:  # Error 1061: Duplicate key name
                print(f"  ✔ Index {idx_name} already exists.")
            else:
                print(f"  ⚠ Notice on index {idx_name}: {err}")

    con.commit()  # Persist performance indexes

    # Close database cursor and connection handles
    cur.close()
    con.close()

    print("\n" + "=" * 60)
    print(" ✅ Database is fully up to date with all Milk Hub features!")
    print("=" * 60)


# ==============================================================================
# SECTION 7: SCRIPT EXECUTION ENTRYPOINT
# ==============================================================================

if __name__ == "__main__":
    # Run migrations when invoked directly from command line
    run_migration()
