# Milk Hub ERP — DPDP Act 2023 & Production Security Runbook

This runbook covers the operational and compliance actions that cannot be automated purely in code.

## 1. Purge `mysql_data/` from Git History & Rotate Secrets (F-01)

`mysql_data/` has already been untracked from the Git index (`git rm -r --cached mysql_data`). Commit that change first, then coordinate with your team before rewriting history on `https://github.com/nexafotech/milkhub.git`:

```bash
# 1. Install git-filter-repo (once)
pip install git-filter-repo

# 2. Rewrite history to remove mysql_data/ from all past commits
git filter-repo --path mysql_data --invert-paths

# 3. Force-push rewritten history (re-add origin if filter-repo removes it)
git remote add origin https://github.com/nexafotech/milkhub.git
git push --force --all
git push --force --tags
```

**Rotate all credentials immediately after purging:**
- MySQL TLS keys (`ca-key.pem`, `server-key.pem`, `client-key.pem`, `private_key.pem`)
- `DB_ROOT_PASSWORD` and `DB_PASSWORD`
- `SECRET_KEY` (`python -c "import secrets; print(secrets.token_hex(32))"`)
- `AADHAAR_ENC_KEY` (re-encrypt stored `aadhar_enc` values before retiring the old key)
- Any Twilio / Gemini API keys stored in `.env`

---

## 2. Production Environment Checklist

- Set `FLASK_DEBUG=False`
- Set `SESSION_COOKIE_SECURE=True` (behind HTTPS/TLS termination)
- Set `CORS_ORIGINS` to your exact production domain(s) only
- Set `RATELIMIT_STORAGE_URI=redis://<host>:6379/0` (required for multi-worker Gunicorn)
- Set strong, unique values for `SECRET_KEY`, `AADHAAR_ENC_KEY`, `DB_PASSWORD`, and `DB_ROOT_PASSWORD`
- Ensure `mysql` is never exposed publicly (bound to `127.0.0.1:3306` in `docker-compose.yml`)
- Schedule `scripts/backup_mysql.sh` daily via cron/systemd and copy encrypted backups off-host; test restore monthly.

---

## 3. India DPDP Act 2023 Compliance Checklist

1. **Privacy Notice & Consent:**
   - Show a clear notice at farmer and dairy-admin onboarding specifying what data is collected (name, phone, Aadhaar, bank/IFSC, milk/feed records) and why (procurement, payments, statutory accounting).
   - Store consent timestamp and notice version per user.
2. **Data Access & Portability:**
   - Provide farmers a downloadable copy of their profile and ledger (existing passbook/statement PDF export can be extended to include profile metadata).
3. **Correction & Erasure:**
   - Provide a request workflow to correct inaccurate KYC/profile data.
   - On account deletion/erasure requests, anonymize PII (name, phone, email, Aadhaar, bank details, photo) while retaining anonymized financial ledger entries required under Indian tax/accounting law.
4. **Retention Schedule:**
   - Active farmer KYC: duration of active membership.
   - Inactive/deleted KYC: purge or anonymize within 90 days of request (unless legally required).
   - Financial/payout/GST records: retain per statutory accounting requirements (typically 8 years).
   - Security audit logs (`SECURITY_AUDIT`, `kyc_reveal_log`): retain 12–24 months.
5. **Breach Notification SOP:**
   - Triage suspected breach immediately: revoke affected sessions/keys, preserve logs, assess affected records.
   - Notify CERT-In (within 6 hours for reportable cyber incidents), the Data Protection Board of India, and affected Data Principals per DPDP Act rules.
   - Record root cause, remediation, and preventive actions.
