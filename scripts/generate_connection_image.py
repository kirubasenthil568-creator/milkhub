import os
import sys
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")

artifact_dir = r"C:\Users\kirub\.gemini\antigravity\brain\4f2ac092-1ae9-4955-8005-a7aac9a37e79"
os.makedirs(artifact_dir, exist_ok=True)
output_img = os.path.join(artifact_dir, "member_payout_connection_architecture.png")

html_content = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&display=swap');
  
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    background: #0b0f19;
    color: #e2e8f0;
    padding: 36px 40px;
    width: 1700px;
    margin: 0 auto;
  }

  .header {
    text-align: center;
    margin-bottom: 32px;
    position: relative;
  }
  .header h1 {
    font-size: 28px;
    font-weight: 800;
    letter-spacing: -0.5px;
    color: #ffffff;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 12px;
  }
  .header h1 span {
    background: linear-gradient(135deg, #38bdf8 0%, #6366f1 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }
  .header p {
    color: #94a3b8;
    font-size: 14px;
    margin-top: 6px;
  }
  .badge-tag {
    display: inline-block;
    padding: 4px 12px;
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    border-radius: 9999px;
    background: rgba(56, 189, 248, 0.12);
    color: #38bdf8;
    border: 1px solid rgba(56, 189, 248, 0.3);
    margin-bottom: 8px;
  }

  /* Grid Layout: 4 Vertical Columns */
  .architecture-grid {
    display: grid;
    grid-template-columns: 370px 340px 420px 450px;
    gap: 24px;
    align-items: stretch;
  }

  .column {
    background: #111827;
    border: 1px solid #1f2937;
    border-radius: 14px;
    padding: 20px;
    display: flex;
    flex-direction: column;
    gap: 16px;
    box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.5);
    position: relative;
  }

  .col-header {
    display: flex;
    align-items: center;
    gap: 10px;
    padding-bottom: 14px;
    border-bottom: 1px solid #1f2937;
  }
  .col-icon {
    width: 32px;
    height: 32px;
    border-radius: 8px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 15px;
    font-weight: 800;
  }
  .col-title {
    font-size: 15px;
    font-weight: 700;
    color: #f1f5f9;
  }
  .col-subtitle {
    font-size: 11px;
    color: #64748b;
  }

  /* Layer 1 Colors: Cyan */
  .col-ui .col-icon { background: rgba(14, 165, 233, 0.15); color: #38bdf8; border: 1px solid rgba(14, 165, 233, 0.4); }
  .col-ui { border-top: 3px solid #0ea5e9; }

  /* Layer 2 Colors: Violet */
  .col-api .col-icon { background: rgba(139, 92, 246, 0.15); color: #a78bfa; border: 1px solid rgba(139, 92, 246, 0.4); }
  .col-api { border-top: 3px solid #8b5cf6; }

  /* Layer 3 Colors: Emerald */
  .col-engine .col-icon { background: rgba(16, 185, 129, 0.15); color: #34d399; border: 1px solid rgba(16, 185, 129, 0.4); }
  .col-engine { border-top: 3px solid #10b981; }

  /* Layer 4 Colors: Amber */
  .col-db .col-icon { background: rgba(245, 158, 11, 0.15); color: #fbbf24; border: 1px solid rgba(245, 158, 11, 0.4); }
  .col-db { border-top: 3px solid #f59e0b; }

  /* Node Cards inside columns */
  .node-card {
    background: #1a2234;
    border: 1px solid #2d3748;
    border-radius: 10px;
    padding: 12px 14px;
    transition: all 0.2s;
  }
  .node-title {
    font-size: 13px;
    font-weight: 700;
    color: #f8fafc;
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 6px;
  }
  .node-tag {
    font-size: 10px;
    padding: 2px 6px;
    border-radius: 4px;
    font-weight: 600;
  }
  .tag-get { background: rgba(56, 189, 248, 0.2); color: #38bdf8; }
  .tag-post { background: rgba(52, 211, 153, 0.2); color: #34d399; }
  .tag-calc { background: rgba(244, 114, 182, 0.2); color: #f472b6; }
  .tag-table { background: rgba(251, 191, 36, 0.2); color: #fbbf24; font-family: 'JetBrains Mono', monospace; }

  .node-desc {
    font-size: 11.5px;
    color: #94a3b8;
    line-height: 1.45;
  }
  .node-code {
    font-family: 'JetBrains Mono', monospace;
    font-size: 10.5px;
    background: #0f172a;
    padding: 4px 8px;
    border-radius: 6px;
    color: #38bdf8;
    margin-top: 6px;
    border: 1px solid #1e293b;
    word-break: break-all;
  }

  /* Schema Table View */
  .schema-table {
    width: 100%;
    margin-top: 8px;
    border-collapse: collapse;
    font-size: 11px;
    font-family: 'JetBrains Mono', monospace;
  }
  .schema-table th {
    text-align: left;
    color: #64748b;
    font-weight: 600;
    padding: 4px 6px;
    border-bottom: 1px solid #2d3748;
  }
  .schema-table td {
    padding: 4px 6px;
    color: #cbd5e1;
    border-bottom: 1px solid #1e293b;
  }
  .schema-pk { color: #f59e0b; font-weight: 700; }
  .schema-fk { color: #38bdf8; }

  /* Flow indicators between columns */
  .flow-banner {
    background: linear-gradient(90deg, rgba(14,165,233,0.1), rgba(139,92,246,0.1) 50%, rgba(16,185,129,0.1));
    border: 1px dashed #334155;
    border-radius: 8px;
    padding: 10px 16px;
    font-size: 12px;
    color: #cbd5e1;
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-top: 20px;
  }
  .flow-step {
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .step-num {
    width: 22px;
    height: 22px;
    border-radius: 50%;
    background: #3b82f6;
    color: #fff;
    font-size: 11px;
    font-weight: 700;
    display: flex;
    align-items: center;
    justify-content: center;
  }
  .flow-arrow {
    color: #64748b;
    font-size: 16px;
  }

  .kpi-row {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
    margin-top: 6px;
  }
  .kpi-mini {
    background: #0f172a;
    padding: 6px 8px;
    border-radius: 6px;
    border: 1px solid #1e293b;
    font-size: 10.5px;
  }
  .kpi-mini-lbl { color: #64748b; font-weight: 600; }
  .kpi-mini-val { font-weight: 700; color: #f1f5f9; margin-top: 2px; }
  .val-green { color: #34d399; }
  .val-red { color: #f87171; }
  .val-blue { color: #60a5fa; }
</style>
</head>
<body>

  <div class="header">
    <div class="badge-tag">MSR Milk Hub Dairy ERP • High-Level System Architecture</div>
    <h1>Member Account &amp; <span>Payout Portal Connection Map</span></h1>
    <p>Complete end-to-end data flow from UI controls, REST endpoints, calculation logic to relational database tables</p>
  </div>

  <div class="architecture-grid">

    <!-- COLUMN 1: PRESENTATION LAYER -->
    <div class="column col-ui">
      <div class="col-header">
        <div class="col-icon">UI</div>
        <div>
          <div class="col-title">1. Presentation Layer</div>
          <div class="col-subtitle">author.html (authorPassbookSection)</div>
        </div>
      </div>

      <div class="node-card">
        <div class="node-title">
          <span>Member &amp; Cycle Toolbar</span>
          <span class="node-tag tag-get">Input Trigger</span>
        </div>
        <div class="node-desc">Supplier dropdown selects member (e.g. 1001 - kavin). Date pickers set billing cycle (From: 01-11-2026 To: 03-11-2026).</div>
        <div class="node-code">onPassbookMemberChange() &bull; loadAuthorPassbook()</div>
      </div>

      <div class="node-card">
        <div class="node-title">
          <span>4 Live Financial KPI Cards</span>
          <span class="node-tag tag-calc">Display</span>
        </div>
        <div class="kpi-row">
          <div class="kpi-mini">
            <div class="kpi-mini-lbl">Opening Bal</div>
            <div class="kpi-mini-val">₹0.00 (Prior)</div>
          </div>
          <div class="kpi-mini">
            <div class="kpi-mini-lbl">Milk Credits (+)</div>
            <div class="kpi-mini-val val-green">₹843.20</div>
          </div>
          <div class="kpi-mini">
            <div class="kpi-mini-lbl">Total Debits (-)</div>
            <div class="kpi-mini-val val-red">₹2043.20</div>
          </div>
          <div class="kpi-mini">
            <div class="kpi-mini-lbl">Closing (Payable)</div>
            <div class="kpi-mini-val val-blue">₹-1200.00</div>
          </div>
        </div>
      </div>

      <div class="node-card">
        <div class="node-title">
          <span>Settlement Action Controls</span>
          <span class="node-tag tag-post">Mutation</span>
        </div>
        <div class="node-desc">Status toggle pill &amp; banner with <b>Mark as Settled / Mark as Not Settled</b> and <b>Submit</b> button.</div>
        <div class="node-code">submitPayoutStatusFromBanner()</div>
      </div>

      <div class="node-card">
        <div class="node-title">
          <span>4 Portal Views (Subtabs)</span>
          <span class="node-tag tag-get">Tabs</span>
        </div>
        <div class="node-desc">
          &bull; <b>Payout</b>: Running double-entry ledger<br/>
          &bull; <b>Member Report</b>: Itemized delivery statement<br/>
          &bull; <b>Payday Settlement</b>: Handover calculation<br/>
          &bull; <b>Member Requests</b>: Advance / profile requests
        </div>
        <div class="node-code">switchPortalTab(tabName)</div>
      </div>
    </div>

    <!-- COLUMN 2: CONTROLLER & API LAYER -->
    <div class="column col-api">
      <div class="col-header">
        <div class="col-icon">API</div>
        <div>
          <div class="col-title">2. Controller &amp; API Layer</div>
          <div class="col-subtitle">Flask REST Routes (backend/app.py)</div>
        </div>
      </div>

      <div class="node-card">
        <div class="node-title">
          <span>GET /api/farmer/passbook</span>
          <span class="node-tag tag-get">Core Engine</span>
        </div>
        <div class="node-desc">Fetches opening balance, sorted transactions, rollups, bank details, and next payout schedule for selected user.</div>
        <div class="node-code">Params: author_id, user_id, from, to</div>
      </div>

      <div class="node-card">
        <div class="node-title">
          <span>POST /api/admin/set_payout_...</span>
          <span class="node-tag tag-post">Settlement</span>
        </div>
        <div class="node-desc">Bulk updates payment_status ('Paid' vs 'Pending') for all milk collection rows in the given date range.</div>
        <div class="node-code">Body: { author_id, user_id, from_date, to_date, status }</div>
      </div>

      <div class="node-card">
        <div class="node-title">
          <span>POST /api/admin/disburse_advance</span>
          <span class="node-tag tag-post">Advance</span>
        </div>
        <div class="node-desc">Disburses upfront cash loan to member, recorded immediately into advances table as debit deduction.</div>
        <div class="node-code">Body: { author_id, user_id, amount, date, notes }</div>
      </div>

      <div class="node-card">
        <div class="node-title">
          <span>GET /api/farmer/passbook_pdf</span>
          <span class="node-tag tag-get">PDF Export</span>
        </div>
        <div class="node-desc">Streams official branded passbook statement generated with ReportLab with center logo &amp; signature line.</div>
        <div class="node-code">Content-Type: application/pdf</div>
      </div>
    </div>

    <!-- COLUMN 3: CALCULATION & RECONCILIATION ENGINE -->
    <div class="column col-engine">
      <div class="col-header">
        <div class="col-icon">CALC</div>
        <div>
          <div class="col-title">3. Business &amp; Calc Engine</div>
          <div class="col-subtitle">In-Memory Reconciliation &amp; Ledger Math</div>
        </div>
      </div>

      <div class="node-card">
        <div class="node-title">
          <span>1. Opening Balance Pre-Calculator</span>
          <span class="node-tag tag-calc">Pre-Cycle</span>
        </div>
        <div class="node-desc">Queries all records where <code>date &lt; from_date</code>:<br/>
        <code>Bal_open = &Sigma;MilkCredits - &Sigma;Feed - &Sigma;Advances - &Sigma;Payouts</code></div>
      </div>

      <div class="node-card">
        <div class="node-title">
          <span>2. Event Merging &amp; Sorting</span>
          <span class="node-tag tag-calc">Chronology</span>
        </div>
        <div class="node-desc">Merges period records from 4 tables and assigns order weights:
        <br/>1. Milk Credit (weight 1)
        <br/>2. Feed Debit (weight 2)
        <br/>3. Advance Debit (weight 3)
        <br/>4. Payout Debit (weight 4)
        <br/>Sorts by <code>(date ASC, order_weight ASC)</code>.
        </div>
      </div>

      <div class="node-card">
        <div class="node-title">
          <span>3. Running Balance Accumulator</span>
          <span class="node-tag tag-calc">Double Entry</span>
        </div>
        <div class="node-desc">Row-by-row balance calculation:<br/>
        <code>Bal_n = Bal_{n-1} + Credit_n - Debit_n</code><br/>
        Ensures audit-proof debit/credit parity.</div>
      </div>

      <div class="node-card">
        <div class="node-title">
          <span>4. Payday Settlement Formula</span>
          <span class="node-tag tag-calc">Settlement</span>
        </div>
        <div class="node-desc">
          <code>Final = MilkTotal - FeedTotal</code><br/>
          <code>CashToHandOver = Bal_open + Final - Advances - PastPayouts</code><br/>
          Negative balance alerts center of recovery pending.
        </div>
      </div>
    </div>

    <!-- COLUMN 4: DATABASE SCHEMAS & TABLES -->
    <div class="column col-db">
      <div class="col-header">
        <div class="col-icon">DB</div>
        <div>
          <div class="col-title">4. MySQL Database Tables</div>
          <div class="col-subtitle">milk_hub database (Multi-Tenant by author_id)</div>
        </div>
      </div>

      <!-- TABLE: users -->
      <div class="node-card">
        <div class="node-title">
          <span>users</span>
          <span class="node-tag tag-table">Member KYC &amp; Bank</span>
        </div>
        <table class="schema-table">
          <tr><td class="schema-pk">PK user_id</td><td>VARCHAR(50)</td><td>Member Code</td></tr>
          <tr><td class="schema-fk">FK author_id</td><td>VARCHAR(50)</td><td>Center Tenant</td></tr>
          <tr><td>user_name</td><td>VARCHAR(100)</td><td>Farmer Name</td></tr>
          <tr><td>bank_account_no</td><td>VARCHAR(50)</td><td>Bank Account</td></tr>
          <tr><td>ifsc_code</td><td>VARCHAR(20)</td><td>Branch IFSC</td></tr>
        </table>
      </div>

      <!-- TABLE: milk_records -->
      <div class="node-card">
        <div class="node-title">
          <span>milk_records</span>
          <span class="node-tag tag-table">Milk Credits (+)</span>
        </div>
        <table class="schema-table">
          <tr><td class="schema-pk">PK id</td><td>INT AUTO_INC</td><td>Record ID</td></tr>
          <tr><td class="schema-fk">FK user_id, author_id</td><td>--</td><td>Tenant &amp; Farmer</td></tr>
          <tr><td>date, shift</td><td>DATE, ENUM</td><td>Intake Slot</td></tr>
          <tr><td>quantity, fat, snf</td><td>DECIMAL</td><td>Quality Test</td></tr>
          <tr><td>total_amount</td><td>DECIMAL(10,2)</td><td>Credit Amount</td></tr>
          <tr><td>payment_status</td><td>VARCHAR(20)</td><td>'Paid' / 'Pending'</td></tr>
        </table>
      </div>

      <!-- TABLE: feed_details & advances & payouts -->
      <div class="node-card">
        <div class="node-title">
          <span>feed_details &bull; advances &bull; payouts</span>
          <span class="node-tag tag-table">Debits (-)</span>
        </div>
        <table class="schema-table">
          <tr><td>feed_details</td><td>amount, feed_type, quantity</td></tr>
          <tr><td>advances</td><td>amount, status ('OPEN'/'CLEARED')</td></tr>
          <tr><td>payouts</td><td>amount, payment_mode, reference_no</td></tr>
        </table>
      </div>
    </div>

  </div>

  <!-- FLOW SUMMARY BAR -->
  <div class="flow-banner">
    <div class="flow-step">
      <div class="step-num">1</div>
      <span>Admin selects member &amp; billing cycle</span>
    </div>
    <div class="flow-arrow">&rarr;</div>
    <div class="flow-step">
      <div class="step-num">2</div>
      <span>script.js calls /api/farmer/passbook</span>
    </div>
    <div class="flow-arrow">&rarr;</div>
    <div class="flow-step">
      <div class="step-num">3</div>
      <span>Engine pulls 5 MySQL tables &amp; calculates running balance</span>
    </div>
    <div class="flow-arrow">&rarr;</div>
    <div class="flow-step">
      <div class="step-num">4</div>
      <span>UI renders 4 KPI cards &amp; double-entry ledger</span>
    </div>
    <div class="flow-arrow">&rarr;</div>
    <div class="flow-step">
      <div class="step-num">5</div>
      <span>Admin marks settled or disburses advance</span>
    </div>
  </div>

</body>
</html>
"""

temp_html = os.path.join(artifact_dir, "temp_arch_diagram.html")
with open(temp_html, "w", encoding="utf-8") as f:
    f.write(html_content)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1780, "height": 1050}, device_scale_factor=2)
    page.goto(f"file:///{temp_html.replace(os.sep, '/')}")
    page.wait_for_timeout(800)
    page.screenshot(path=output_img, full_page=True)
    browser.close()

print(f"Connection architecture image rendered successfully to {output_img}")
