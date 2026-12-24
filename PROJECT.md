# Project: Member Account & Payout Module (Milk Hub ERP)

## Architecture
Milk Hub ERP is a two-tier application:
- **Backend**: Python Flask (`backend/app.py`) with direct MySQL persistence via `mysql.connector`. Schema definitions in `backend/schema.sql` and `backend/migrate_db.py`.
- **Frontend**: Vanilla HTML5, CSS3, JavaScript SPA (`frontend/author.html`, `frontend/script.js`, `frontend/style.css`).
- **Operational Center Target**: `#authorPassbookSection` in `frontend/author.html`, linked via sidebar navigation "Member Account & Payout".
- **Testing**: `pytest` and Playwright suites under `tests/` executed via `.venv\Scripts\python.exe -m pytest`.

## Feature Inventory
| # | Feature | Description | Milestone | Source |
|---|---------|-------------|-----------|--------|
| F1 | 5 Summary KPI Cards | Center-wide cards: Milk Credits (+), Feed Deductions (−), Open Advances (−), Total Payable (= sum(Milk Credits - Feed Deductions - Recovered Advances)), Paid/Not Paid Ratio. | M1, M2 | R1.1 |
| F2 | Primary Action Center | Two primary action buttons: [Make Payment] and [Advance Cash Request] prominent in the Operational Center. | M2 | R1.2 |
| F3 | Recent Activity Stream | Chronological ledger of payouts and advances with status badges (Settled vs Pending), dates, member names, and reference numbers. | M1, M2 | R1.3 |
| F4 | 4-State Settlement Lifecycle | Status tracking: No dues (Grey, balance=0), Not paid (Amber, balance>0), Processing, Paid (Green, balance<=0). Status reverts to Not paid if transfer fails. | M1, M2 | R2.1 |
| F5 | Member List Status Badges | Color-coded badges in member directory tables (Paid: Green, Not paid: Amber, No dues: Grey). | M2 | R2.2 |
| F6 | Bill Breakdown Payment Status Row | Dedicated Payment Status row positioned immediately below the final payable amount in settlement views. | M2 | R2.3 |
| F7 | Status Synchronization | Immediate transition of member status to Paid and instant overview counters update upon successful payment. | M1, M2, M3 | R2.4 |
| F8 | Dynamic Member Search | Member search in Payment and Advance modals filtering by Name, Member ID, or Phone, displaying net payable and status tags. | M3 | R3.2, R4.1 |
| F9 | Itemized Bill Reconciliation | Opening Balance + Total Milk Amount - Feed Deduction - Advance Cash Recovered = Final Amount to Pay. | M1, M3 | R3.3 |
| F10 | Safety Lockout Guard | Locking Continue button when closing balance <= 0 displaying: "Member has no dues or owes money to the center. Payout cannot be disbursed." | M1, M3 | R3.3 |
| F11 | 12-Bank Net Banking Grid | Debit bank selection grid (SBI, PNB, BOB, Canara Bank, Indian Bank, IOB, HDFC Bank, ICICI Bank, Axis Bank, Kotak Mahindra Bank, Union Bank of India, TMB). | M3 | R3.4 |
| F12 | Transfer Modal & Reference Generation | "Taking you to your bank..." transition modal and success screen with generated reference number PAY-YYYYMMDD-XXXX. | M1, M3 | R3.5 |
| F13 | Advance Ceiling Dynamic Calculation | Eligible Advance Ceiling = (Milk Value Last 15 Days * Center Cap % / 100) - Advance Already Taken. | M1, M3 | R4.2 |
| F14 | Advance Real-Time Validation | Blank/0 error, exceeding ceiling red highlight error, and locking input when open advances >= cap. | M3 | R4.3 |
| F15 | Funding Bank Selection | Funding bank account selection for advance disbursal. | M3 | R4.4 |
| F16 | Advance Ledger DEBIT & Status Integration | Storing active advances with status = 'OPEN', settling to 'CLEARED' on billing settlement, and recording as DEBIT in member ledger. | M1, M3 | R4.5 |
| F17 | Automated Verification Suite | Unit, integration, and E2E automated test suite verifying KPI math, limit enforcement, safety lockout, reference generation, and status transitions. | M-E2E, M-FINAL | R5 |

## Milestones
| # | Name | Scope | Dependencies | Status |
|---|------|-------|-------------|--------|
| M1 | Backend Financial Core & API Contracts | Center-wide KPI aggregation, advance ceiling calculation, atomic payout execution (clearing advances, transitioning milk records, generating PAY-YYYYMMDD-XXXX), backend safety lockout guard, and activity stream API. | none | IN_PROGRESS (e9f13bdd-942e-4ae9-9bdd-3954858d8e5f) |
| M2 | UI Operational Center, KPI Cards & Status Badges | Operational Center layout in `#authorPassbookSection` with 5 KPI Cards, Primary Action Center, Recent Activity Stream, 4-state badges, bill breakdown payment status row, and status sync. | M1 | PLANNED |
| M3 | Disbursement & Advance Modal Workflows | 5-step Make Payment modal with search, bill reconciliation, safety lockout guard, 12-bank grid, transition modal, and reference screen. 4-step Advance modal with dynamic ceiling calculation, real-time validations, and funding bank selection. | M1, M2 | PLANNED |
| M-E2E | E2E Testing Track | Independent opaque-box test infrastructure and comprehensive test suite across Tiers 1-4 covering all features. Generates `TEST_INFRA.md` and `TEST_READY.md`. | none | IN_PROGRESS (38b6a4a3-8742-4b66-a105-1ae4f9d2ab06) |
| M-FINAL | Final Verification & Adversarial Hardening | Phase 1: 100% E2E test pass across Tiers 1-4. Phase 2: Tier 5 Adversarial Coverage Hardening with Challengers and Reviewers. Forensic Integrity Audit. | M1, M2, M3, M-E2E | PLANNED |

## Interface Contracts

### Backend API: `GET /api/admin/center_financial_overview`
- **Query Params**: `author_id` (session/auth), optional `start_date`, `end_date` (defaulting to current active billing cycle).
- **Response**:
  ```json
  {
    "status": "success",
    "cycle": { "start_date": "YYYY-MM-DD", "end_date": "YYYY-MM-DD" },
    "kpi": {
      "milk_credits": 142500.50,
      "feed_deductions": 28400.00,
      "open_advances": 15000.00,
      "recovered_advances": 5000.00,
      "total_payable": 109100.50,
      "paid_members_count": 12,
      "unpaid_members_count": 18,
      "total_members_count": 30,
      "paid_ratio_display": "12 / 18 Paid"
    }
  }
  ```

### Backend API: `POST /api/admin/execute_payout`
- **Request Body**:
  ```json
  {
    "user_id": "MEM101",
    "amount": 4500.00,
    "payment_mode": "NET_BANKING",
    "bank_name": "State Bank of India",
    "notes": "Billing cycle settlement"
  }
  ```
- **Response**:
  ```json
  {
    "status": "success",
    "reference_no": "PAY-20261105-8942",
    "amount": 4500.00,
    "member_status": "Paid",
    "cleared_advances_count": 1,
    "message": "Payout successfully disbursed and recorded"
  }
  ```

### Backend API: `GET /api/admin/member_advance_details/<user_id>`
- **Response**:
  ```json
  {
    "status": "success",
    "user_id": "MEM101",
    "user_name": "Ramesh Kumar",
    "phone": "9876543210",
    "earnings_15d": 12000.00,
    "cap_percent": 50.0,
    "gross_cap": 6000.00,
    "open_advance": 2000.00,
    "eligible_ceiling": 4000.00,
    "is_locked": false,
    "closing_balance": 4500.00
  }
  ```

### Backend API: `GET /api/admin/payout_activity`
- **Response**:
  ```json
  {
    "status": "success",
    "activities": [
      {
        "type": "PAYOUT",
        "reference_no": "PAY-20261105-1234",
        "user_id": "MEM101",
        "user_name": "Ramesh Kumar",
        "amount": 4500.00,
        "date": "2026-11-05",
        "status": "Settled"
      }
    ]
  }
  ```

## Code Layout
- Backend routes and business logic: `backend/app.py`
- Database schema and migrations: `backend/schema.sql`, `backend/migrate_db.py`
- Operational Center UI & Modals: `frontend/author.html`
- Frontend logic, state sync & event handlers: `frontend/script.js`
- Custom styling for cards, badges, 12-bank grid, and modals: `frontend/style.css`
- Automated test suites: `tests/test_payout_kpi.py`, `tests/test_payout_workflow.py`, `tests/test_advance_limit_enforcement.py`, `tests/e2e/test_member_account_payout_e2e.py`
