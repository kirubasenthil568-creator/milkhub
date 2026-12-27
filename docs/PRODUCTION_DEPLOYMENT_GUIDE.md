# Milk Hub — Production Deployment Guide (Zoho & Primary/Secondary MySQL)

**Product:** Milk Hub – Smart Dairy Collection & Payment System  
**Operator:** Nexafo Tech Private Limited

---

## 1. Existing Project Structure

```text
milk hub/
├── backend/
│   ├── app.py                # Monolithic Flask API & static file server (~12k lines, ~110 routes)
│   ├── db_pool.py            # [NEW] Primary MySQL connection pool & Secondary DR health check
│   ├── wsgi.py               # [NEW] Production WSGI entrypoint (Gunicorn/Waitress/AppSail)
│   ├── models.py             # SQLAlchemy schema reference
│   ├── migrate_db.py         # Consolidated DB migration script
│   ├── schema.sql            # Base MySQL schema
│   ├── reports.py            # Report generation helpers
│   ├── requirements.txt      # Pinned Python dependencies (incl. redis, regex, gunicorn)
│   ├── amcu_simulator.py     # AMCU simulator
│   ├── utils/
│   │   ├── excel_parser.py
│   │   └── notifier.py       # Twilio SMS/WhatsApp notifier
│   └── static/               # Templates & uploads/profiles/
├── frontend/
│   ├── index.html            # Login landing page
│   ├── author.html           # Author/Admin dashboard
│   ├── user.html             # Farmer portal
│   ├── author_signup.html    # Author registration
│   ├── script.js             # Main frontend app logic
│   ├── script.src.js         # Alternate frontend source
│   ├── ui-shell.js           # App shell / PWA helper
│   ├── sw.js                 # Safe static-only Service Worker
│   └── style.css / theme.css
├── scripts/
│   ├── backup_mysql.sh       # Encrypted mysqldump + gzip + retention pruning
│   └── restore_mysql.sh      # [NEW] Guarded decrypt + restore script
├── docs/
│   ├── DPDP_AND_SECURITY_RUNBOOK.md
│   └── PRODUCTION_DEPLOYMENT_GUIDE.md
├── Dockerfile                # Python 3.11-slim, non-root appuser, Gunicorn wsgi:app
├── docker-compose.yml        # MySQL 8.0 + Redis 7 + App stack
├── Procfile                  # WSGI launch command
└── .env.example              # Production environment template (no secrets)
```

---

## 2. Files Created / Modified & Why

| File | Action | Reason |
|---|---|---|
| `backend/db_pool.py` | **Created** | Adds `MySQLConnectionPool` for the Primary DB and a non-destructive read-only health check for the Secondary DR DB (never auto-fails-over writes). |
| `backend/wsgi.py` | **Created** | Clean WSGI entrypoint (`wsgi:app`) compatible with Gunicorn, Waitress, Docker, and Zoho Catalyst AppSail. |
| `backend/app.py` | **Modified** | Routes all `get_db()` calls through `db_pool.get_primary_connection()`, adds `secondary_database` status to `/health`, and enforces security/DPDP hardening. |
| `frontend/script.js` | **Modified** | Removed hardcoded `https://milkhub-api.onrender.com` fallback; uses `window.MILK_HUB_API_URL` or `window.location.origin`. |
| `frontend/script.src.js` | **Modified** | Replaced hardcoded `http://127.0.0.1:5000` with environment-aware origin detection. |
| `frontend/ui-shell.js` | **Modified** | Non-localhost production origins now resolve to `window.location.origin` instead of `http://127.0.0.1:5000`. |
| `Dockerfile` & `Procfile` | **Modified** | Starts `gunicorn --chdir backend wsgi:app` as non-root `appuser`. |
| `.env.example` | **Modified** | Added Primary pool (`DB_POOL_*`), Secondary DR (`SECONDARY_DB_*`), Redis, TLS CA, and backup variables without real secrets. |
| `scripts/restore_mysql.sh` | **Created** | Paired guarded restore script for encrypted `.sql.gz.enc` backups. |

---

## 3. Zoho Hosting Compatibility Analysis

> **Important:** "Zoho hosting" can refer to different Zoho services. Do **not** assume all Zoho products can run Flask:
> - **Zoho Catalyst AppSail (Recommended on Zoho):** Supports custom Python/Docker web apps (WSGI/Gunicorn), custom startup commands, environment variables, and outbound MySQL connectivity.
> - **Zoho Sites / Zoho Creator / Zoho Mail Hosting:** Do **NOT** host arbitrary Python Flask + Gunicorn backends.

**If using Zoho Catalyst AppSail:**
1. **Runtime:** Use the Docker runtime with the existing [Dockerfile](file:///c:/Users/kirub/OneDrive/Desktop/milk%20hub/Dockerfile) (uses **Python 3.11-slim**, matching tested pinned packages in `backend/requirements.txt`).
   - *Note:* Your local Windows dev machine has Python 3.14.2, but Docker/Linux production should stay on **Python 3.11** (or 3.12) until all C-extension wheels (`mysql-connector-python`, `pandas`, `Pillow`, `cryptography`) are verified on 3.14 in Linux.
2. **Startup command:** `gunicorn --chdir backend wsgi:app --bind 0.0.0.0:${PORT} --workers 3 --threads 2 --timeout 120`
3. **Static files & API routing:** `backend/app.py` serves `frontend/` directly on `/` and `/<path:filename>`, so unified hosting works with zero extra proxy setup. If hosting `frontend/` separately on a CDN/static host, set `window.MILK_HUB_API_URL = "https://<your-api-domain>"` in the HTML `<head>` **and** add that frontend domain to `CORS_ORIGINS`.
4. **Uploads:** `backend/static/uploads/profiles/` is ephemeral inside stateless containers. Mount a persistent volume or migrate profile photos to object storage (e.g., Zoho Catalyst Stratus / S3-compatible storage) before scaling beyond 1 instance.
5. **Database network connectivity:** Ensure your Primary & Secondary MySQL servers allow inbound TLS connections on port `3306` from the Zoho outbound IP/VPC only — never `0.0.0.0/0`.

---

## 4. Primary & Secondary MySQL Strategy

- **Primary MySQL:** Handles all `INSERT`, `UPDATE`, `DELETE`, `SELECT` operations via `milkhub_primary_pool` (`DB_POOL_SIZE=10`).
- **Secondary MySQL (Backup / Disaster Recovery):**
  - Strictly passive/standby (or read-only replica if your MySQL provider supports async binlog replication).
  - **Do NOT enable automatic write failover** — split-brain writes will corrupt balances, payouts, and advances.
  - `/health` checks the Secondary DB non-destructively and returns `"secondary_database": "connected" | "unavailable" | "not_configured"`. Primary outages return HTTP `503`; secondary outages keep live traffic up (`200`) while alerting ops.
- **Backup & Restore:**
  - **Daily encrypted backup (Primary):**
    ```bash
    DB_HOST=<primary> DB_USER=<user> DB_PASSWORD=<pass> DB_NAME=milk_hub \
    BACKUP_PASSPHRASE=<passphrase> ./scripts/backup_mysql.sh
    ```
  - **Restore to Secondary DR (or Primary during recovery):**
    ```bash
    BACKUP_FILE=./backups/milk_hub_YYYYMMDDTHHMMSSZ.sql.gz.enc \
    TARGET_DB_HOST=<secondary_or_primary> TARGET_DB_USER=<user> TARGET_DB_PASSWORD=<pass> \
    TARGET_DB_NAME=milk_hub BACKUP_PASSPHRASE=<passphrase> CONFIRM_RESTORE=YES \
    ./scripts/restore_mysql.sh
    ```
  - **Manual Failover Procedure:** Stop app writes → verify last replicated/restored timestamp on Secondary → confirm zero conflicting writes → update `DB_HOST` (and `DATABASE_URL`) to point to promoted Secondary → restart app → run smoke tests.

---

## 5. API Testing Instructions (Post-Deployment)

Replace `<API_URL>` with your deployed HTTPS URL (use test accounts, never real farmer data):

```bash
# 1. Health check (expect HTTP 200, database: connected)
curl -sS https://<API_URL>/health

# 2. Verify unauthenticated access is blocked (expect HTTP 401)
curl -sS -o /dev/null -w "%{http_code}\n" -X POST https://<API_URL>/weekly_report \
  -H "Content-Type: application/json" \
  -H "X-Requested-With: XMLHttpRequest" \
  -d '{"user_id":"TEST","from_date":"2026-01-01","to_date":"2026-01-07"}'

# 3. Verify login & session cookie flags (expect HttpOnly; Secure; SameSite=Lax)
curl -i -X POST https://<API_URL>/login \
  -H "Content-Type: application/json" \
  -H "X-Requested-With: XMLHttpRequest" \
  -d '{"credential":"<TEST_PHONE>","password":"<TEST_PASSWORD>"}'
```

---

## 6. Complete Production Testing Checklist

- [ ] Primary MySQL connectivity & pool active (`/health` → `database: connected`)
- [ ] Secondary MySQL DR connectivity verified (`/health` → `secondary_database: connected`)
- [ ] Primary DB failure handling verified (returns HTTP `503` without leaking credentials/stack traces)
- [ ] User authentication (farmer & author login, logout, session expiration, brute-force `429`)
- [ ] Farmer registration (`POST /add_user` with password policy & Aadhaar encryption)
- [ ] AM / PM milk collection entries (manual & AMCU)
- [ ] Fat, SNF, CLR, water & milk rate calculations
- [ ] Feed management (add type, issue feed, stock updates)
- [ ] Farmer-wise, weekly, and date-range reports
- [ ] Excel upload & template download (`.xlsx` allowed, `.xlsm` rejected)
- [ ] Author dashboard & member management
- [ ] Bank/payment info masking + reveal KYC audit log
- [ ] Payout execution (rejects overpayment > closing balance & concurrent double-payout)
- [ ] Machine / analyzer management module (safe regex validation)
- [ ] Automated encrypted backup script tested (`scripts/backup_mysql.sh`)
- [ ] Full restore tested onto Secondary DB (`scripts/restore_mysql.sh`)
- [ ] Frontend → backend integration verified over HTTPS with `SESSION_COOKIE_SECURE=True`
- [ ] `mysql_data/` purged from Git history and all keys/passwords rotated
