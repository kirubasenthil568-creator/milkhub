import os
import sys
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, "backend")
import app

base_url = "http://127.0.0.1:5000"
artifact_dir = r"C:\Users\kirub\.gemini\antigravity\brain\4f2ac092-1ae9-4955-8005-a7aac9a37e79"
os.makedirs(artifact_dir, exist_ok=True)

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

    # 1. Switch to Cattle section
    page.evaluate("""() => {
        showSection('authorProfilesSection');
        switchProfilesTab('cattle');
    }""")
    page.wait_for_timeout(800)

    filter_sel = page.locator("#authorAnimalMemberFilter")
    assert filter_sel.is_visible(), "Member filter select should be visible"

    options_text = filter_sel.locator("option").all_text_contents()
    print("Filter select options:", options_text)
    assert any("1001" in opt for opt in options_text), "Must contain member 1001"
    assert any("MH-1002" in opt for opt in options_text), "Must contain member MH-1002"

    # 2. Select second member: MH-1002
    filter_sel.select_option("MH-1002")
    page.wait_for_timeout(800)

    # Verify the select value STAYED as MH-1002 and didn't reset
    assert filter_sel.input_value() == "MH-1002", f"Filter should stay on MH-1002, got {filter_sel.input_value()}"

    # Verify notice shows member MH-1002
    notice = page.locator("#cattleMemberFilterNotice")
    assert notice.is_visible()
    assert "MH-1002" in notice.inner_text()

    # Verify only MH-1002 cattle is shown
    cards = page.locator("#authorAnimalsGrid .animal-card")
    print(f"Cards shown for MH-1002: {cards.count()}")
    assert cards.count() == 1, f"Expected 1 animal for MH-1002, found {cards.count()}"
    assert "Ganga" in cards.first.inner_text()
    assert "MH-1002" in cards.first.inner_text()

    shot_second = os.path.join(artifact_dir, "cattle_filter_second_member_verified.png")
    page.screenshot(path=shot_second)
    print(f"Captured: {shot_second}")

    # 3. Select first member: 1001
    filter_sel.select_option("1001")
    page.wait_for_timeout(800)
    assert filter_sel.input_value() == "1001"
    assert cards.count() == 1
    assert "Daniyal" in cards.first.inner_text()
    assert "1001" in cards.first.inner_text()

    shot_first = os.path.join(artifact_dir, "cattle_filter_first_member_verified.png")
    page.screenshot(path=shot_first)
    print(f"Captured: {shot_first}")

    # 4. Clear filter
    page.locator("#cattleMemberFilterNotice button").click()
    page.wait_for_timeout(800)
    assert filter_sel.input_value() == ""
    print(f"All members cattle count: {cards.count()}")
    assert cards.count() == 2, f"Expected 2 total animals, found {cards.count()}"

    # 5. Open Add Animal modal and check Member / Owner dropdown
    page.evaluate("openAuthorAnimalModal();")
    page.wait_for_timeout(600)

    modal = page.locator("#authorAnimalModal")
    assert modal.is_visible()

    user_sel = page.locator("#authorAnimalUserId")
    form_options = user_sel.locator("option").all_text_contents()
    print("Add Animal form Member options:", form_options)
    assert any("1001" in opt for opt in form_options), "Form must contain member 1001"
    assert any("MH-1002" in opt for opt in form_options), "Form must contain member MH-1002"

    shot_modal_all = os.path.join(artifact_dir, "animal_modal_all_members_verified.png")
    page.screenshot(path=shot_modal_all)
    print(f"Captured: {shot_modal_all}")

    page.locator("#authorAnimalModal .cert-modal-close").click()
    page.wait_for_timeout(400)

    # 6. Open Add Animal modal with prefill MH-1002
    page.evaluate("openAuthorAnimalModal(null, 'MH-1002');")
    page.wait_for_timeout(600)
    assert user_sel.input_value() == "MH-1002", f"Expected prefill MH-1002, got {user_sel.input_value()}"

    shot_modal_prefilled = os.path.join(artifact_dir, "animal_modal_second_member_prefilled.png")
    page.screenshot(path=shot_modal_prefilled)
    print(f"Captured: {shot_modal_prefilled}")

    page.locator("#authorAnimalModal .cert-modal-close").click()
    page.wait_for_timeout(400)

    # 7. Open Member Details for MH-1002
    page.evaluate("openMemberFullDetailsModal('MH-1002');")
    page.wait_for_timeout(800)

    member_modal = page.locator("#memberDetailsModal")
    assert member_modal.is_visible()
    assert "karthi" in member_modal.locator("#modalMemberName").inner_text()
    assert "MH-1002" in member_modal.locator("#modalMemberIdBadge").inner_text()

    # Animal for MH-1002
    member_cards = member_modal.locator(".animal-card")
    assert member_cards.count() == 1
    assert "Ganga" in member_cards.first.inner_text()

    shot_details = os.path.join(artifact_dir, "member_details_second_member_verified.png")
    page.screenshot(path=shot_details)
    print(f"Captured: {shot_details}")

    browser.close()
    print("=== ALL MEMBER DROPDOWN & CATTLE FILTER TESTS PASSED! ===")
