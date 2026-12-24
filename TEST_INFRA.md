# Test Infrastructure Specification: Member Account & Payout Module

## 1. Test Philosophy
The test infrastructure for the Member Account & Payout module adheres to an **opaque-box, requirement-driven testing philosophy** derived directly from `ORIGINAL_REQUEST.md` and `PROJECT.md`.
- **Requirement-Driven Grounding**: Every test case traces to an authoritative requirement (R1 through R5) and feature specification (F1 through F17).
- **Opaque-Box Independence**: Tests exercise observable inputs, mathematical outcomes, API request/response contracts, validation errors, and state lifecycle transitions without coupling to fragile internal implementation details.
- **Mathematical Exactness**: Financial reconciliations (Milk Credits, Feed Deductions, Open Advances, Total Payable, and Advance Ceilings) are asserted with zero-loss precision (`Decimal` scale 2).
- **Adversarial & Boundary Verification**: Rigorous stress-testing of zero values, negative balances, credit overdraft limits, boundary shifts, bank grid validations, and status reversions.

---

## 2. Feature Inventory (F1 to F17)
The module features are inventoried below with traceability to requirements and milestone scopes:

| Feature ID | Feature Name | Requirement Trace | Description | Primary Target |
|:---|:---|:---|:---|:---|
| **F1** | 5 Summary KPI Cards | R1.1 | Milk Credits (+), Feed Deductions (−), Open Advances (−), Total Payable (=), Paid / Not Paid Ratio | Backend & UI Overview |
| **F2** | Primary Action Center | R1.2 | [Make Payment] and [Advance Cash Request] primary action triggers | Operational Center UI |
| **F3** | Recent Activity Stream | R1.3 | Chronological stream of payouts & advances with status, date, member, ref ID | API & UI Stream |
| **F4** | 4-State Settlement Lifecycle | R2.1 | Strict financial states: No dues (Grey), Not paid (Amber), Processing, Paid (Green) | State Machine & DB |
| **F5** | Member List Status Badges | R2.2 | Color-coded status badges on member directory rows and cards | UI Directory |
| **F6** | Bill Breakdown Payment Status Row | R2.3 | Dedicated Payment Status row positioned immediately below Final Amount | Settlement Screen |
| **F7** | Status Synchronization | R2.4 | Instant status flip to Paid and atomic overview counter sync on settlement | Event Bus / UI State |
| **F8** | Dynamic Member Search | R3.2, R4.1 | Multi-field search across Name, Member ID, and Phone with status tags | Payment & Advance Modals |
| **F9** | Itemized Bill Reconciliation | R3.3 | Opening Balance + Gross Milk - Feed - Advance Recovered = Final Amount | Financial Engine |
| **F10** | Safety Lockout Guard | R3.3 | Locking Continue button when closing balance <= 0 with explicit lockout notice | Modal & Backend API |
| **F11** | 12-Bank Net Banking Grid | R3.4 | Debit bank selection grid of 12 supported Indian commercial banks | Payment Modal Step 4 |
| **F12** | Transfer Modal & Reference Gen | R3.5 | "Taking you to your bank..." transition and reference code `PAY-YYYYMMDD-XXXX` | Modal Step 5 & API |
| **F13** | Advance Ceiling Dynamic Calc | R4.2 | Ceiling = (Milk Value Last 15 Days * Center Cap % / 100) - Advance Already Taken | Financial Engine |
| **F14** | Advance Real-Time Validation | R4.3 | Blank/0 error, exceeding ceiling error, input locking on exhausted credit | Advance Modal |
| **F15** | Funding Bank Selection | R4.4 | Selection of center disbursement funding bank account | Advance Modal |
| **F16** | Advance Ledger DEBIT & Status | R4.5 | Active status 'OPEN', cleared on settlement, ledger DEBIT recording | Ledger & Database |
| **F17** | Automated Verification Suite | R5 | Automated unit, integration, and end-to-end verification suite | Test Framework |

---

## 3. 4-Tier Test Architecture

```
+-------------------------------------------------------------------------+
|                  TIER 4: Real-World Application Scenarios               |
|      Multi-step user journeys, full billing cycle closures, audits      |
+-------------------------------------------------------------------------+
                                    ▲
+-------------------------------------------------------------------------+
|              TIER 3: Cross-Feature Combinations (Pairwise)              |
|   Advance disbursal -> Milk collection -> Feed sale -> Payout recovery   |
+-------------------------------------------------------------------------+
                                    ▲
+-------------------------------------------------------------------------+
|                  TIER 2: Boundary & Corner Cases (>=5 per feature)      |
|    Zero dues, negative balance, overdraft attempt, leap day, high volume |
+-------------------------------------------------------------------------+
                                    ▲
+-------------------------------------------------------------------------+
|                  TIER 1: Feature Coverage (>=5 per feature)             |
|       Nominal happy path verification for each of F1 through F17        |
+-------------------------------------------------------------------------+
```

### 3.1 Tier 1: Feature Coverage (>=5 Tests Per Feature)
Focuses on baseline functionality and contract adherence:
- **F1 (KPIs)**:
  1. Morning collection aggregation to Milk Credits
  2. Evening collection aggregation to Milk Credits
  3. Multiple feed bags sum to Feed Deductions
  4. Only `OPEN` advances count in Open Advances KPI
  5. Paid / Not Paid ratio correctly parses settled vs pending dues members
- **F2 (Action Center)**:
  1. Make Payment action initiation
  2. Advance Request action initiation
  3. Action modal launch states
  4. Permission validation for admin role
  5. Center context preservation
- **F3 (Activity Stream)**:
  1. Payout transaction entry serialization
  2. Advance disbursal entry serialization
  3. Date descending ordering
  4. Status indicator mapping (Settled vs Pending)
  5. Pagination / limit bounds check
- **F4 (Settlement Lifecycle)**:
  1. Balance = 0 with no milk -> No dues (Grey)
  2. Balance > 0 without payout -> Not paid (Amber)
  3. Bank transfer initiated -> Processing
  4. Bank transfer confirmed and balance <= 0 -> Paid (Green)
  5. Failed bank transfer reversion to Not paid
- **F5 (Member Status Badges)**:
  1. Green badge CSS class for Paid
  2. Amber badge CSS class for Not paid
  3. Grey badge CSS class for No dues
  4. Badge rendering in directory table
  5. Badge tooltip / accessibility aria-label
- **F6 (Bill Breakdown Row)**:
  1. Payment Status row exists below Final Amount
  2. Row displays current member state
  3. Visual distinction from line items
  4. Dynamic re-render on settlement
  5. Currency formatting integrity
- **F7 (Status Sync)**:
  1. Member card updates immediately on settlement
  2. Center Total Payable decrements immediately
  3. Paid count increments immediately
  4. Unpaid count decrements immediately
  5. Recent activity stream refreshes without full page reload
- **F8 (Dynamic Search)**:
  1. Search by exact Member ID
  2. Search by Member Name substring
  3. Search by 10-digit Phone Number
  4. Result card displays net payable
  5. Result card displays current status badge
- **F9 (Itemized Reconciliation)**:
  1. Opening balance carryover credit
  2. Gross milk addition
  3. Feed deduction subtraction
  4. Advance recovery deduction
  5. Reconciled final amount matching mathematical identity
- **F10 (Safety Lockout Guard)**:
  1. Balance = 0 locks Continue button
  2. Negative balance (indebted) locks Continue button
  3. Lockout banner displays exact error text
  4. Backend rejects payout when closing balance <= 0
  5. Positive balance enables Continue button
- **F11 (12-Bank Grid)**:
  1. Presence of all 12 commercial banks
  2. SBI selection
  3. HDFC selection
  4. TMB selection
  5. Rejection of unsupported bank names
- **F12 (Reference Number Generation)**:
  1. Pattern matching `^PAY-\d{8}-[A-Z0-9]{4}$`
  2. Inclusion of current date `YYYYMMDD`
  3. Alphanumeric 4-character suffix
  4. Uniqueness across sequential disbursements
  5. Success screen display of reference number
- **F13 (Advance Ceiling Calculation)**:
  1. 15-day milk revenue accumulation
  2. Center cap percent multiplication (e.g. 50%)
  3. Deduction of unrecovered `OPEN` advances
  4. Zero ceiling when open advances equal gross cap
  5. Expiration of collections older than 15 days
- **F14 (Advance Input Validation)**:
  1. Zero amount error: "Please enter an amount greater than ₹0."
  2. Blank amount error: "Please enter an amount greater than ₹0."
  3. Exceeds ceiling error: "Amount exceeds the maximum limit of ₹X,XXX.00."
  4. Red border / highlight triggering on exceed
  5. Lock input (`is_locked=True`) when open advances >= gross cap
- **F15 (Funding Bank Selection)**:
  1. Primary center bank default selection
  2. Secondary bank account switching
  3. Recording bank reference in advance ledger
  4. Validation of non-empty funding source
  5. Bank details audit trail
- **F16 (Advance Ledger & Status)**:
  1. Insert advance with status 'OPEN'
  2. Recovered initialized to 0.00
  3. Record as DEBIT in member passbook
  4. Does not inflate member milk earnings credit
  5. Auto-transition to 'CLEARED' on billing settlement
- **F17 (Automated Suite Integrity)**:
  1. Unit test execution
  2. Integration test execution
  3. Deterministic output verification
  4. Flake-free execution guarantee
  5. Sub-second performance threshold

### 3.2 Tier 2: Boundary & Corner Cases (>=5 Tests Per Feature)
Evaluates extreme values, edge states, and boundary conditions:
- **T2.1 Zero Values**:
  - Center with 0 registered members -> all KPIs 0, ratio "0 / 0 Paid".
  - Center with members but 0 milk entries -> Total Payable 0.
  - Member requesting ₹0.00 advance -> rejected with required error.
- **T2.2 Indebted / Negative Balance**:
  - Feed deductions exceed milk credits -> closing balance < 0.
  - Safety lockout blocks payout with exact message.
  - Advance ceiling becomes 0 due to debt.
- **T2.3 Exhausted Advance Limit**:
  - Open advance exactly equals gross cap (e.g. ₹5,000 / ₹5,000) -> ceiling = 0, input locked.
  - Open advance exceeds gross cap (e.g. ₹6,000 / ₹5,000 due to milk drop) -> ceiling = 0, input locked.
- **T2.4 Partial & Multi-Advance Recovery**:
  - Member has 3 separate open advances (₹1,000, ₹2,000, ₹3,000).
  - Payout of ₹2,500 recovers first advance fully (CLEARED), second partially (OPEN, recovered=1,500), third untouched (OPEN).
  - FIFO clearance verification.
- **T2.5 High-Volume Center Scale**:
  - Center with 500 members, 15,000 collections, ₹50,00,000 turnover.
  - Sub-cent decimal precision preservation without float drift.

### 3.3 Tier 3: Cross-Feature Combinations (Pairwise Testing)
Verifies multi-feature interactions across the state lifecycle:
- **C1: Advance Disbursal -> Milk Collection -> Feed Sale -> Payout Settlement**:
  - Member takes ₹2,000 advance (F13, F14, F16).
  - Delivers ₹6,000 milk (F1).
  - Purchases ₹1,500 feed (F1).
  - Net payable = ₹2,500 (F9).
  - Payout executed via SBI (F10, F11, F12).
  - Advance flips to `CLEARED` (F16), member flips to `Paid` (F4, F5, F7).
- **C2: Indebted Member -> Advance Blocked -> Safety Lockout Enforced**:
  - Member has ₹500 milk and ₹1,200 feed (Net = -₹700).
  - Payout Continue button locked (F10).
  - Advance request blocked if open advance exists (F13, F14).
- **C3: Payout Failure -> Reversion to Not Paid**:
  - Payout initiated -> state 'Processing' (F4).
  - Simulated gateway timeout/failure -> state reverts to 'Not paid' (F4, F5, F7).
  - Advances remain `OPEN` (F16).

### 3.4 Tier 4: Real-World Application Scenarios
Simulates realistic dairy operational cycles:
- **S1: 15-Day Billing Cycle Closure**:
  - Center manager reviews 5 KPI cards on 15th of the month.
  - Runs batch payouts across 50 members.
  - Paid/Not Paid ratio updates progressively from "0 / 50 Paid" to "50 / 0 Paid".
  - Total Payable converges to ₹0.00.
- **S2: Mid-Cycle Emergency Advance with Subsequent Settlement**:
  - Farmer requests emergency ₹3,000 advance on day 8.
  - Validated against days 1-8 milk yield and 50% cap.
  - Center disburses via Axis Bank.
  - Day 15 settlement clears ₹3,000 advance and pays remaining net balance.

---

## 4. Minimum Quality & Execution Thresholds

| Metric | Target Threshold | Enforcement Mechanism |
|:---|:---|:---|
| **Test Pass Rate** | **100% (Zero Failures)** | CI / Pre-commit verification |
| **Feature Coverage** | 100% of F1 through F17 | Traceability matrix in `TEST_READY.md` |
| **Tier 1 Minimum Count** | $\ge 5$ tests per feature | Test suite parametrization |
| **Tier 2 Minimum Count** | $\ge 5$ tests per feature | Boundary fixture matrices |
| **Financial Precision** | Exact to ₹0.01 (No float drift) | Python `Decimal` assertions |
| **Execution Performance** | $< 15$ seconds for full unit suite | In-memory fixtures & mocked DB engine |

---

## 5. Test Directory Layout

```
milk hub/
├── TEST_INFRA.md                          # Test Architecture & Feature Matrix (Root)
├── TEST_READY.md                          # Test Suite Verification Report (Root)
└── tests/
    ├── payout_domain.py                   # Domain calculation engine & reference oracle
    ├── test_payout_kpi.py                 # F1, F9, F17: 5 KPI Cards & Summary Math Tests
    ├── test_payout_workflow.py            # F4, F7, F8, F10, F11, F12: Payout Flow & Lockout Tests
    ├── test_advance_limit_enforcement.py  # F13, F14, F15, F16: Advance Ceilings & Validations
    ├── e2e/
    │   ├── test_accounting.py             # Basic SNF and fallback rate formula tests
    │   └── test_member_portal.py          # Playwright UI browser interaction tests
    ├── test_tenant_isolation.py           # Multi-tenant security tests
    └── test_xss_financial_analyzer.py     # Financial input sanitize & analyzer tests
```
