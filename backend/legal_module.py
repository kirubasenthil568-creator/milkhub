"""
Milk Hub - Legal, Privacy & Compliance Flask Blueprint.
Nexafo Tech Private Limited (India).

Provides:
- Public legal pages: /terms, /privacy, /cookies, /data-protection,
  /refund-policy, /disclaimer, /grievance, /dpa
- Authorized admin compliance dashboard: /legal-admin
- Policy versioning API (draft -> publish; historical versions preserved)
- Immutable append-only legal acceptance API
- Granular withdrawable privacy consent API
- Privacy request management API (access, correction, erasure, grievance, export)
- Account closure workflow with automatic 90-day retention deadline tracking
"""
from datetime import date, datetime, timedelta
from flask import Blueprint, request, jsonify, session, Response
from markupsafe import escape

from legal_documents import DEFAULT_POLICIES, POLICY_CATALOG, DEFAULT_VERSION

legal_bp = Blueprint("legal", __name__)

_ROUTE_TO_TYPE = {
    "/terms": "terms",
    "/privacy": "privacy",
    "/cookies": "cookies",
    "/data-protection": "data-protection",
    "/refund-policy": "refund-policy",
    "/disclaimer": "disclaimer",
    "/grievance": "grievance",
    "/dpa": "dpa",
}

_VALID_POLICY_TYPES = set(DEFAULT_POLICIES.keys())


def _get_db():
    from db_pool import get_primary_connection
    import os
    flask_debug = os.getenv("FLASK_DEBUG", "false").lower() in ("true", "1", "yes")
    return get_primary_connection(flask_debug=flask_debug)


def _is_logged_in():
    return bool(session.get("role") and (session.get("user_id") or session.get("author_id")))


def _is_admin():
    return session.get("role") in ("admin", "author") and bool(session.get("author_id"))


def _current_identity():
    role = str(session.get("role") or "").lower()
    author_id = session.get("author_id")
    user_id = session.get("user_id") if role in ("farmer", "user") else author_id
    norm_role = "admin" if role in ("admin", "author") else "farmer"
    return user_id, norm_role, author_id


def ensure_legal_tables(cur):
    """Idempotently create the 5 legal & compliance tables (safe to run repeatedly)."""
    cur.execute("""
        CREATE TABLE IF NOT EXISTS `legal_policies` (
          `id` INT NOT NULL AUTO_INCREMENT,
          `policy_type` VARCHAR(40) NOT NULL,
          `version` VARCHAR(32) NOT NULL,
          `title` VARCHAR(200) NOT NULL,
          `content` LONGTEXT NOT NULL,
          `effective_date` DATE NOT NULL,
          `published` TINYINT(1) NOT NULL DEFAULT 0,
          `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
          PRIMARY KEY (`id`),
          UNIQUE KEY `idx_policy_type_version` (`policy_type`, `version`),
          KEY `idx_policy_published` (`policy_type`, `published`, `effective_date`)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS `legal_acceptances` (
          `id` INT NOT NULL AUTO_INCREMENT,
          `user_id` VARCHAR(64) NOT NULL,
          `user_role` VARCHAR(20) NOT NULL DEFAULT 'farmer',
          `centre_id` VARCHAR(20) DEFAULT NULL,
          `policy_type` VARCHAR(40) NOT NULL,
          `policy_version` VARCHAR(32) NOT NULL,
          `ip_address` VARCHAR(64) DEFAULT NULL,
          `accepted_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
          PRIMARY KEY (`id`),
          KEY `idx_acceptances_user` (`user_id`, `policy_type`),
          KEY `idx_acceptances_centre` (`centre_id`, `accepted_at`)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS `privacy_consents` (
          `id` INT NOT NULL AUTO_INCREMENT,
          `user_id` VARCHAR(64) NOT NULL,
          `user_role` VARCHAR(20) NOT NULL DEFAULT 'farmer',
          `centre_id` VARCHAR(20) DEFAULT NULL,
          `consent_type` VARCHAR(64) NOT NULL,
          `purpose` VARCHAR(255) NOT NULL,
          `policy_version` VARCHAR(32) NOT NULL,
          `consent_status` ENUM('GRANTED', 'WITHDRAWN') NOT NULL DEFAULT 'GRANTED',
          `consent_timestamp` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
          `withdrawn_at` TIMESTAMP NULL DEFAULT NULL,
          PRIMARY KEY (`id`),
          KEY `idx_consents_user_type` (`user_id`, `consent_type`, `consent_status`),
          KEY `idx_consents_centre` (`centre_id`)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS `privacy_requests` (
          `id` INT NOT NULL AUTO_INCREMENT,
          `user_id` VARCHAR(64) NOT NULL,
          `user_role` VARCHAR(20) NOT NULL DEFAULT 'farmer',
          `centre_id` VARCHAR(20) DEFAULT NULL,
          `request_type` ENUM('ACCESS', 'CORRECTION', 'ERASURE', 'GRIEVANCE', 'EXPORT') NOT NULL,
          `details` VARCHAR(1000) DEFAULT NULL,
          `request_status` ENUM('PENDING', 'IN_PROGRESS', 'COMPLETED', 'REJECTED') NOT NULL DEFAULT 'PENDING',
          `resolution_note` VARCHAR(1000) DEFAULT NULL,
          `request_date` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
          `completed_at` TIMESTAMP NULL DEFAULT NULL,
          PRIMARY KEY (`id`),
          KEY `idx_privacy_req_centre` (`centre_id`, `request_status`),
          KEY `idx_privacy_req_user` (`user_id`, `request_date`)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS `account_closure_requests` (
          `id` INT NOT NULL AUTO_INCREMENT,
          `centre_id` VARCHAR(20) NOT NULL,
          `requested_by` VARCHAR(64) NOT NULL,
          `reason` VARCHAR(500) DEFAULT NULL,
          `request_date` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
          `closure_date` DATE NOT NULL,
          `retention_deadline` DATE NOT NULL,
          `deletion_status` ENUM('PENDING_EXPORT', 'RESTRICTED_RETENTION', 'ELIGIBLE_FOR_DELETION', 'COMPLETED') NOT NULL DEFAULT 'RESTRICTED_RETENTION',
          `deletion_notes` VARCHAR(1000) DEFAULT NULL,
          `completed_at` TIMESTAMP NULL DEFAULT NULL,
          PRIMARY KEY (`id`),
          KEY `idx_closure_centre` (`centre_id`, `deletion_status`),
          KEY `idx_closure_deadline` (`retention_deadline`, `deletion_status`)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
    """)


def _get_published_policy(policy_type):
    """Fetch latest published policy from MySQL, falling back to bundled default."""
    default_doc = DEFAULT_POLICIES[policy_type]
    con = None
    cur = None
    try:
        con = _get_db()
        cur = con.cursor(dictionary=True)
        ensure_legal_tables(cur)
        cur.execute("""
            SELECT id, policy_type, version, title, content, effective_date, created_at
            FROM legal_policies
            WHERE policy_type=%s AND published=1
            ORDER BY effective_date DESC, id DESC
            LIMIT 1
        """, (policy_type,))
        row = cur.fetchone()
        if row:
            return {
                "policy_type": row["policy_type"],
                "title": row["title"],
                "version": row["version"],
                "content": row["content"],
                "effective_date": str(row["effective_date"]),
                "updated_at": str(row["created_at"])[:10] if row.get("created_at") else str(row["effective_date"]),
                "is_custom": True,
            }
    except Exception:
        pass
    finally:
        if cur:
            cur.close()
        if con:
            con.close()

    return {
        "policy_type": policy_type,
        "title": default_doc["title"],
        "version": default_doc["version"],
        "content": default_doc["content"],
        "effective_date": default_doc["effective_date"],
        "updated_at": default_doc["effective_date"],
        "is_custom": False,
    }


def _plain_to_safe_html(text):
    """Escape admin-entered policy text to prevent stored XSS."""
    paragraphs = [p.strip() for p in str(text or "").split("\n\n") if p.strip()]
    return "\n".join(f"<p>{escape(p).replace(chr(10), '<br/>')}</p>" for p in paragraphs)


def _render_policy_page(doc):
    nav_links = "".join(
        f'<a href="{path}" class="{"active" if ptype == doc["policy_type"] else ""}">{escape(label)}</a>'
        for ptype, path, label in POLICY_CATALOG
    )
    body_html = doc["content"] if not doc.get("is_custom") else _plain_to_safe_html(doc["content"])
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{escape(doc["title"])} — Milk Hub Legal</title>
  <style>
    :root {{ --brand: #174A3A; --brand-light: #e8f2ee; --text: #1e293b; --muted: #64748b; --border: #e2e8f0; --bg: #f8fafc; }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, Roboto, sans-serif; background: var(--bg); color: var(--text); line-height: 1.65; }}
    header {{ background: var(--brand); color: #fff; padding: 16px 24px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; }}
    header a {{ color: #fff; text-decoration: none; font-weight: 600; }}
    .brand {{ font-size: 1.15rem; font-weight: 700; letter-spacing: -0.01em; }}
    .header-actions a {{ font-size: 0.88rem; padding: 6px 12px; border: 1px solid rgba(255,255,255,0.35); border-radius: 6px; margin-left: 8px; }}
    .layout {{ max-width: 1120px; margin: 28px auto; padding: 0 18px; display: grid; grid-template-columns: 240px 1fr; gap: 24px; }}
    nav {{ background: #fff; border: 1px solid var(--border); border-radius: 10px; padding: 14px; height: fit-content; position: sticky; top: 18px; }}
    nav h3 {{ margin: 0 0 10px 8px; font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); }}
    nav a {{ display: block; padding: 8px 10px; border-radius: 6px; color: var(--text); text-decoration: none; font-size: 0.9rem; margin-bottom: 2px; }}
    nav a:hover {{ background: var(--bg); }}
    nav a.active {{ background: var(--brand-light); color: var(--brand); font-weight: 600; }}
    main {{ background: #fff; border: 1px solid var(--border); border-radius: 12px; padding: 32px 36px; }}
    h1 {{ margin: 0 0 10px 0; color: var(--brand); font-size: 1.75rem; }}
    h2 {{ margin: 26px 0 8px 0; font-size: 1.12rem; color: #0f172a; border-bottom: 1px solid var(--border); padding-bottom: 6px; }}
    .meta {{ display: flex; flex-wrap: wrap; gap: 16px; font-size: 0.85rem; color: var(--muted); margin-bottom: 22px; padding: 10px 14px; background: var(--bg); border-radius: 8px; border: 1px solid var(--border); }}
    .meta strong {{ color: var(--text); }}
    .notice {{ margin-top: 28px; padding: 14px 16px; background: #fffbeb; border: 1px solid #fde68a; border-radius: 8px; font-size: 0.86rem; color: #92400e; }}
    footer {{ max-width: 1120px; margin: 24px auto 40px auto; padding: 0 18px; text-align: center; font-size: 0.84rem; color: var(--muted); }}
    footer a {{ color: var(--brand); text-decoration: none; margin: 0 8px; }}
    .print-btn {{ background: var(--brand); color: #fff; border: none; border-radius: 6px; padding: 6px 12px; font-size: 0.84rem; cursor: pointer; margin-left: auto; }}
    @media (max-width: 820px) {{ .layout {{ grid-template-columns: 1fr; }} nav {{ position: static; }} main {{ padding: 22px 18px; }} }}
    @media print {{ header, nav, .print-btn, footer {{ display: none !important; }} .layout {{ display: block; margin: 0; padding: 0; }} main {{ border: none; padding: 0; }} }}
  </style>
</head>
<body>
  <header>
    <a href="/" class="brand">Milk Hub — Legal &amp; Compliance</a>
    <div class="header-actions">
      <a href="/">Sign In</a>
      <a href="/author_signup.html">Create Account</a>
    </div>
  </header>
  <div class="layout">
    <nav aria-label="Legal documents">
      <h3>Legal Policies</h3>
      {nav_links}
    </nav>
    <main>
      <div style="display:flex; align-items:center; gap:12px; flex-wrap:wrap;">
        <h1>{escape(doc["title"])}</h1>
        <button class="print-btn" type="button" onclick="window.print()">Print / Save PDF</button>
      </div>
      <div class="meta">
        <span><strong>Version:</strong> {escape(doc["version"])}</span>
        <span><strong>Effective Date:</strong> {escape(doc["effective_date"])}</span>
        <span><strong>Last Updated:</strong> {escape(doc["updated_at"])}</span>
        <span><strong>Operator:</strong> Nexafo Tech Private Limited (India)</span>
      </div>
      {body_html}
      <div class="notice">
        <strong>Legal Review Notice:</strong> This policy document is provided as a structured operational draft under Indian law (including the DPDP Act, 2023, DPDP Rules, 2025, IT Act, 2000, and Consumer Protection Act, 2019 where applicable). Placeholders in brackets must be completed and reviewed by qualified Indian legal counsel prior to commercial launch.
      </div>
    </main>
  </div>
  <footer>
    &copy; {date.today().year} Nexafo Tech Private Limited &middot; Milk Hub &middot;
    <a href="/terms">Terms</a>
    <a href="/privacy">Privacy</a>
    <a href="/cookies">Cookies</a>
    <a href="/data-protection">Data Protection</a>
    <a href="/refund-policy">Refunds</a>
    <a href="/disclaimer">Disclaimer</a>
    <a href="/grievance">Grievance</a>
    <a href="/dpa">DPA</a>
  </footer>
</body>
</html>"""
    return Response(html, mimetype="text/html")


# --------------------------------------------------------------
# PUBLIC LEGAL PAGE ROUTES
# --------------------------------------------------------------
@legal_bp.route("/terms", methods=["GET"])
@legal_bp.route("/privacy", methods=["GET"])
@legal_bp.route("/cookies", methods=["GET"])
@legal_bp.route("/data-protection", methods=["GET"])
@legal_bp.route("/refund-policy", methods=["GET"])
@legal_bp.route("/disclaimer", methods=["GET"])
@legal_bp.route("/grievance", methods=["GET"])
@legal_bp.route("/dpa", methods=["GET"])
def view_legal_page():
    policy_type = _ROUTE_TO_TYPE.get(request.path, "terms")
    doc = _get_published_policy(policy_type)
    return _render_policy_page(doc)


@legal_bp.route("/legal-admin", methods=["GET"])
def legal_admin_page():
    if not _is_admin():
        return Response("<h2>403 Forbidden: Authorized centre administrator login required.</h2><p><a href='/'>Sign In</a></p>", status=403, mimetype="text/html")
    html = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Legal &amp; Compliance Dashboard — Milk Hub</title>
  <style>
    body { margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, sans-serif; background: #f1f5f9; color: #0f172a; }
    header { background: #174A3A; color: #fff; padding: 14px 24px; display: flex; justify-content: space-between; align-items: center; }
    header a { color: #fff; text-decoration: none; font-size: 0.9rem; margin-left: 14px; }
    main { max-width: 1180px; margin: 24px auto; padding: 0 16px; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 16px; margin-bottom: 20px; }
    .card { background: #fff; border: 1px solid #e2e8f0; border-radius: 10px; padding: 18px; margin-bottom: 18px; }
    h2 { margin: 0 0 12px 0; font-size: 1.05rem; color: #174A3A; }
    table { width: 100%; border-collapse: collapse; font-size: 0.85rem; }
    th, td { text-align: left; padding: 8px; border-bottom: 1px solid #e2e8f0; }
    th { background: #f8fafc; font-weight: 600; }
    button { background: #174A3A; color: #fff; border: none; border-radius: 6px; padding: 7px 12px; cursor: pointer; font-size: 0.84rem; }
    input, select, textarea { width: 100%; padding: 8px; border: 1px solid #cbd5e1; border-radius: 6px; margin-bottom: 8px; font-family: inherit; }
  </style>
</head>
<body>
  <header>
    <strong>Milk Hub — Legal &amp; Compliance Admin</strong>
    <div><a href="/author.html">Back to Dashboard</a><a href="/terms">View Policies</a></div>
  </header>
  <main>
    <div class="card">
      <h2>Create / Publish Policy Version</h2>
      <form id="policyForm">
        <div class="grid">
          <div>
            <label>Policy Type</label>
            <select id="pType">
              <option value="terms">Terms &amp; Conditions</option>
              <option value="privacy">Privacy Policy</option>
              <option value="cookies">Cookie Policy</option>
              <option value="data-protection">Data Protection Policy</option>
              <option value="refund-policy">Refund &amp; Cancellation</option>
              <option value="disclaimer">Disclaimer</option>
              <option value="grievance">Grievance Policy</option>
              <option value="dpa">Data Processing Agreement</option>
            </select>
          </div>
          <div><label>Version (e.g. 1.1)</label><input id="pVersion" required placeholder="1.1" /></div>
          <div><label>Effective Date</label><input id="pDate" type="date" required /></div>
        </div>
        <label>Title</label><input id="pTitle" required placeholder="Updated Terms and Conditions" />
        <label>Content (plain text; HTML is safely escaped)</label><textarea id="pContent" rows="5" required></textarea>
        <button type="submit">Save Draft Policy</button>
        <button type="button" id="exportBtn" style="margin-left:8px; background:#0f766e;">Export Compliance JSON</button>
      </form>
      <div id="pMsg" style="margin-top:8px; font-size:0.85rem;"></div>
    </div>

    <div class="card">
      <h2>Account Closure &amp; 90-Day Retention Tracker</h2>
      <div id="closuresBox">Loading...</div>
    </div>

    <div class="card">
      <h2>Privacy Requests (Centre-Scoped)</h2>
      <div id="requestsBox">Loading...</div>
    </div>

    <div class="card">
      <h2>Immutable Policy Acceptance Records</h2>
      <div id="acceptancesBox">Loading...</div>
    </div>

    <div class="card">
      <h2>Policy Version History</h2>
      <div id="policiesBox">Loading...</div>
    </div>
  </main>
  <script>
    function esc(s){ const d = document.createElement('div'); d.textContent = s == null ? '' : String(s); return d.innerHTML; }
    async function loadAll(){
      const [pol, acc, req, clo] = await Promise.all([
        fetch('/api/admin/legal/policies', {credentials:'include'}).then(r=>r.json()),
        fetch('/api/admin/legal/acceptances', {credentials:'include'}).then(r=>r.json()),
        fetch('/api/admin/legal/privacy-requests', {credentials:'include'}).then(r=>r.json()),
        fetch('/api/admin/legal/closures', {credentials:'include'}).then(r=>r.json())
      ]);
      document.getElementById('policiesBox').innerHTML = (pol.policies && pol.policies.length)
        ? '<table><tr><th>Type</th><th>Version</th><th>Title</th><th>Effective</th><th>Status</th><th>Action</th></tr>' +
          pol.policies.map(p=>`<tr><td>${esc(p.policy_type)}</td><td>${esc(p.version)}</td><td>${esc(p.title)}</td><td>${esc(p.effective_date)}</td><td>${p.published?'Published':'Draft'}</td><td>${p.published?'—':`<button onclick="publishPolicy(${p.id})">Publish</button>`}</td></tr>`).join('') + '</table>'
        : '<p>No custom policy versions yet (bundled v1.0 defaults are active).</p>';

      document.getElementById('acceptancesBox').innerHTML = (acc.acceptances && acc.acceptances.length)
        ? '<table><tr><th>User</th><th>Role</th><th>Policy</th><th>Version</th><th>Accepted At</th></tr>' +
          acc.acceptances.map(a=>`<tr><td>${esc(a.user_id)}</td><td>${esc(a.user_role)}</td><td>${esc(a.policy_type)}</td><td>${esc(a.policy_version)}</td><td>${esc(a.accepted_at)}</td></tr>`).join('') + '</table>'
        : '<p>No acceptance records yet.</p>';

      document.getElementById('requestsBox').innerHTML = (req.requests && req.requests.length)
        ? '<table><tr><th>ID</th><th>User</th><th>Type</th><th>Status</th><th>Requested</th></tr>' +
          req.requests.map(r=>`<tr><td>#${esc(r.id)}</td><td>${esc(r.user_id)}</td><td>${esc(r.request_type)}</td><td>${esc(r.request_status)}</td><td>${esc(r.request_date)}</td></tr>`).join('') + '</table>'
        : '<p>No privacy requests submitted yet.</p>';

      document.getElementById('closuresBox').innerHTML = (clo.closures && clo.closures.length)
        ? '<table><tr><th>Centre</th><th>Closure Date</th><th>90-Day Deadline</th><th>Status</th></tr>' +
          clo.closures.map(c=>`<tr><td>${esc(c.centre_id)}</td><td>${esc(c.closure_date)}</td><td>${esc(c.retention_deadline)}</td><td>${esc(c.deletion_status)}</td></tr>`).join('') + '</table>'
        : '<p>No account closure requests.</p>';
    }
    async function publishPolicy(id){
      const r = await fetch(`/api/admin/legal/policies/${id}/publish`, {method:'POST', credentials:'include', headers:{'X-Requested-With':'XMLHttpRequest'}});
      const d = await r.json();
      document.getElementById('pMsg').textContent = d.message || d.error || 'Updated';
      loadAll();
    }
    document.getElementById('policyForm').addEventListener('submit', async (e)=>{
      e.preventDefault();
      const r = await fetch('/api/admin/legal/policies', {
        method:'POST', credentials:'include',
        headers:{'Content-Type':'application/json','X-Requested-With':'XMLHttpRequest'},
        body: JSON.stringify({
          policy_type: document.getElementById('pType').value,
          version: document.getElementById('pVersion').value.trim(),
          title: document.getElementById('pTitle').value.trim(),
          effective_date: document.getElementById('pDate').value,
          content: document.getElementById('pContent').value.trim()
        })
      });
      const d = await r.json();
      document.getElementById('pMsg').textContent = d.message || d.error || 'Saved';
      if (d.success) { e.target.reset(); loadAll(); }
    });
    document.getElementById('exportBtn').addEventListener('click', ()=>{ window.location.href = '/api/admin/legal/export'; });
    loadAll();
  </script>
</body>
</html>"""
    return Response(html, mimetype="text/html")


# --------------------------------------------------------------
# PUBLIC POLICY JSON API
# --------------------------------------------------------------
@legal_bp.route("/api/legal/policies/<policy_type>", methods=["GET"])
def api_get_public_policy(policy_type):
    if policy_type not in _VALID_POLICY_TYPES:
        return jsonify(success=False, error="Policy type not found"), 404
    return jsonify(success=True, policy=_get_published_policy(policy_type))


# --------------------------------------------------------------
# AUTHENTICATED USER / ADMIN ACCEPTANCE & CONSENT APIS
# --------------------------------------------------------------
def record_acceptance_in_tx(cur, user_id, user_role, centre_id, policy_type, policy_version, ip_address=None):
    ensure_legal_tables(cur)
    cur.execute("""
        INSERT INTO legal_acceptances (user_id, user_role, centre_id, policy_type, policy_version, ip_address)
        VALUES (%s, %s, %s, %s, %s, %s)
    """, (str(user_id), str(user_role), centre_id, str(policy_type), str(policy_version), ip_address))


@legal_bp.route("/api/legal/accept", methods=["POST"])
def api_legal_accept():
    if not _is_logged_in():
        return jsonify(success=False, error="Unauthorized"), 401
    data = request.get_json(silent=True) or {}
    policy_type = str(data.get("policy_type") or "").strip().lower()
    if policy_type not in _VALID_POLICY_TYPES:
        return jsonify(success=False, error="Invalid policy_type"), 400
    version = str(data.get("policy_version") or DEFAULT_VERSION).strip()[:32]
    uid, norm_role, centre_id = _current_identity()

    con = _get_db()
    cur = con.cursor()
    try:
        record_acceptance_in_tx(cur, uid, norm_role, centre_id, policy_type, version, request.remote_addr)
        con.commit()
        return jsonify(success=True, message="Acceptance recorded", policy_type=policy_type, policy_version=version)
    finally:
        cur.close()
        con.close()


@legal_bp.route("/api/legal/acceptances/me", methods=["GET"])
def api_legal_my_acceptances():
    if not _is_logged_in():
        return jsonify(success=False, error="Unauthorized"), 401
    uid, norm_role, _ = _current_identity()
    con = _get_db()
    cur = con.cursor(dictionary=True)
    try:
        ensure_legal_tables(cur)
        cur.execute("""
            SELECT id, policy_type, policy_version, accepted_at
            FROM legal_acceptances
            WHERE user_id=%s AND user_role=%s
            ORDER BY id DESC
        """, (str(uid), norm_role))
        return jsonify(success=True, acceptances=cur.fetchall())
    finally:
        cur.close()
        con.close()


@legal_bp.route("/api/legal/consents", methods=["GET", "POST"])
def api_legal_consents():
    if not _is_logged_in():
        return jsonify(success=False, error="Unauthorized"), 401
    uid, norm_role, centre_id = _current_identity()
    con = _get_db()
    cur = con.cursor(dictionary=True)
    try:
        ensure_legal_tables(cur)
        if request.method == "GET":
            cur.execute("""
                SELECT id, consent_type, purpose, policy_version, consent_status, consent_timestamp, withdrawn_at
                FROM privacy_consents
                WHERE user_id=%s AND user_role=%s
                ORDER BY id DESC
            """, (str(uid), norm_role))
            return jsonify(success=True, consents=cur.fetchall())

        data = request.get_json(silent=True) or {}
        consent_type = str(data.get("consent_type") or "").strip()[:64]
        purpose = str(data.get("purpose") or "").strip()[:255]
        version = str(data.get("policy_version") or DEFAULT_VERSION).strip()[:32]
        if not consent_type or not purpose:
            return jsonify(success=False, error="consent_type and purpose are required"), 400
        status = "GRANTED" if data.get("granted", True) else "WITHDRAWN"
        cur.execute("""
            INSERT INTO privacy_consents (user_id, user_role, centre_id, consent_type, purpose, policy_version, consent_status, withdrawn_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (str(uid), norm_role, centre_id, consent_type, purpose, version, status, datetime.utcnow() if status == "WITHDRAWN" else None))
        con.commit()
        return jsonify(success=True, id=cur.lastrowid, consent_status=status)
    finally:
        cur.close()
        con.close()


@legal_bp.route("/api/legal/consents/<int:consent_id>/withdraw", methods=["POST"])
def api_legal_withdraw_consent(consent_id):
    if not _is_logged_in():
        return jsonify(success=False, error="Unauthorized"), 401
    uid, norm_role, _ = _current_identity()
    con = _get_db()
    cur = con.cursor()
    try:
        ensure_legal_tables(cur)
        cur.execute("""
            UPDATE privacy_consents
            SET consent_status='WITHDRAWN', withdrawn_at=NOW()
            WHERE id=%s AND user_id=%s AND user_role=%s
        """, (consent_id, str(uid), norm_role))
        con.commit()
        if cur.rowcount == 0:
            return jsonify(success=False, error="Consent record not found"), 404
        return jsonify(success=True, message="Consent withdrawn")
    finally:
        cur.close()
        con.close()


@legal_bp.route("/api/legal/privacy-requests", methods=["GET", "POST"])
def api_legal_privacy_requests():
    if not _is_logged_in():
        return jsonify(success=False, error="Unauthorized"), 401
    uid, norm_role, centre_id = _current_identity()
    con = _get_db()
    cur = con.cursor(dictionary=True)
    try:
        ensure_legal_tables(cur)
        if request.method == "GET":
            cur.execute("""
                SELECT id, request_type, details, request_status, resolution_note, request_date, completed_at
                FROM privacy_requests
                WHERE user_id=%s AND user_role=%s
                ORDER BY id DESC
            """, (str(uid), norm_role))
            return jsonify(success=True, requests=cur.fetchall())

        data = request.get_json(silent=True) or {}
        req_type = str(data.get("request_type") or "").strip().upper()
        if req_type not in ("ACCESS", "CORRECTION", "ERASURE", "GRIEVANCE", "EXPORT"):
            return jsonify(success=False, error="Invalid request_type"), 400
        details = str(data.get("details") or "").strip()[:1000]
        cur.execute("""
            INSERT INTO privacy_requests (user_id, user_role, centre_id, request_type, details, request_status)
            VALUES (%s, %s, %s, %s, %s, 'PENDING')
        """, (str(uid), norm_role, centre_id, req_type, details or None))
        con.commit()
        return jsonify(success=True, id=cur.lastrowid, request_status="PENDING"), 201
    finally:
        cur.close()
        con.close()


@legal_bp.route("/api/legal/account-closure", methods=["POST"])
def api_legal_request_closure():
    if not _is_admin():
        return jsonify(success=False, error="Forbidden: Centre administrator access required"), 403
    author_id = session.get("author_id")
    data = request.get_json(silent=True) or {}
    reason = str(data.get("reason") or "").strip()[:500]
    closure_date = date.today()
    retention_deadline = closure_date + timedelta(days=90)

    con = _get_db()
    cur = con.cursor()
    try:
        ensure_legal_tables(cur)
        cur.execute("""
            INSERT INTO account_closure_requests
                (centre_id, requested_by, reason, closure_date, retention_deadline, deletion_status)
            VALUES (%s, %s, %s, %s, %s, 'RESTRICTED_RETENTION')
        """, (author_id, author_id, reason or None, closure_date, retention_deadline))
        con.commit()
        return jsonify(
            success=True,
            id=cur.lastrowid,
            closure_date=str(closure_date),
            retention_deadline=str(retention_deadline),
            deletion_status="RESTRICTED_RETENTION",
            message="Account closure request recorded. Eligible data will be retained in restricted storage for 90 days before deletion/anonymization."
        ), 202
    finally:
        cur.close()
        con.close()


# --------------------------------------------------------------
# AUTHORIZED ADMIN LEGAL & COMPLIANCE APIS
# --------------------------------------------------------------
@legal_bp.route("/api/admin/legal/policies", methods=["GET", "POST"])
def api_admin_legal_policies():
    if not _is_admin():
        return jsonify(success=False, error="Forbidden: Admin access required"), 403
    con = _get_db()
    cur = con.cursor(dictionary=True)
    try:
        ensure_legal_tables(cur)
        if request.method == "GET":
            cur.execute("""
                SELECT id, policy_type, version, title, effective_date, published, created_at
                FROM legal_policies
                ORDER BY policy_type, id DESC
            """)
            return jsonify(success=True, policies=cur.fetchall())

        data = request.get_json(silent=True) or {}
        policy_type = str(data.get("policy_type") or "").strip().lower()
        version = str(data.get("version") or "").strip()[:32]
        title = str(data.get("title") or "").strip()[:200]
        content = str(data.get("content") or "").strip()
        effective_date = str(data.get("effective_date") or "").strip()

        if policy_type not in _VALID_POLICY_TYPES:
            return jsonify(success=False, error="Invalid policy_type"), 400
        if not all([version, title, content, effective_date]):
            return jsonify(success=False, error="version, title, content, and effective_date are required"), 400

        cur.execute("""
            INSERT INTO legal_policies (policy_type, version, title, content, effective_date, published)
            VALUES (%s, %s, %s, %s, %s, 0)
        """, (policy_type, version, title, content, effective_date))
        con.commit()
        return jsonify(success=True, id=cur.lastrowid, message="Draft policy version saved"), 201
    finally:
        cur.close()
        con.close()


@legal_bp.route("/api/admin/legal/policies/<int:policy_id>/publish", methods=["POST"])
def api_admin_publish_policy(policy_id):
    if not _is_admin():
        return jsonify(success=False, error="Forbidden: Admin access required"), 403
    con = _get_db()
    cur = con.cursor()
    try:
        ensure_legal_tables(cur)
        cur.execute("UPDATE legal_policies SET published=1 WHERE id=%s", (policy_id,))
        con.commit()
        if cur.rowcount == 0:
            return jsonify(success=False, error="Policy not found"), 404
        return jsonify(success=True, message="Policy version published")
    finally:
        cur.close()
        con.close()


@legal_bp.route("/api/admin/legal/acceptances", methods=["GET"])
def api_admin_legal_acceptances():
    if not _is_admin():
        return jsonify(success=False, error="Forbidden: Admin access required"), 403
    centre_id = session.get("author_id")
    con = _get_db()
    cur = con.cursor(dictionary=True)
    try:
        ensure_legal_tables(cur)
        cur.execute("""
            SELECT id, user_id, user_role, policy_type, policy_version, accepted_at
            FROM legal_acceptances
            WHERE centre_id=%s
            ORDER BY id DESC
            LIMIT 500
        """, (centre_id,))
        return jsonify(success=True, acceptances=cur.fetchall())
    finally:
        cur.close()
        con.close()


@legal_bp.route("/api/admin/legal/privacy-requests", methods=["GET"])
def api_admin_privacy_requests():
    if not _is_admin():
        return jsonify(success=False, error="Forbidden: Admin access required"), 403
    centre_id = session.get("author_id")
    con = _get_db()
    cur = con.cursor(dictionary=True)
    try:
        ensure_legal_tables(cur)
        cur.execute("""
            SELECT id, user_id, user_role, request_type, details, request_status, resolution_note, request_date, completed_at
            FROM privacy_requests
            WHERE centre_id=%s
            ORDER BY id DESC
            LIMIT 500
        """, (centre_id,))
        return jsonify(success=True, requests=cur.fetchall())
    finally:
        cur.close()
        con.close()


@legal_bp.route("/api/admin/legal/privacy-requests/<int:req_id>", methods=["PUT"])
def api_admin_update_privacy_request(req_id):
    if not _is_admin():
        return jsonify(success=False, error="Forbidden: Admin access required"), 403
    centre_id = session.get("author_id")
    data = request.get_json(silent=True) or {}
    status = str(data.get("request_status") or "").strip().upper()
    if status not in ("PENDING", "IN_PROGRESS", "COMPLETED", "REJECTED"):
        return jsonify(success=False, error="Invalid request_status"), 400
    note = str(data.get("resolution_note") or "").strip()[:1000]
    con = _get_db()
    cur = con.cursor()
    try:
        ensure_legal_tables(cur)
        cur.execute("""
            UPDATE privacy_requests
            SET request_status=%s, resolution_note=%s, completed_at=%s
            WHERE id=%s AND centre_id=%s
        """, (status, note or None, datetime.utcnow() if status in ("COMPLETED", "REJECTED") else None, req_id, centre_id))
        con.commit()
        if cur.rowcount == 0:
            return jsonify(success=False, error="Privacy request not found"), 404
        return jsonify(success=True, message="Privacy request updated")
    finally:
        cur.close()
        con.close()


@legal_bp.route("/api/admin/legal/closures", methods=["GET"])
def api_admin_closures():
    if not _is_admin():
        return jsonify(success=False, error="Forbidden: Admin access required"), 403
    centre_id = session.get("author_id")
    con = _get_db()
    cur = con.cursor(dictionary=True)
    try:
        ensure_legal_tables(cur)
        cur.execute("""
            SELECT id, centre_id, requested_by, reason, request_date, closure_date, retention_deadline, deletion_status, deletion_notes, completed_at
            FROM account_closure_requests
            WHERE centre_id=%s
            ORDER BY id DESC
        """, (centre_id,))
        return jsonify(success=True, closures=cur.fetchall())
    finally:
        cur.close()
        con.close()


@legal_bp.route("/api/admin/legal/closures/<int:req_id>/complete-deletion", methods=["POST"])
def api_admin_complete_closure_deletion(req_id):
    if not _is_admin():
        return jsonify(success=False, error="Forbidden: Admin access required"), 403
    centre_id = session.get("author_id")
    data = request.get_json(silent=True) or {}
    notes = str(data.get("deletion_notes") or "Eligible personal data anonymized; statutory records retained.").strip()[:1000]
    con = _get_db()
    cur = con.cursor(dictionary=True)
    try:
        ensure_legal_tables(cur)
        cur.execute("SELECT id, retention_deadline, deletion_status FROM account_closure_requests WHERE id=%s AND centre_id=%s", (req_id, centre_id))
        row = cur.fetchone()
        if not row:
            return jsonify(success=False, error="Closure request not found"), 404
        if date.today() < row["retention_deadline"]:
            return jsonify(success=False, error=f"Cannot complete deletion before 90-day retention deadline ({row['retention_deadline']})"), 400
        cur.execute("""
            UPDATE account_closure_requests
            SET deletion_status='COMPLETED', deletion_notes=%s, completed_at=NOW()
            WHERE id=%s AND centre_id=%s
        """, (notes, req_id, centre_id))
        con.commit()
        return jsonify(success=True, message="Eligible deletion recorded")
    finally:
        cur.close()
        con.close()


@legal_bp.route("/api/admin/legal/export", methods=["GET"])
def api_admin_legal_export():
    if not _is_admin():
        return jsonify(success=False, error="Forbidden: Admin access required"), 403
    centre_id = session.get("author_id")
    con = _get_db()
    cur = con.cursor(dictionary=True)
    try:
        ensure_legal_tables(cur)
        cur.execute("SELECT id, user_id, user_role, policy_type, policy_version, accepted_at FROM legal_acceptances WHERE centre_id=%s ORDER BY id DESC", (centre_id,))
        acceptances = cur.fetchall()
        cur.execute("SELECT id, user_id, request_type, request_status, request_date, completed_at FROM privacy_requests WHERE centre_id=%s ORDER BY id DESC", (centre_id,))
        requests_list = cur.fetchall()
        cur.execute("SELECT id, centre_id, closure_date, retention_deadline, deletion_status, completed_at FROM account_closure_requests WHERE centre_id=%s ORDER BY id DESC", (centre_id,))
        closures = cur.fetchall()
        return jsonify(success=True, exported_at=datetime.utcnow().isoformat() + "Z", centre_id=centre_id, acceptances=acceptances, privacy_requests=requests_list, closures=closures)
    finally:
        cur.close()
        con.close()
