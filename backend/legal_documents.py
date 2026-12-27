"""
Milk Hub - Legal Documents & Data Processing Agreement (India).
Operated by Nexafo Tech Private Limited.

NOTE: These documents are structured drafts for SaaS deployment under Indian law
and include placeholders that MUST be confirmed by the company and reviewed by
qualified Indian legal counsel prior to commercial launch.
Publishing these pages does NOT by itself constitute legal compliance.
"""

DEFAULT_EFFECTIVE_DATE = "2026-12-27"
DEFAULT_VERSION = "1.0"

POLICY_CATALOG = [
    ("terms", "/terms", "Terms and Conditions"),
    ("privacy", "/privacy", "Privacy Policy"),
    ("cookies", "/cookies", "Cookie Policy"),
    ("data-protection", "/data-protection", "Data Protection Policy"),
    ("refund-policy", "/refund-policy", "Refund and Cancellation Policy"),
    ("disclaimer", "/disclaimer", "Disclaimer"),
    ("grievance", "/grievance", "Contact & Grievance Redressal"),
    ("dpa", "/dpa", "Data Processing Agreement"),
]

DEFAULT_POLICIES = {
    "terms": {
        "title": "Terms and Conditions",
        "version": DEFAULT_VERSION,
        "effective_date": DEFAULT_EFFECTIVE_DATE,
        "content": """
<h2>1. Introduction and Acceptance</h2>
<p>These Terms and Conditions govern access to and use of <strong>Milk Hub – Smart Dairy Collection &amp; Payment Management System</strong> ("Milk Hub"), operated by <strong>Nexafo Tech Private Limited</strong> ("Nexafo Tech", "we", "us"), India. Support email: <a href="mailto:nexafotechsupport@gmail.com">nexafotechsupport@gmail.com</a>. Website: <em>[ADD OFFICIAL WEBSITE]</em>. Registered Office: <em>[ADD REGISTERED OFFICE ADDRESS]</em>.</p>
<p>By creating an account or accessing Milk Hub, you agree to be bound by these Terms. If you do not agree, do not use the platform.</p>

<h2>2. Role and Data Ownership Model</h2>
<p>Individual dairy collection centres determine the purposes and means of processing farmer records entered into their accounts and generally act as <strong>Data Fiduciaries</strong> for those records. Nexafo Tech generally acts as a <strong>Data Processor</strong> for farmer records managed through Milk Hub, and may separately act as a Data Fiduciary for its own account management, security, support, and statutory operations. Farmers retain their applicable privacy rights under Indian law.</p>

<h2>3. Eligibility and Account Registration</h2>
<p>You must be legally competent to contract under the Indian Contract Act, 1872 and provide accurate registration details. Centre administrators must be authorized representatives of the dairy collection centre they register.</p>

<h2>4. Responsibilities</h2>
<ul>
  <li><strong>Dairy Collection Centres:</strong> Responsible for the accuracy of farmer onboarding, milk collection entries, FAT/SNF/CLR/water measurements, rate charts, feed deductions, advances, and payment settlement records.</li>
  <li><strong>Administrators:</strong> Responsible for safeguarding admin credentials, restricting access to authorized personnel, verifying farmer requests, and obtaining any required notices/consents from farmers whose personal data they upload.</li>
  <li><strong>Farmers:</strong> Responsible for verifying their own passbook/ledger entries and promptly reporting discrepancies through the dispute workflow or their collection centre.</li>
</ul>

<h2>5. Milk Measurements, Rate Calculations &amp; Payment Records</h2>
<p>Milk Hub records user-entered or AMCU-supplied values (quantity, FAT, SNF, CLR, water) and applies the rate chart configured by the dairy centre. Milk Hub is a digital management tool and does <strong>not</strong> physically test or certify milk quality or execute/guarantee bank settlements unless explicitly integrated and agreed in writing.</p>

<h2>6. Account Security &amp; Acceptable Usage</h2>
<p>Users must keep passwords confidential and notify <a href="mailto:nexafotechsupport@gmail.com">nexafotechsupport@gmail.com</a> immediately of unauthorized access. Prohibited activities include attempting unauthorized access, scraping, injecting malicious payloads, bypassing rate limits, uploading illegal content, or misrepresenting another user or centre.</p>

<h2>7. Intellectual Property</h2>
<p>All software, design, branding, and documentation for Milk Hub remain the intellectual property of Nexafo Tech Private Limited. Dairy centres retain their rights in their business records, subject to our limited license to host and process them to provide the service.</p>

<h2>8. Service Availability, Suspension &amp; Termination</h2>
<p>We aim for reliable availability but do not guarantee uninterrupted access during maintenance, hosting outages, or force majeure events. Accounts violating these Terms or posing security risks may be suspended. Closed dairy-centre accounts follow our <strong>90-day restricted retention</strong> process before eligible personal data is deleted or anonymized.</p>

<h2>9. Future Subscription Plans</h2>
<p>Milk Hub is initially offered free of charge. Nexafo Tech may introduce paid subscription plans in the future with prior disclosure of pricing and terms; no retroactive subscription charges will apply.</p>

<h2>10. Limitation of Liability &amp; Indemnity</h2>
<p>To the extent permitted by Indian law, Nexafo Tech shall not be liable for indirect or consequential damages arising from inaccurate user-entered data, milk quality disputes, or delayed third-party payments. Dairy centres agree to indemnify Nexafo Tech against claims arising from unlawful data collection or misuse of farmer records entered by the centre, subject to applicable law.</p>

<h2>11. Governing Law &amp; Dispute Resolution</h2>
<p>These Terms are governed by the laws of India, including applicable provisions of the Information Technology Act, 2000, Consumer Protection Act, 2019 (where applicable), and the Digital Personal Data Protection Act, 2023 (in line with official commencement notifications). Courts in <strong>[CONFIRM CITY AND STATE]</strong> shall have jurisdiction, subject to applicable statutory rights.</p>
<p><em>Notice: Draft pending confirmation of placeholders and review by qualified Indian legal counsel.</em></p>
""",
    },
    "privacy": {
        "title": "Privacy Policy",
        "version": DEFAULT_VERSION,
        "effective_date": DEFAULT_EFFECTIVE_DATE,
        "content": """
<h2>1. Who We Are &amp; Data Roles</h2>
<p><strong>Milk Hub</strong> is operated by <strong>Nexafo Tech Private Limited</strong>, India (Support: <a href="mailto:nexafotechsupport@gmail.com">nexafotechsupport@gmail.com</a> | Website: <em>[ADD OFFICIAL WEBSITE]</em> | Registered Office: <em>[ADD REGISTERED OFFICE ADDRESS]</em>).</p>
<p>For farmer records entered by a dairy collection centre, the centre generally acts as the <strong>Data Fiduciary</strong> and Nexafo Tech acts as the <strong>Data Processor</strong>. Nexafo Tech may act as a Data Fiduciary for its own account administration, platform security, and support records.</p>

<h2>2. Personal Information Processed</h2>
<ul>
  <li><strong>Account &amp; Identity:</strong> Centre administrator name, email, phone number, milk centre name; farmer name, member ID, phone number, profile photo (optional), RFID tag (optional), and Aadhaar number (stored encrypted with last-4 masking where configured).</li>
  <li><strong>Financial &amp; Payment Records:</strong> Bank name, account number, IFSC code, payout amounts, advances, feed purchases, deductions, and reference/UTR numbers.</li>
  <li><strong>Operational Dairy Data:</strong> AM/PM milk collection quantities, FAT, SNF, CLR, water/adulteration readings, cattle profiles and health events.</li>
  <li><strong>Security &amp; Usage Logs:</strong> Login timestamps, IP addresses on security events/KYC reveals, session cookies, and legal acceptance/consent records.</li>
</ul>

<h2>3. Purpose of Processing</h2>
<p>Information is processed to operate dairy collection records, calculate rates and payouts, generate passbooks/receipts/statements, enforce role-based access and security, deliver optional notifications, comply with legal obligations, and handle disputes or support requests.</p>

<h2>4. Security &amp; Database Storage</h2>
<p>Data is stored in a Primary MySQL database protected by parameterized queries, password hashing (Werkzeug scrypt/pbkdf2), role-based tenant isolation, session cookies, CSRF checks, and encrypted backups (with a separate backup/disaster-recovery strategy).</p>

<h2>5. Authorized Service Providers</h2>
<p>Based on the current codebase configuration, Milk Hub supports optional integrations with:</p>
<ul>
  <li><strong>Hosting &amp; Infrastructure:</strong> Configured cloud hosting (Zoho / Docker-compatible WSGI environment) and MySQL database servers.</li>
  <li><strong>Twilio (optional):</strong> Only when configured with valid credentials, for SMS/WhatsApp notifications.</li>
  <li><strong>Google Gemini API (optional):</strong> Only when configured with an API key, for advisory insights.</li>
</ul>
<p>We do not use third-party QR image APIs for farmer IDs; those external calls were removed. Information is not sold to advertisers.</p>

<h2>6. Retention &amp; Deletion</h2>
<p>Active records are kept while the account remains active. Upon verified closure of a dairy-centre account, eligible account data is kept in restricted storage for up to <strong>90 days</strong> before eligible personal data is deleted or anonymized. Records required by law (such as statutory accounting/tax records) or legal claims are retained for the applicable legal period. Encrypted backups expire on the backup retention schedule.</p>

<h2>7. Individual Privacy Rights &amp; Requests</h2>
<p>Subject to the Digital Personal Data Protection Act, 2023 and Rules, 2025 (per their phased commencement notifications), individuals may request access, correction, updating, erasure of eligible personal data, withdrawal of applicable consent, and grievance redressal using the in-app privacy endpoints (<code>/api/privacy/*</code>, <code>/api/legal/*</code>) or by contacting <a href="mailto:nexafotechsupport@gmail.com">nexafotechsupport@gmail.com</a>.</p>

<h2>8. Policy Updates &amp; Review Notice</h2>
<p>Material changes to this Policy will be published with a new version number and effective date, and renewed acceptance/consent will be sought where required. <em>This draft requires legal counsel review before commercial launch.</em></p>
""",
    },
    "cookies": {
        "title": "Cookie Policy",
        "version": DEFAULT_VERSION,
        "effective_date": DEFAULT_EFFECTIVE_DATE,
        "content": """
<h2>1. Cookies &amp; Browser Storage Used by Milk Hub</h2>
<p>Based on inspection of the actual Milk Hub application code, we use <strong>only essential authentication, session, and security mechanisms</strong>. We do <strong>not</strong> currently load advertising or third-party behavioral analytics cookies.</p>

<h2>2. Inventory of Active Browser Storage</h2>
<ul>
  <li><strong>Flask Session Cookie (<code>session</code>):</strong> Strictly necessary HTTP-only session cookie used to keep authenticated farmers and centre administrators signed in and enforce role-based access. Attributes: <code>HttpOnly=True</code>, <code>SameSite=Lax</code>, <code>Secure=True</code> (in production HTTPS mode), 8-hour lifetime.</li>
  <li><strong>Browser <code>localStorage</code> / <code>sessionStorage</code>:</strong> Used for essential UI state (such as active user/centre display names, remembered login credential if the user explicitly ticks "Remember phone / email", and interface preferences). Sensitive financial records are not cached in the Service Worker (<code>sw.js</code>).</li>
</ul>

<h2>3. Optional Analytics Cookies</h2>
<p>No optional analytics or marketing cookies are enabled in the current codebase. If added in the future, this Policy will be updated and prior affirmative consent will be collected before setting them.</p>

<h2>4. Managing Cookies</h2>
<p>You can block or delete cookies via your browser settings. Note that disabling the essential session cookie will prevent signing in to Milk Hub.</p>
""",
    },
    "data-protection": {
        "title": "Data Protection Policy",
        "version": DEFAULT_VERSION,
        "effective_date": DEFAULT_EFFECTIVE_DATE,
        "content": """
<h2>1. Purpose &amp; Scope</h2>
<p>This Data Protection Policy documents the technical and organizational safeguards implemented by <strong>Nexafo Tech Private Limited</strong> for Milk Hub.</p>

<h2>2. Access Control &amp; Authentication</h2>
<ul>
  <li>Role-based access control (<code>admin</code>/<code>author</code> vs. <code>farmer</code>/<code>user</code>) with strict tenant scoping by <code>author_id</code>.</li>
  <li>Password hashing via Werkzeug (<code>scrypt</code>/<code>pbkdf2</code>), minimum length enforcement (10 chars admin, 8 chars farmer), and common-password blocking.</li>
  <li>Rate limiting and account lockouts (5 attempts per IP+credential; 20 global attempts per credential across IPs within 15 minutes) backed by Redis in multi-worker production.</li>
</ul>

<h2>3. Transport, Database &amp; Upload Security</h2>
<ul>
  <li>HTTPS/TLS compatibility with <code>SESSION_COOKIE_SECURE=True</code>, HSTS, CSP, <code>X-Frame-Options: DENY</code>, and <code>X-Content-Type-Options: nosniff</code>.</li>
  <li>Environment-based secrets (<code>SECRET_KEY</code>, <code>DB_PASSWORD</code>, <code>AADHAAR_ENC_KEY</code>) with no hardcoded production fallbacks.</li>
  <li>Parameterized SQL queries throughout to prevent SQL injection; connection pooling for Primary MySQL.</li>
  <li>File uploads validated for extension, size, and image integrity (Pillow <code>verify()</code>) with UUID renaming; macro-enabled spreadsheets (<code>.xlsm</code>) rejected.</li>
</ul>

<h2>4. Backups, Restoration &amp; Employee Access</h2>
<p>Primary MySQL databases are backed up via encrypted dumps (<code>scripts/backup_mysql.sh</code>) using AES-256-CBC with PBKDF2 and retention pruning. Restoration uses the guarded <code>scripts/restore_mysql.sh</code> script. Production access is restricted to authorized personnel on a least-privilege basis.</p>

<h2>5. Monitoring, Incident Response &amp; Breach Procedures</h2>
<p>Security-sensitive events (payouts, advances, KYC reveals, consent records, erasure requests) emit structured <code>SECURITY_AUDIT</code> logs without passwords or secrets. In the event of a confirmed personal data breach, Nexafo Tech follows its incident-response workflow: contain and revoke compromised credentials, preserve logs, assess impact, notify affected dairy-centre Data Fiduciaries, and meet applicable statutory reporting timelines under Indian law (including CERT-In and the Data Protection Board of India where applicable).</p>
""",
    },
    "refund-policy": {
        "title": "Refund and Cancellation Policy",
        "version": DEFAULT_VERSION,
        "effective_date": DEFAULT_EFFECTIVE_DATE,
        "content": """
<h2>1. Current Pricing Model</h2>
<p><strong>Milk Hub</strong> is currently offered <strong>free of charge</strong> during its initial phase. No payment is collected for standard platform access at this time.</p>

<h2>2. Future Subscription Plans</h2>
<p>Nexafo Tech Private Limited plans to introduce paid subscription plans in the future. The following protections apply:</p>
<ul>
  <li><strong>No Retroactive Charges:</strong> Existing free usage will never be billed retroactively.</li>
  <li><strong>Clear Pre-Purchase Disclosure:</strong> Exact pricing, billing cycles, taxes, and renewal terms will be clearly disclosed before any purchase.</li>
  <li><strong>Cancellation:</strong> Customers may cancel a future paid subscription prior to the next billing cycle using the account settings or by contacting <a href="mailto:nexafotechsupport@gmail.com">nexafotechsupport@gmail.com</a>.</li>
  <li><strong>Refund Eligibility:</strong> Specific refund windows and pro-rata terms will be published alongside each subscription plan prior to launch.</li>
  <li><strong>Statutory Rights:</strong> Nothing in this Policy limits non-waivable consumer rights under the Consumer Protection Act, 2019 or other applicable Indian laws.</li>
</ul>
<p><em>No subscription prices are listed here because paid plans have not yet been finalized.</em></p>
""",
    },
    "disclaimer": {
        "title": "Disclaimer",
        "version": DEFAULT_VERSION,
        "effective_date": DEFAULT_EFFECTIVE_DATE,
        "content": """
<h2>1. Digital Management Tool Only</h2>
<p>Milk Hub is a digital record-keeping and management platform provided by Nexafo Tech Private Limited. It does <strong>not</strong> physically test, inspect, or certify milk quality, nor does it physically process or guarantee actual bank/cash payment settlements between dairy centres and farmers.</p>

<h2>2. Accuracy of Data &amp; Calculations</h2>
<ul>
  <li>FAT, SNF, CLR, water, adulteration, and quantity values depend on the accuracy of manual entries or connected AMCU hardware readings.</li>
  <li>Milk rate calculations reflect the rate charts and parameters configured by each dairy collection centre.</li>
  <li>Excel import/export outputs must be independently verified before filing statutory tax returns or executing bulk payouts.</li>
</ul>

<h2>3. Service Availability</h2>
<p>Hosting, internet connectivity, and third-party network interruptions may temporarily affect platform availability. Users should maintain independent backup copies of critical business records and verify financial totals prior to settlement.</p>
""",
    },
    "grievance": {
        "title": "Contact & Grievance Redressal Policy",
        "version": DEFAULT_VERSION,
        "effective_date": DEFAULT_EFFECTIVE_DATE,
        "content": """
<h2>1. Support &amp; Grievance Contact</h2>
<p><strong>Company:</strong> Nexafo Tech Private Limited<br/>
<strong>Support &amp; Grievance Email:</strong> <a href="mailto:nexafotechsupport@gmail.com">nexafotechsupport@gmail.com</a><br/>
<strong>Website:</strong> <em>[ADD OFFICIAL WEBSITE]</em><br/>
<strong>Registered Office:</strong> <em>[ADD REGISTERED OFFICE ADDRESS]</em><br/>
<strong>Grievance Officer:</strong> <em>[ADD GRIEVANCE OFFICER NAME &amp; DESIGNATION]</em></p>

<h2>2. Types of Requests Handled</h2>
<ul>
  <li>Technical support &amp; platform issues</li>
  <li>Account access &amp; closure requests (90-day restricted retention workflow)</li>
  <li>Privacy complaints, data access, correction, and erasure requests</li>
  <li>Security incident &amp; unauthorized access reports</li>
</ul>
<p><em>Note: For disputes regarding milk quantity, FAT/SNF readings, or cash payouts entered by a dairy collection centre, please first contact your dairy centre administrator (who generally acts as the Data Fiduciary for those records).</em></p>

<h2>3. Acknowledgement &amp; Resolution Procedure</h2>
<p>Complaints sent to <a href="mailto:nexafotechsupport@gmail.com">nexafotechsupport@gmail.com</a> or submitted through the in-app privacy request form are logged with a tracking ID, acknowledged promptly (target: within 48 hours), and reviewed for resolution in accordance with timelines prescribed under the Information Technology Act, 2000, applicable IT Rules, and the Digital Personal Data Protection Act, 2023 / Rules, 2025. If unresolved, individuals may escalate to the Grievance Officer and exercise statutory rights before competent Indian authorities.</p>
""",
    },
    "dpa": {
        "title": "Data Processing Agreement (DPA)",
        "version": DEFAULT_VERSION,
        "effective_date": DEFAULT_EFFECTIVE_DATE,
        "content": """
<h2>1. Parties</h2>
<p>This Data Processing Agreement ("DPA") is between:<br/>
<strong>Service Provider / Data Processor:</strong> Nexafo Tech Private Limited, India (<em>[ADD REGISTERED OFFICE ADDRESS]</em>, Email: <a href="mailto:nexafotechsupport@gmail.com">nexafotechsupport@gmail.com</a>)<br/>
<strong>Customer / Data Fiduciary:</strong> <em>[DAIRY COLLECTION CENTRE LEGAL NAME]</em>, <em>[CENTRE ADDRESS]</em>, <em>[AUTHORISED SIGNATORY NAME]</em> ("Centre").</p>

<h2>2. Scope, Nature &amp; Purpose of Processing</h2>
<p>Nexafo Tech processes personal data solely on documented instructions from the Centre to provide Milk Hub: farmer registration, milk collection tracking, quality &amp; rate calculations, feed/advance ledgers, payment records, reporting, passbooks, and technical support.</p>

<h2>3. Categories of Personal Information</h2>
<p>Farmer names, member IDs, phone numbers, optional profile photos/RFID tags, encrypted Aadhaar numbers (last-4 masked), bank account/IFSC details, milk collection and quality entries, feed purchases, advances, payout records, and cattle health records.</p>

<h2>4. Confidentiality &amp; Security Safeguards</h2>
<p>Nexafo Tech restricts access to authorized personnel bound by confidentiality, applies password hashing, role-based tenant isolation, parameterized SQL queries, session/CSRF controls, rate limiting, and encrypted backups as documented in the <a href="/data-protection">Data Protection Policy</a>.</p>

<h2>5. Authorized Subprocessors</h2>
<p>The Centre authorizes use of infrastructure hosting (configured cloud/Zoho WSGI host and MySQL servers), optional Twilio (SMS/WhatsApp, if enabled), and optional Google Gemini API (if enabled). Material changes to subprocessors will be notified in advance.</p>

<h2>6. Breach Notification &amp; Privacy Request Assistance</h2>
<p>Nexafo Tech will notify the Centre without undue delay after becoming aware of a confirmed personal data breach affecting Centre records and will reasonably assist the Centre in responding to individual access, correction, export, and erasure requests under the DPDP Act, 2023.</p>

<h2>7. Data Export, Account Closure &amp; 90-Day Retention</h2>
<p>Upon termination or closure request by an authorized Centre administrator, Nexafo Tech will provide reasonable opportunity to export Centre records, disable ordinary access, and retain eligible data in restricted storage for up to <strong>90 days</strong> before deleting or anonymizing eligible personal data (except data required by law or legal claims). Backup copies expire per the backup retention schedule.</p>

<h2>8. Audit &amp; Compliance Responsibilities</h2>
<p>The Centre warrants that it has a valid legal basis and has provided required notices to farmers whose data it enters into Milk Hub. Nexafo Tech will provide reasonable documentation of its security safeguards upon written request.</p>

<h2>9. Signatures</h2>
<table style="width:100%; border-collapse:collapse; margin-top:16px;">
  <tr>
    <td style="width:50%; padding:12px; border:1px solid #cbd5e1; vertical-align:top;">
      <strong>For Nexafo Tech Private Limited</strong><br/><br/>
      Signature: ___________________________<br/>
      Name: <em>[AUTHORIZED SIGNATORY]</em><br/>
      Title: <em>[DESIGNATION]</em><br/>
      Date: <em>[DATE]</em>
    </td>
    <td style="width:50%; padding:12px; border:1px solid #cbd5e1; vertical-align:top;">
      <strong>For Dairy Collection Centre</strong><br/><br/>
      Signature: ___________________________<br/>
      Name: <em>[CENTRE ADMIN NAME]</em><br/>
      Centre ID: <em>[AUTHOR_ID]</em><br/>
      Date: <em>[DATE]</em>
    </td>
  </tr>
</table>
""",
    },
}
