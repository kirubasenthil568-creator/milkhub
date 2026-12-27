#!/usr/bin/env bash
# Encrypted automated MySQL backup script for Milk Hub ERP.
# Required env vars: DB_HOST, DB_USER, DB_PASSWORD, DB_NAME, BACKUP_PASSPHRASE
# Optional env vars: DB_PORT (3306), BACKUP_DIR (./backups), RETENTION_DAYS (30)

set -euo pipefail

DB_HOST="${DB_HOST:?DB_HOST is required}"
DB_PORT="${DB_PORT:-3306}"
DB_USER="${DB_USER:?DB_USER is required}"
DB_PASSWORD="${DB_PASSWORD:?DB_PASSWORD is required}"
DB_NAME="${DB_NAME:?DB_NAME is required}"
BACKUP_PASSPHRASE="${BACKUP_PASSPHRASE:?BACKUP_PASSPHRASE is required}"
BACKUP_DIR="${BACKUP_DIR:-./backups}"
RETENTION_DAYS="${RETENTION_DAYS:-30}"

mkdir -p "${BACKUP_DIR}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT_FILE="${BACKUP_DIR}/${DB_NAME}_${TIMESTAMP}.sql.gz.enc"

# Dump without exposing password on argv using MYSQL_PWD
MYSQL_PWD="${DB_PASSWORD}" mysqldump \
  --host="${DB_HOST}" \
  --port="${DB_PORT}" \
  --user="${DB_USER}" \
  --single-transaction \
  --routines \
  --triggers \
  "${DB_NAME}" \
  | gzip -9 \
  | openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -salt \
      -pass env:BACKUP_PASSPHRASE \
      -out "${OUT_FILE}"

chmod 600 "${OUT_FILE}"
echo "[BACKUP OK] Wrote ${OUT_FILE}"

# Prune backups older than RETENTION_DAYS
find "${BACKUP_DIR}" -name "${DB_NAME}_*.sql.gz.enc" -type f -mtime "+${RETENTION_DAYS}" -delete
echo "[RETENTION OK] Removed backups older than ${RETENTION_DAYS} days"
