# Milk Hub ERP — Milk Collection Center Management System

A web-based Enterprise Resource Planning (ERP) application designed to streamline operations for milk collection centers and dairy suppliers. The system enables center managers (Authors) to log daily milk collection parameters, manage cattle feed inventory/sales, bulk-upload records via Excel, and allows suppliers (Users/Farmers) to log in to view their supply logs, payments, and feed purchase history.

---

## 🚀 Key Features

### 👤 User Roles & Auth
* **Unified Login Panel:** Single portal for both collection center managers (Authors) and suppliers (Users).
* **Author Registration:** Direct sign-up for new milk collection center administrators.

### 🏢 Author (Manager) Dashboard
* **Supplier Management:** Register, update, and manage farmers/suppliers.
* **Direct Entry Logging:** Real-time logging of milk parameters:
  * Quantity (Liters)
  * Fat % & CLR (Corrected Lactometer Reading)
  * SNF % (Solid-Not-Fat) calculation
  * Automatic Rate per Litre and Total Amount calculations.
* **Bulk Import:** Excel sheet parsing to upload hundreds of collection records simultaneously.
* **Feed Management:** Record and distribute cattle feed purchases to suppliers.

### 🌾 Supplier (Farmer/User) Dashboard
* **Personalized View:** Check total milk supplied, average quality parameters, and earnings.
* **Historical Logs:** Browse past submissions with filters for shifts (AM/PM) and date ranges.
* **Feed Purchase History:** Monitor feed outstanding amounts and feed types purchased.

---

## 🛠️ Technology Stack

| Layer | Technologies Used |
| :--- | :--- |
| **Frontend** | HTML5, Vanilla CSS3 (custom responsive styling), JavaScript (ES6, Fetch API), FontAwesome |
| **Backend** | Python 3, Flask, Flask-CORS, Pandas (for Excel processing) |
| **Database** | MySQL |

---

## 📁 Directory Structure

```
milk hub/
├── backend/
│   ├── app.py                     # Main Flask Application & API Routes
│   ├── requirements.txt           # Python dependencies
│   ├── schema_utf8.txt            # Database schema definitions
│   ├── database.db                # SQLite database (if applicable/used as local backup)
│   ├── migrate_db.py              # Consolidated database schema setup & migrations
│   ├── fill_milk_centers.py       # Initial data seeder script
│   └── utils/                     # Backend helper scripts
├── frontend/
│   ├── index.html                 # Login page (Landing)
│   ├── author_signup.html         # Sign-up page for Milk Center Admins
│   ├── author.html                # Admin/Manager Dashboard
│   ├── user.html                  # Supplier/Farmer Dashboard
│   ├── script.js                  # Frontend API requests & client-side logic
│   ├── style.css                  # Custom styling and component layout
│   └── package.json               # Package setup and build tool settings
└── README.md                      # Project documentation (this file)
```

---

## 🗄️ Database Schema

The database consists of 4 main tables:

### 1. `authors`
Stores details of the milk collection center administrators.
```sql
CREATE TABLE `authors` (
  `author_id` varchar(20) NOT NULL,
  `author_name` varchar(100) NOT NULL,
  `phone` varchar(20) NOT NULL,
  `password` varchar(100) NOT NULL,
  `email` varchar(100) DEFAULT NULL,
  `profile_photo` varchar(255) DEFAULT NULL,
  `milk_center_name` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`author_id`),
  UNIQUE KEY `phone` (`phone`),
  UNIQUE KEY `email` (`email`)
);
```

### 2. `users`
Stores details of the farmers/suppliers registered under an administrator.
```sql
CREATE TABLE `users` (
  `id` int NOT NULL AUTO_INCREMENT,
  `user_id` varchar(20) NOT NULL,
  `user_name` varchar(100) NOT NULL,
  `phone` varchar(20) NOT NULL,
  `password` varchar(100) NOT NULL,
  `author_id` varchar(20) DEFAULT NULL,
  `login_id` varchar(30) DEFAULT NULL,
  `profile_photo` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `author_user_unique` (`author_id`, `user_id`)
);
```

### 3. `milk_records`
Stores daily milk collection logs.
```sql
CREATE TABLE `milk_records` (
  `id` int NOT NULL AUTO_INCREMENT,
  `author_id` varchar(255) DEFAULT NULL,
  `user_id` varchar(50) DEFAULT NULL,
  `user_name` varchar(100) DEFAULT NULL,
  `date` date DEFAULT NULL,
  `shift` varchar(10) DEFAULT NULL,
  `quantity` decimal(10,2) DEFAULT NULL,
  `fat` decimal(5,2) DEFAULT NULL,
  `clr` float DEFAULT NULL,
  `snf` decimal(5,2) DEFAULT NULL,
  `per_litre` decimal(10,2) DEFAULT NULL,
  `total_amount` decimal(10,2) DEFAULT NULL,
  PRIMARY KEY (`id`)
);
```

### 4. `feed_details`
Tracks supplier purchases of cattle feed.
```sql
CREATE TABLE `feed_details` (
  `id` int NOT NULL AUTO_INCREMENT,
  `user_id` varchar(50) DEFAULT NULL,
  `date` date DEFAULT NULL,
  `feed_type` varchar(100) DEFAULT NULL,
  `quantity` decimal(10,2) DEFAULT NULL,
  `amount` decimal(10,2) DEFAULT NULL,
  PRIMARY KEY (`id`)
);
```

---

## ⚙️ Setup and Installation

### 1. Database Setup & Backup
1. Make sure you have **MySQL Server** installed and running.
2. Create a database named `milk_hub`.
3. > [!IMPORTANT]
   > **Database Backup:** Before running migrations or scripts, always take a full MySQL backup:
   > ```bash
   > mysqldump -u root -p milk_hub > milk_hub_backup.sql
   > ```
4. Run consolidated schema migrations:
   ```bash
   python backend/migrate_db.py
   ```

### 2. Environment Variables & Security Keys
Copy `.env.example` to `.env` in the project root or `backend/.env`.

- **DB_PASSWORD** (Required in production, no default fallback):
  Database password for MySQL. When running outside of debug mode (`FLASK_DEBUG=False`), the application will raise a `RuntimeError("DB_PASSWORD environment variable must be set")` if this variable is unset.
- **SECRET_KEY** (Required in production, minimum 32 bytes):
  ```bash
  python -c "import secrets; print(secrets.token_hex(32))"
  ```
- **AADHAAR_ENC_KEY** (AES Fernet 32-byte key for Aadhaar encryption at rest):
  ```bash
  python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
  ```
  *(Note: Cryptography wheel packages install cleanly on Python 3.12, 3.13, and 3.14. If encountering native build issues on custom platforms, use a Python 3.12 or 3.13 virtual environment).*

### 3. Backend Setup
1. (Optional but recommended) Create and activate a Python virtual environment:
   ```bash
   python -m venv .venv
   # On Windows:
   .venv\Scripts\activate
   # On Linux/macOS:
   source .venv/bin/activate
   ```
2. Install dependencies:
   ```bash
   pip install -r backend/requirements.txt
   ```
3. Run the backend Flask server:
   ```bash
   python backend/app.py
   ```

### 4. Frontend Setup
1. The frontend utilizes standard HTML5, CSS3, and Vanilla JavaScript.
2. Serve via a local web server (e.g., Live Server in VS Code, Python's `python -m http.server 8080` in the `frontend` directory).

---

## 🔒 Security Architecture & Hardening Guide

### 1. Password Hashing & Lazy Upgrades
- All new and updated passwords are automatically hashed with `werkzeug.security.generate_password_hash` (`scrypt`/`pbkdf2`).
- Legacy plain-text passwords stored prior to the security hardening pass are lazily upgraded upon the user's or author's next successful login without downtime or forced resets.
- Passwords can never be viewed or retrieved via API responses or admin screens. An administrative "Reset Password" action generates a one-time temporary password.

### 2. Sensitive Data Masking & Aadhaar Encryption
- Aadhaar numbers and bank account numbers are masked by default across all farmer-facing endpoints and admin supplier lists (`••••••••1234`).
- Aadhaar numbers are encrypted at rest using AES-128-CBC + HMAC (Fernet) via `AADHAAR_ENC_KEY`.
- Admin-authenticated KYC reveals (`POST /api/admin/farmers/<id>/reveal-kyc`) require re-authenticating the admin's password and log all access to `kyc_reveal_log`.
- To migrate legacy unencrypted Aadhaar rows in your database:
  ```bash
  # 1. Preview changes (Dry Run):
  python scripts/migrate_aadhaar.py

  # 2. Encrypt records and populate last 4 digits:
  python scripts/migrate_aadhaar.py --apply

  # 3. Nullify legacy plaintext column (run only after verifying backup):
  python scripts/migrate_aadhaar.py --null-legacy
  ```

### 3. Session & Cookie Security
- Enforces HTTP-only session cookies with `SameSite=Lax` and 8-hour session lifetime.
- Simple CSRF protection validates the HTTP `Origin` header on state-modifying requests (`POST`, `PUT`, `DELETE`).
- **Cross-Domain Hosting Notice:** In decoupled production architectures where the frontend (e.g., Vercel, Netlify) and API (e.g., Render, Railway) reside on different domains, configure:
  - `SESSION_COOKIE_SECURE=True`
  - In `app.py`: `SESSION_COOKIE_SAMESITE="None"`

### 4. Rate Limiting & Denial of Service Protection
- Login routes (`/login`, `/user_login`, `/author_login`) are limited to **5 attempts per minute** and **30 per hour** per IP, plus a 15-minute lockout after 5 consecutive failed attempts per phone number.
- KYC reveal and password changes are rate-limited to **5 requests per minute**.
- Responses return HTTP 429 with `Retry-After` headers.
- **Multi-Process Server Notice:** In-memory storage is enabled for development. In production with multiple worker processes (Gunicorn/uWSGI), set `RATELIMIT_STORAGE_URI=redis://localhost:6379/0` to share rate-limiting state across processes.

### 5. File Upload Controls
- Extensions are whitelisted (`.jpg`, `.jpeg`, `.png`, `.webp` for photos; `.xlsx`, `.xls` for spreadsheets). Macro-enabled `.xlsm` files and executable scripts (`.php`, `.sh`, `.exe`) are strictly rejected.
- Uploaded files are renamed using cryptographically secure UUIDs (`uuid.uuid4().hex`).
- File size caps are strictly enforced: **5 MB** for images and **10 MB** for spreadsheets. Image integrity is validated via Pillow verification.
