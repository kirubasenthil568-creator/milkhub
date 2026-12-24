# Member Account & Payout: Complete Step-by-Step Guide

This guide details the complete end-to-end workflow, business logic, accounting rules, and status lifecycle for the **Member Account & Payout** module in Milk Hub ERP.

---

## 1. Opening Screen Overview

When navigating to **Member Account & Payout** from the sidebar, the dashboard opens into a unified operational center divided into three primary functional areas:

```mermaid
flowchart TD
    subgraph Section1 ["1. Financial & Status Overview (5 Summary Cards)"]
        C1["🥛 Milk Credits<br/>Gross value of milk supplied"]
        C2["🌾 Feed Deductions<br/>Cattle feed & mineral purchases"]
        C3["⏳ Open Advances<br/>Unrecovered active cash loans"]
        C4["🏷️ Total Payable<br/>Net dues across all members"]
        C5["📊 Paid / Not Paid<br/>Ratio: Paid members vs members with dues"]
    end

    subgraph Section2 ["2. Primary Action Center"]
        B1["💳 Make Payment<br/>(Disburse settled payouts)"]
        B2["💵 Advance Cash Request<br/>(Issue credit against 15-day milk)"]
    end

    subgraph Section3 ["3. Recent Activity & Settlement Stream"]
        L1["📋 Audit log of latest transactions<br/>Marked as Settled or Pending with Ref IDs"]
    end

    Section1 --> Section2 --> Section3
```

### The 5 Summary KPI Cards
1. **Milk Credits (+):** Total monetary credit accumulated from morning and evening milk collection entries in the active billing cycle.
2. **Feed Deductions (−):** Total accumulated cost of cattle feed bags, silage, and mineral supplements issued to farmers on credit.
3. **Open Advances (−):** Outstanding unrecovered cash advances currently held by farmers (`status = 'OPEN'`).
4. **Total Payable (=):** Center-wide net financial obligation to all farmers:
   $$\text{Total Payable} = \sum (\text{Milk Credits} - \text{Feed Deductions} - \text{Recovered Advances})$$
5. **Paid / Not Paid Ratio:** Real-time count comparing members whose payments have cleared against members with pending dues (e.g., `12 / 18 Paid`).

### Primary Action Buttons
* **`[Make Payment]`**: Opens the 5-step disbursement and bank payout flow.
* **`[Advance Cash Request]`**: Opens the 4-step emergency advance loan flow.

### Recent Activity Stream
* Shows the chronological ledger of payouts and advances disbursed during the period.
* Tagged with clear status indicators (**Settled** vs. **Pending**), transaction dates, member names, and system reference numbers.

---

## 2. Status Lifecycle & Visibility Rules

Milk Hub tracks member settlement states across multiple views using strict financial criteria:

```mermaid
stateDiagram-v2
    [*] --> NoDues: No milk delivered / Balance = ₹0
    [*] --> NotPaid: Closing balance > ₹0 & Payout pending
    NotPaid --> Processing: Bank transfer initiated via Gateway
    Processing --> Paid: Gateway webhook confirms success & Balance ≤ ₹0
    Processing --> NotPaid: Gateway reports transfer failed
    Paid --> [*]
```

### Where Member Status Appears
* **Overview:** The `Paid / Not paid` summary card tracks the total count of cleared versus indebted suppliers.
* **Member List:** Each member card/row features a color-coded status badge:
  * **Paid (Green):** A payout record exists and the member's closing balance is ₹0.00 or less.
  * **Not paid (Amber):** The member has a positive closing balance ($> \text{₹}0$) and no payout has cleared it.
  * **No dues (Grey):** Nothing is owed to or by the member for the selected cycle.
* **Bill Breakdown Screen:** A dedicated **Payment Status** row sits immediately below the final payable amount.
* **Post-Payment Sync:** As soon as a payment succeeds, the member immediately flips to **Paid**, and the overview counter updates.

---

## 3. "Make a Payment" Flow (Step-by-Step)

```mermaid
sequenceDiagram
    autonumber
    actor Admin as Center Admin
    participant UI as Make Payment Modal
    participant Engine as Milk Hub Billing Engine
    participant Gateway as Bank Gateway (12 Banks)

    Admin->>UI: Click [Make Payment]
    Admin->>UI: Search & select member (Name / ID / Phone)
    UI->>Engine: Fetch bill ledger & opening balances
    Engine-->>UI: Itemized Bill Details
    Note over UI: If Final Amount ≤ ₹0: Continue button LOCKED
    Admin->>UI: Click Continue
    Admin->>UI: Pick bank from 12-bank net banking grid
    Admin->>UI: Click Pay
    UI->>Gateway: "Taking you to your bank..." screen
    Gateway-->>UI: Gateway transfer confirmation (Ref #)
    UI-->>Admin: Success screen with Reference ID
    Note over UI,Engine: Member flips to 'PAID' & Overview counter updates
```

### Step 1: Launch Payment
Click the large **Make payment** button on the overview screen.

### Step 2: Member Selection & Search
* Search members dynamically by **Name**, **Member ID** (e.g. `1001`), or **Phone Number**.
* Each search result card displays the member's name, registered ID, and current net amount payable alongside their status tag (`Paid`, `Not paid`, or `No dues`).

### Step 3: Verify the Itemized Bill
The bill presents a standardized mathematical reconciliation:

$$\begin{aligned}
&\text{Opening Balance} \\
+\ &\text{Total Milk Amount (Gross Credits)} \\
-\ &\text{Feed Deduction} \\
-\ &\text{Advance Cash Recovered} \\
\hline
=\ &\mathbf{Final\ Amount\ to\ Pay}
\end{aligned}$$

* Immediately below the final amount, the **Payment status** row displays the current settlement state.
* **Safety Lockout Guard:** If the member owes money (closing balance $\le \text{₹}0$), the **Continue** button is automatically disabled, accompanied by an explicit message:
  > *"Member has no dues or owes money to the center. Payout cannot be disbursed."*

### Step 4: Pick a Bank (12 Net Banking Options)
The administrator selects the payout debit bank from an interactive 12-bank grid:

| Public & Cooperative Giants | Top Private Commercial Banks |
| :--- | :--- |
| 🏦 **State Bank of India (SBI)** | 🏦 **HDFC Bank** |
| 🏦 **Punjab National Bank (PNB)** | 🏦 **ICICI Bank** |
| 🏦 **Bank of Baroda (BOB)** | 🏦 **Axis Bank** |
| 🏦 **Canara Bank** | 🏦 **Kotak Mahindra Bank** |
| 🏦 **Indian Bank** | 🏦 **Union Bank of India** |
| 🏦 **Indian Overseas Bank (IOB)** | 🏦 **Tamilnad Mercantile Bank (TMB)** |

### Step 5: Transfer Processing & Success Confirmation
1. A transitional modal displays: **“Taking you to your bank…”**
2. In the prototype, the net banking transfer is simulated; in production, this hands off to the payment gateway.
3. A **Success Screen** appears displaying the generated **Reference Number** (e.g. `PAY-20261105-8491`).
4. **Instant State Transition:** The member's status flips to **Paid**, and the overview's `Paid / Not paid` counter updates immediately.

---

## 4. "Give an Advance" Flow (Step-by-Step)

```mermaid
flowchart TD
    A["1. Click [Advance cash request]"] --> B["2. Choose Member by Name / ID / Phone"]
    B --> C["3. Dynamic Limit Assessment<br/>(15-Day Milk × Cap %) - Open Advance"]
    C --> D{"4. Amount Input Validation"}
    D -- "Blank / Zero / Exceeds Limit" --> E["❌ Highlight Red & Lock Disbursal"]
    D -- "Valid Amount ≤ Cap" --> F["5. Pick Bank & Confirm Disbursal"]
    F --> G["6. Ledger & Database Updates:<br/>• Advance Status = 'OPEN'<br/>• Ledger Entry = DEBIT (Outflow)<br/>• Queued for Next Payout Recovery"]
```

### Step 1: Launch Advance Flow
Click the **Advance cash request** button on the overview screen.

### Step 2: Member Selection
Search and select the member requesting the emergency loan.

### Step 3: Automated Credit Risk & Limit Calculation
Milk Hub computes the member's maximum borrowing limit dynamically based on their recent productivity and center policy:

$$\text{Eligible Advance Ceiling} = \left(\text{Milk Value (Last 15 Days)} \times \frac{\text{Center Cap \%}}{100}\right) - \text{Advance Already Taken}$$

* **Example:**
  * Member milk earnings over past 15 days: ₹14,000.
  * Dairy center advance cap: 50% ($\text{Cap} = \text{₹}7,000$).
  * Existing open advances: ₹2,000.
  * **Maximum Allowed Advance:** $\text{₹}7,000 - \text{₹}2,000 = \mathbf{\text{₹}5,000}$.

### Step 4: Real-Time Input Validation
* **Blank or Zero:** Input displays an error: *"Please enter an amount greater than ₹0."*
* **Exceeds Ceiling:** If the user inputs an amount higher than the calculated maximum, the field turns red with an error: *"Amount exceeds the maximum limit of ₹X,XXX.00."*
* **Exhausted Credit:** If the member already has open advances equal to or greater than their cap, the input field is completely locked, preventing overdrafts.

### Step 5: Disburse & Confirm
Select the funding bank account and submit the advance request.

### Step 6: Database & Ledger Integration Rules
> [!IMPORTANT]
> **Database Status Standards:**
> * In the `advances` table, active advances are saved with `status = 'OPEN'`.
> * When recovered during a future payout, their status is updated to `'CLEARED'` (never `'PENDING'`).

> [!NOTE]
> **Ledger Accounting Rule:**
> * In double-entry dairy accounting, an advance is recorded as a **DEBIT** in the member's ledger.
> * Cash leaves the dairy center's bank account to the farmer, creating a receivable asset. It **does not** add credit to the member's milk balance; instead, it is subtracted from their next milk payout.

---

## 5. Prototype State vs. Production Architecture

### What is Simulated vs. Production-Ready

| Feature Area | Current Prototype (Demo) | Production Roadmap |
| :--- | :--- | :--- |
| **Bank Selection** | UI grid of 12 banks with simulated transition | Hosted net banking / API checkout via RazorpayX or Cashfree |
| **Bank Redirection** | 1.5-second simulated "Taking you to your bank" screen | External 3D-Secure or bank portal redirect URL |
| **Success Screen** | Displays transaction Reference Number only | Displays Reference Number, masked account (`••••1234`), IFSC, and PDF receipt download button |
| **Advance Status** | Stored as `'OPEN'` in database | Stored as `'OPEN'`, auto-reconciled to `'CLEARED'` upon billing settlement |
| **Ledger Entry** | Handled via manual advance script | Automated **DEBIT** record in `advances` and passbook ledger |
| **Status Synchronization** | Instant client-side state toggle | Asynchronous payment gateway webhook |

### Production Payment Gateway Architecture

```mermaid
sequenceDiagram
    autonumber
    participant App as Milk Hub Backend
    participant Gateway as RazorpayX / Cashfree Payouts
    participant Bank as Beneficiary Bank
    participant Farmer as Farmer / Supplier

    App->>Gateway: POST /payouts (Beneficiary Account, Amount, Narration)
    Gateway-->>App: HTTP 202 Accepted (Status = 'Processing')
    App->>App: Mark Payout as 'Processing' (Prevents duplicate clicks)
    Gateway->>Bank: Process IMPS / NEFT Transfer
    Bank-->>Gateway: Transaction Successful (UTR / Bank Ref Number)
    Gateway->>App: POST /api/webhook/payout_completed
    App->>App: 1. Update Payout = 'PAID'<br/>2. Clear Recovered Advances ('CLEARED')<br/>3. Member status flips to 'PAID'<br/>4. Overview KPI counter updates
    Bank->>Farmer: SMS / Credit notification
```

### Interim Operational Recommendation
Until a dedicated payout gateway (RazorpayX, Cashfree) is connected to your backend server:
* Keep **Cash**, **UPI**, or **Cheque** as the recorded payout mode in Milk Hub.
* Execute the bulk bank disbursement directly through your bank's corporate net banking portal using Milk Hub's exported Excel/CSV payment files.
* This ensures your member passbooks, deduction balances, and `OPEN`/`CLEARED` advance statuses remain 100% synchronized and audited.
