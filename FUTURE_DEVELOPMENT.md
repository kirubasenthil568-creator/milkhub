# Future Development Roadmap — Farmer Portal Enhancements

This document outlines the proposed product enhancements for the Farmer Portal (user dashboard) in Milk Hub ERP. These features focus on narrowing the trust gap between farmers and collection center operators, offering full audit trails, improving payout visibility, and increasing operational transparency.

---

## 🧭 Priority 1: Trust & Payout Transparency

### 1. Payment & Settlement Status Visibility
* **Settlement Status Tracker**: Add a status field (`Paid` / `Pending` / `Processing`) to each milk collection entry in the farmer's history table. This allows farmers to see the status of their funds without needing to visit the center.
* **Payment Reference / UTR Number**: Display the unique bank transaction UTR reference number next to a record once a payout is marked as `Paid`.
* **Downloadable Monthly PDF Statements**: Introduce a generation button to compile monthly records into a printable statement showing:
  - Total liters delivered
  - Average Fat and SNF percentages
  - Gross earnings
  - Deductions (cattle feed purchases, advances)
  - Final net payout settled to the bank account

### 2. Adulteration Result Explanations
* **Open Adulteration Logs**: Currently, the system tracks adulteration tests (`adulteration_urea`, `adulteration_starch`, `adulteration_detergent`, and `adulteration_water`).
* **Transparency & Explanations**: If any test flags positive or indicates water dilution, the farmer's dashboard will display a warning badge explaining the test result (e.g. *Water dilution of 12% detected*). This ensures that any adjustments made to their milk records are backed by clear, visible testing evidence.

---

## 📈 Priority 2: Rate & Quality Benchmarking

### 1. Visible Rate Chart Slabs
* Let the farmer access a read-only view of the active **FAT/SNF Rate Chart Slabs** currently loaded by their collection center. This eliminates the "black box" around the computed `per_litre` rate.

### 2. Quality Trend Charts
* **FAT/SNF Metrics**: Embed a simple, interactive line chart on the farmer portal showing their FAT and SNF trends over the week or month.
* **Early Warning**: Visualizes subtle declines in quality metrics, allowing farmers to adjust feed or herd health before it impacts their rate payout.

### 3. Anonymized Peer Benchmarking
* Compare the farmer's monthly average quality (FAT/SNF) against the anonymized center average (e.g., *"Your average Cow FAT: 4.2% (Center Average: 3.9%)"*). This serves as a healthy metric to track herd performance.

---

## 🛠️ Priority 3: Self-Service Account Actions

### 1. Bank Detail / KYC Update Request
* Instead of silent database edits by the admin, farmers can request updates to their bank details (`bank_account_no`, `ifsc_code`, `aadhar_no`) directly from their settings.
* This generates an admin approval request, preserving a full security audit trail.

### 2. Digital Card Reissue Request
* Provide a single-click action to request a reissue of their physical RFID can tag or QR identification card if lost or damaged.

### 3. Feed & Cash Advance Requests
* Allow farmers to request cattle feed bags or cash advances directly against their future milk earnings. The administrator can approve or reject these from the admin panel.

---

## 💬 Priority 4: Communication & Engagement

### 1. Notification Preferences & Automatic Slips
* Let farmers opt-in to SMS, WhatsApp, or in-app alerts.
* Send an instant digital weight/slip receipt to the farmer's phone via SMS or WhatsApp immediately after their morning/evening milk collection session is saved.

### 2. Dispute Timeline & Status Tracker
* Track farmer-submitted disputes with clear status indicators (`Open` &rarr; `Under Review` &rarr; `Resolved`), showing resolution notes written by the administrator.

### 3. Engagement Features
* **Quality Leaderboard**: An optional leaderboard highlighting the top 5 farmers with the most consistent FAT/SNF quality scores.
* **Farmer Referrals**: Generate a referral code for registering new suppliers under the center.
