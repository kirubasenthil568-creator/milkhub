#!/usr/bin/env bash
# Decrypt and restore a Milk Hub encrypted MySQL backup (.sql.gz.enc)
# into either the PRIMARY or SECONDARY (DR) MySQL database.
#
# Usage:
#   BACKUP_FILE=./backups/milk_hub_20261227T020000Z.sql.gz.enc \
#   TARGET_DB_HOST=... TARGET_DB_USER=... TARGET_DB_PASSWORD=... TARGET_DB_NAME=milk_hub \
#   BACKUP_PASSPHRASE=... \
#   CONFIRM_RESTORE=YES \
#   ./scripts/restore_mysql.sh

set -euo pipefail

BACKUP_FILE="${BACKUP_FILE:?BACKUP_FILE path is required}"
TARGET_DB_HOST="${TARGET_DB_HOST:?TARGET_DB_HOST is required}"
TARGET_DB_PORT="${TARGET_DB_PORT:-3306}"
TARGET_DB_USER="${TARGET_DB_USER:?TARGET_DB_USER is required}"
TARGET_DB_PASSWORD="${TARGET_DB_PASSWORD:?TARGET_DB_PASSWORD is required}"
TARGET_DB_NAME="${TARGET_DB_NAME:?TARGET_DB_NAME is required}"
BACKUP_PASSPHRASE="${BACKUP_PASSPHRASE:?BACKUP_PASSPHRASE is required}"

if [[ "${CONFIRM_RESTORE:-}" != "YES" ]]; then
  echo "ABORTED: Set CONFIRM_RESTORE=YES to confirm restoring into ${TARGET_DB_HOST}/${TARGET_DB_NAME}."
  exit 1
fi

if [[ ! -f "${BACKUP_FILE}" ]]; then
  echo "ERROR: Backup file not found: ${BACKUP_FILE}"
  exit 1
fi

echo "[RESTORE] Decrypting and restoring ${BACKUP_FILE} -> ${TARGET_DB_HOST}:${TARGET_DB_PORT}/${TARGET_DB_NAME} ..."

openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 \
  -pass env:BACKUP_PASSPHRASE \
  -in "${BACKUP_FILE}" \
  | gunzip \
  | MYSQL_PWD="${TARGET_DB_PASSWORD}" mysql \
      --host="${TARGET_DB_HOST}" \
      --port="${TARGET_DB_PORT}" \
      --user="${TARGET_DB_USER}" \
      "${TARGET_DB_NAME}"

echo "[RESTORE OK] Completed restore into ${TARGET_DB_HOST}/${TARGET_DB_NAME}"
