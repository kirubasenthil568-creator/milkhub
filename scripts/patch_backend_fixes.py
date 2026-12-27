import os
import re

with open("backend/app.py", "r", encoding="utf-8") as f:
    code = f.read()

# 1. Add get_tenant_and_farmer and get_db_connection
helper_target = """def get_admin_tenant_id(author_id=None):
    sess_aid = session.get("author_id")
    if not sess_aid:
        return None, (jsonify(success=False, error="Unauthorized: Active session required"), 401)
    if author_id is not None and str(author_id).strip() != "" and str(author_id).strip() != str(sess_aid):
        return None, (jsonify(success=False, error="Forbidden: Cross-tenant access not permitted"), 403)
    return sess_aid, None"""

helper_replacement = helper_target + """

def get_tenant_and_farmer(user_id=None, author_id=None):
    role = session.get("role")
    sess_aid = session.get("author_id")
    sess_uid = session.get("user_id")

    if not role or (not sess_aid and not sess_uid):
        return None, None, (jsonify(success=False, error="Unauthorized: Active login session required"), 401)

    if role in ("farmer", "user"):
        if author_id is not None and str(author_id).strip() != "" and str(author_id).strip() != str(sess_aid):
            return None, None, (jsonify(success=False, error="Forbidden: Cross-tenant access not permitted"), 403)
        if user_id is not None and str(user_id).strip() != "" and str(user_id).strip() != str(sess_uid):
            return None, None, (jsonify(success=False, error="Forbidden: Cross-user access not permitted"), 403)
        return sess_uid, sess_aid, None

    if role in ("admin", "author"):
        if not sess_aid:
            return None, None, (jsonify(success=False, error="Forbidden: Admin access required"), 403)
        if author_id is not None and str(author_id).strip() != "" and str(author_id).strip() != str(sess_aid):
            return None, None, (jsonify(success=False, error="Forbidden: Cross-tenant access not permitted"), 403)
        target_uid = user_id if (user_id is not None and str(user_id).strip() != "") else sess_uid
        return target_uid, sess_aid, None

    return None, None, (jsonify(success=False, error="Forbidden: Access denied"), 403)

def get_db_connection():
    if not FLASK_DEBUG and not app.debug:
        if not os.environ.get("DB_PASSWORD") and not os.environ.get("DATABASE_URL") and not os.environ.get("MYSQL_URL"):
            raise RuntimeError("DB_PASSWORD environment variable must be set in production mode")
    return get_db()"""

if helper_target in code and "def get_tenant_and_farmer(" not in code:
    code = code.replace(helper_target, helper_replacement, 1)
    print("Added get_tenant_and_farmer and get_db_connection")

# 2. author_signup rate limiting and GET method
signup_target = """@app.route("/author_signup", methods=["POST"])
def author_signup():"""

signup_replacement = """@app.route("/author_signup", methods=["GET", "POST"])
@limiter.limit("3 per hour", methods=["POST"])
def author_signup():
    if request.method == "GET":
        return jsonify(success=True, message="Author signup form"), 200"""

if signup_target in code:
    code = code.replace(signup_target, signup_replacement, 1)
    print("Updated author_signup with GET and rate limit")

# 3. export_accounting XML escaping and CSV formula escaping
acc_target = """            for r in milk_records:
                xml_lines.extend([
                    '        <TALLYMESSAGE xmlns:UDF="TallyUDF">',
                    '          <VOUCHER VCHTYPE="Payment" ACTION="Create" OBJVIEW="Accounting Voucher View">',
                    f'            <DATE>{format_date_tally(r["date"])}</DATE>',
                    f'            <VOUCHERNUMBER>MILK-{r["user_id"]}-{format_date_ref(r["date"])}-{r["shift"]}</VOUCHERNUMBER>',
                    '            <PARTYLEDGERNAME>Milk Purchase</PARTYLEDGERNAME>',
                    '            <ALLLEDGERENTRIES.LIST>',
                    '              <LEDGERNAME>Milk Purchase</LEDGERNAME>',
                    '              <ISDEEMEDPOSITIVE>Yes</ISDEEMEDPOSITIVE>',
                    f'              <AMOUNT>-{r["total_amount"]}</AMOUNT>',
                    '            </ALLLEDGERENTRIES.LIST>',
                    '            <ALLLEDGERENTRIES.LIST>',
                    f'              <LEDGERNAME>Farmer - {r["user_name"]} ({r["user_id"]})</LEDGERNAME>',
                    '              <ISDEEMEDPOSITIVE>No</ISDEEMEDPOSITIVE>',
                    f'              <AMOUNT>{r["total_amount"]}</AMOUNT>',
                    '            </ALLLEDGERENTRIES.LIST>',
                    '          </VOUCHER>',
                    '        </TALLYMESSAGE>'
                ])"""

acc_replacement = """            import html
            def xml_esc(val):
                return html.escape(str(val or ""), quote=True)

            for r in milk_records:
                xml_lines.extend([
                    '        <TALLYMESSAGE xmlns:UDF="TallyUDF">',
                    '          <VOUCHER VCHTYPE="Payment" ACTION="Create" OBJVIEW="Accounting Voucher View">',
                    f'            <DATE>{format_date_tally(r["date"])}</DATE>',
                    f'            <VOUCHERNUMBER>MILK-{xml_esc(r["user_id"])}-{format_date_ref(r["date"])}-{xml_esc(r["shift"])}</VOUCHERNUMBER>',
                    '            <PARTYLEDGERNAME>Milk Purchase</PARTYLEDGERNAME>',
                    '            <ALLLEDGERENTRIES.LIST>',
                    '              <LEDGERNAME>Milk Purchase</LEDGERNAME>',
                    '              <ISDEEMEDPOSITIVE>Yes</ISDEEMEDPOSITIVE>',
                    f'              <AMOUNT>-{r["total_amount"]}</AMOUNT>',
                    '            </ALLLEDGERENTRIES.LIST>',
                    '            <ALLLEDGERENTRIES.LIST>',
                    f'              <LEDGERNAME>Farmer - {xml_esc(r["user_name"])} ({xml_esc(r["user_id"])})</LEDGERNAME>',
                    '              <ISDEEMEDPOSITIVE>No</ISDEEMEDPOSITIVE>',
                    f'              <AMOUNT>{r["total_amount"]}</AMOUNT>',
                    '            </ALLLEDGERENTRIES.LIST>',
                    '          </VOUCHER>',
                    '        </TALLYMESSAGE>'
                ])"""

if acc_target in code:
    code = code.replace(acc_target, acc_replacement, 1)
    print("Updated export_accounting tally XML escaping")

# CSV formula escaping
csv_target = """            rows = []
            for r in milk_records:
                rows.append({
                    "Date": format_date_iso(r["date"]),
                    "Type": "Milk Purchase",
                    "Reference Number": f'MILK-{r["user_id"]}-{format_date_ref(r["date"])}-{r["shift"]}',
                    "Contact Name": f'{r["user_name"]} ({r["user_id"]})',"""

csv_replacement = """            def sanitize_csv_cell(val):
                s = str(val or "")
                if s.startswith(("=", "+", "-", "@")):
                    return "'" + s
                return s

            rows = []
            for r in milk_records:
                rows.append({
                    "Date": format_date_iso(r["date"]),
                    "Type": "Milk Purchase",
                    "Reference Number": sanitize_csv_cell(f'MILK-{r["user_id"]}-{format_date_ref(r["date"])}-{r["shift"]}'),
                    "Contact Name": sanitize_csv_cell(f'{r["user_name"]} ({r["user_id"]})'),"""

if csv_target in code:
    code = code.replace(csv_target, csv_replacement, 1)
    print("Updated export_accounting CSV formula escaping")

with open("backend/app.py", "w", encoding="utf-8") as f:
    f.write(code)
print("Finished patching backend/app.py")
