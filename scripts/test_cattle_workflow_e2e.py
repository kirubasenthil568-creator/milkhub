import os
import sys
import json
import time
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, "backend")
import app
get_db = app.get_db

base_url = "http://127.0.0.1:5000"
artifact_dir = r"C:\Users\kirub\.gemini\antigravity\brain\4f2ac092-1ae9-4955-8005-a7aac9a37e79"
os.makedirs(artifact_dir, exist_ok=True)

# 1. Seed test data
con = get_db()
cur = con.cursor(dictionary=True)
try:
    # Ensure author exists
    cur.execute("SELECT author_id FROM authors WHERE author_id = '8371834D'")
    if not cur.fetchone():
        from werkzeug.security import generate_password_hash
        cur.execute("""
            INSERT INTO authors (author_id, author_name, phone, email, password, milk_center_name)
            VALUES ('8371834D', 'kiruba', '9876543210', 'kiruba@example.com', %s, 'Kiruba Dairy Collection Center')
        """, (generate_password_hash("AdminPass123!"),))

    # Ensure member kavin (1001) exists
    cur.execute("SELECT user_id FROM users WHERE user_id = '1001' AND author_id = '8371834D'")
    if not cur.fetchone():
        from werkzeug.security import generate_password_hash
        cur.execute("""
            INSERT INTO users (user_id, author_id, user_name, phone, password, aadhar_no, bank_account_no, ifsc_code, bank_name)
            VALUES ('1001', '8371834D', 'kavin', '9123456780', %s, '123456789012', '987654321012', 'SBIN0001234', 'State Bank of India')
        """, (generate_password_hash("FarmerPass123!"),))

    # Ensure cattle Daniyal (Tag #001) exists
    cur.execute("SELECT id FROM animals WHERE author_id = '8371834D' AND user_id = '1001' AND tag_no = '001'")
    existing_animal = cur.fetchone()
    if not existing_animal:
        cur.execute("""
            INSERT INTO animals (author_id, user_id, tag_no, name, species, breed, date_of_birth, lactation_no, last_calving_date, status, notes, created_at)
            VALUES ('8371834D', '1001', '001', 'Daniyal', 'COW', 'jersey', '2024-12-02', 1, '2026-11-01', 'MILKING', 'nothing', NOW())
        """)
    else:
        cur.execute("""
            UPDATE animals 
            SET name = 'Daniyal', species = 'COW', breed = 'jersey', status = 'MILKING', notes = 'nothing'
            WHERE id = %s
        """, (existing_animal['id'],))
    con.commit()
finally:
    cur.close()
    con.close()

# Prepare session cookie
serializer = app.app.session_interface.get_signing_serializer(app.app)
cookie_admin = serializer.dumps({
    "author_id": "8371834D",
    "author_name": "kiruba",
    "role": "admin"
})

print("Test database seeded successfully!")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1400, "height": 900})
    context.add_cookies([
        {"name": "session", "value": cookie_admin, "domain": "127.0.0.1", "path": "/"}
    ])

    page = context.new_page()
    page.goto(f"{base_url}/index.html")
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

    # 1. Navigate to Member Profiles tab
    page.evaluate("showSection('authorProfilesSection'); switchProfilesTab('members');")
    page.wait_for_timeout(600)

    # Check member table
    assert page.locator("#navUserTable").is_visible(), "Member table should be visible"
    row = page.locator("#navUserTable tr").filter(has_text="kavin")
    assert row.count() > 0, "Member kavin row should exist"
    print("STEP 1 PASSED: Member profiles table loaded kavin (1001).")

    # 2. Click Details & Cattle button
    btn_details = row.locator("button").filter(has_text="Details & Cattle")
    assert btn_details.is_visible(), "Details & Cattle button should be visible"
    btn_details.click()
    page.wait_for_timeout(600)

    # Verify modal is open and has member details
    modal = page.locator("#memberDetailsModal")
    assert modal.is_visible(), "memberDetailsModal should be visible"
    assert page.locator("#modalMemberName").inner_text() == "kavin"
    assert "#1001" in page.locator("#modalMemberIdBadge").inner_text()

    # Verify cattle card exists inside modal
    cattle_card = page.locator("#modalMemberAnimalsContainer .animal-card")
    assert cattle_card.count() > 0, "Cattle card should be displayed inside modal"
    assert "Daniyal" in cattle_card.inner_text()
    assert "#001" in cattle_card.inner_text()

    shot_details = os.path.join(artifact_dir, "cattle_details_modal_verified.png")
    page.screenshot(path=shot_details)
    print("STEP 2 PASSED: Details & Cattle button opened modal with member's cattle!")

    # 3. Test Change Status Modal
    btn_status = cattle_card.locator("button.animal-btn-status")
    assert btn_status.is_visible(), "Change Status button should be visible"
    btn_status.click()
    page.wait_for_timeout(400)

    status_modal = page.locator("#animalStatusModal")
    assert status_modal.is_visible(), "animalStatusModal should be visible on top"
    
    shot_status_modal = os.path.join(artifact_dir, "cattle_change_status_modal_verified.png")
    page.screenshot(path=shot_status_modal)

    # Change status to PREGNANT
    page.select_option("#animalStatusSelect", "PREGNANT")
    page.click("#btnSubmitAnimalStatus")
    page.wait_for_timeout(700)

    # Verify status modal is closed
    assert not status_modal.is_visible(), "Status modal should close after submit"
    # Verify card reflects PREGNANT
    cattle_card_updated = page.locator("#modalMemberAnimalsContainer .animal-card")
    assert "PREGNANT" in cattle_card_updated.inner_text()
    print("STEP 3 PASSED: Change Status modal successfully changed status to PREGNANT!")

    # 4. Test Edit Animal Modal
    btn_edit = cattle_card_updated.locator("button.animal-btn-edit")
    assert btn_edit.is_visible(), "Edit button should be visible"
    btn_edit.click()
    page.wait_for_timeout(400)

    edit_modal = page.locator("#authorAnimalModal")
    assert edit_modal.is_visible(), "authorAnimalModal should be visible"
    assert page.locator("#authorAnimalTagNo").input_value() == "001"
    assert page.locator("#authorAnimalName").input_value() == "Daniyal"

    shot_edit_modal = os.path.join(artifact_dir, "cattle_edit_modal_verified.png")
    page.screenshot(path=shot_edit_modal)

    # Update name and notes
    page.fill("#authorAnimalName", "Daniyal Super")
    page.fill("#authorAnimalNotes", "Healthy high yield cattle")
    page.click("#btnAuthorAnimalSubmit")
    page.wait_for_timeout(700)

    # Verify edit modal closed and card updated
    assert not edit_modal.is_visible(), "Edit modal should close after submit"
    cattle_card_final = page.locator("#modalMemberAnimalsContainer .animal-card")
    assert "Daniyal Super" in cattle_card_final.inner_text()
    assert "Healthy high yield cattle" in cattle_card_final.inner_text()
    print("STEP 4 PASSED: Edit Animal modal successfully edited details and updated card!")

    # 5. Test "Open in Cattle Register" button
    btn_register = page.locator("#memberDetailsModal button").filter(has_text="Open in Cattle Register")
    assert btn_register.is_visible(), "Open in Cattle Register button should be visible"
    btn_register.click()
    page.wait_for_timeout(600)

    # Verify memberDetailsModal is closed and profilesCattlePanel is visible
    assert not modal.is_visible(), "memberDetailsModal should be closed"
    assert page.locator("#profilesCattlePanel").is_visible(), "Cattle panel should be active"
    assert page.locator("#cattleMemberFilterNotice").is_visible(), "Filter notice should be visible"
    assert "1001" in page.locator("#cattleMemberFilterNotice").inner_text()

    # Main herd grid has the animal
    grid_card = page.locator("#authorAnimalsGrid .animal-card")
    assert grid_card.count() > 0, "Cattle card should be displayed in main grid"
    assert "Daniyal Super" in grid_card.inner_text()

    shot_register = os.path.join(artifact_dir, "cattle_register_filtered_verified.png")
    page.screenshot(path=shot_register)
    print("STEP 5 PASSED: Open in Cattle Register filtered main cattle herd to Member #1001!")

    browser.close()
    print("=== ALL CATTLE WORKFLOW TESTS COMPLETED SUCCESSFULLY! ===")
