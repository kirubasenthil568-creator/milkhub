import os
import sys
import datetime
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, "backend")
import app

base_url = "http://127.0.0.1:5000"
artifact_dir = r"C:\Users\kirub\.gemini\antigravity\brain\4f2ac092-1ae9-4955-8005-a7aac9a37e79"
os.makedirs(artifact_dir, exist_ok=True)

today_str = datetime.date.today().isoformat()
con = app.get_db()
cur = con.cursor(dictionary=True)
cur.execute("SELECT id FROM milk_records WHERE author_id='8371834D' AND date=%s", (today_str,))
rec = cur.fetchone()
if not rec:
    cur.execute("""
        INSERT INTO milk_records (author_id, user_id, user_name, date, shift, milk_type, quantity, clr, fat, snf, per_litre, total_amount, payment_status)
        VALUES ('8371834D', '1001', 'kavin', %s, 'PM', 'Cow', 12.50, 28.0, 4.20, 8.50, 43.20, 540.00, 'Paid')
    """, (today_str,))
    con.commit()
    print("Inserted test milk record with payment_status='Paid' for today.")
else:
    cur.execute("UPDATE milk_records SET payment_status='Paid' WHERE id=%s", (rec["id"],))
    con.commit()
    print(f"Updated existing record {rec['id']} to payment_status='Paid'.")
cur.close()
con.close()

serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_admin = serializer.dumps({
    "author_id": "8371834D",
    "author_name": "kiruba",
    "role": "admin"
})

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1400, "height": 900})
    context.add_cookies([
        {"name": "session", "value": cookie_admin, "domain": "127.0.0.1", "path": "/"}
    ])

    page = context.new_page()

    page.goto(f"{base_url}/author.html")
    page.evaluate("""() => {
        localStorage.clear();
        localStorage.setItem("author_id", "8371834D");
        localStorage.setItem("author_name", "kiruba");
        localStorage.setItem("milk_center_name", "Kiruba Dairy Collection Center");
        localStorage.setItem("role", "admin");
    }""")
    page.goto(f"{base_url}/author.html")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(600)

    # 1. Switch to AMCU Direct Entry section
    page.evaluate("if (typeof showSection === 'function') showSection('amcu');")
    page.wait_for_timeout(1000)

    # Trigger loadRecentAmcu
    page.evaluate("if (typeof loadRecentAmcu === 'function') loadRecentAmcu();")
    page.wait_for_timeout(1000)

    rows = page.locator("#amcuHistoryTable tr")
    rows_count = rows.count()
    print(f"AMCU history rows count: {rows_count}")
    assert rows_count > 0, "Expected at least 1 row in amcuHistoryTable"

    # Inspect table HTML
    table_html = page.locator("#amcuHistoryTable").inner_html()
    assert "PAID" not in table_html, f"Error: 'PAID' badge still found in table HTML: {table_html}"
    assert "payBadge" not in table_html, "Error: payBadge found in table HTML"

    # Verify amount cell text
    cells = page.locator("#amcuHistoryTable tr").first.locator("td").all_inner_texts()
    print("Row cells:")
    for idx, c in enumerate(cells):
        print(f"  Col {idx}: {c}")

    total_amount_col = cells[11]
    assert "540" in total_amount_col or "₹" in total_amount_col, f"Unexpected amount cell text: {total_amount_col}"
    assert "PAID" not in total_amount_col, f"PAID badge still present in amount cell: {total_amount_col}"

    screenshot_path = os.path.join(artifact_dir, "amcu_no_paid_badge_verified.png")
    page.locator(".amcu-entry-wrap").screenshot(path=screenshot_path)
    print(f"Verified! Screenshot saved to {screenshot_path}")

    browser.close()
