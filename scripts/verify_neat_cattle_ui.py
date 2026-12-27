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

    # 2. Check layout positions
    pos = page.evaluate("""() => {
        const s1 = document.getElementById('authorAnimalMemberFilter').getBoundingClientRect();
        const s2 = document.getElementById('authorAnimalStatusFilter').getBoundingClientRect();
        const s3 = document.getElementById('authorAnimalSpeciesFilter').getBoundingClientRect();
        const btn = document.querySelector('.animals-add-btn').getBoundingClientRect();
        return {
            s1: {top: s1.top, left: s1.left, width: s1.width, height: s1.height},
            s2: {top: s2.top, left: s2.left, width: s2.width, height: s2.height},
            s3: {top: s3.top, left: s3.left, width: s3.width, height: s3.height},
            btn: {top: btn.top, left: btn.left, width: btn.width, height: btn.height}
        };
    }""")
    print("New Element Positions in Toolbar:", pos)

    # Verify horizontal alignment: all top values should match within 4px in desktop viewport
    s1_top = pos["s1"]["top"]
    assert abs(pos["s2"]["top"] - s1_top) < 4, f"Status select not on same row: {pos['s2']['top']} vs {s1_top}"
    assert abs(pos["s3"]["top"] - s1_top) < 4, f"Species select not on same row: {pos['s3']['top']} vs {s1_top}"
    assert abs(pos["btn"]["top"] - s1_top) < 4, f"Add button not on same row: {pos['btn']['top']} vs {s1_top}"

    # Verify widths are compact and not full-width staircase
    assert pos["s1"]["width"] < 200, f"Member select width too wide: {pos['s1']['width']}"
    assert pos["s2"]["width"] < 200, f"Status select width too wide: {pos['s2']['width']}"
    assert pos["s3"]["width"] < 200, f"Species select width too wide: {pos['s3']['width']}"
    print("✓ Toolbar is perfectly horizontally aligned in a single sleek row!")

    # Verify header icon and count badge
    header_title = page.locator(".animals-main-title").inner_text()
    count_badge = page.locator("#authorCattleCountBadge").inner_text()
    print(f"Header Title: {header_title}, Count Badge: {count_badge}")
    assert "All Center Livestock Herd" in header_title
    assert "Head" in count_badge

    # Take screenshot of populated cattle grid with modern toolbar
    shot_cards = os.path.join(artifact_dir, "neat_cattle_cards_and_toolbar_verified.png")
    page.screenshot(path=shot_cards)
    print(f"Captured: {shot_cards}")

    # 3. Filter by Status = DEAD (0 animals) to inspect empty state design
    status_sel = page.locator("#authorAnimalStatusFilter")
    status_sel.select_option("DEAD")
    page.wait_for_timeout(800)

    empty_state = page.locator(".animals-empty-state")
    assert empty_state.is_visible(), "Empty state should be visible when 0 animals match"

    empty_title = empty_state.locator(".empty-title").inner_text()
    assert "No Cattle Profiles Found" in empty_title or "No animals found" in empty_title

    empty_actions = empty_state.locator(".empty-action-btn")
    print(f"Empty state action buttons count: {empty_actions.count()}")
    assert empty_actions.count() >= 1

    shot_empty = os.path.join(artifact_dir, "neat_cattle_empty_state_verified.png")
    page.screenshot(path=shot_empty)
    print(f"Captured: {shot_empty}")

    # 4. Click Reset Filters in empty state
    page.locator(".empty-action-btn:has-text('Reset Filters')").click()
    page.wait_for_timeout(800)

    # Verify cards reloaded
    cards = page.locator("#authorAnimalsGrid .animal-card")
    print(f"Cards count after reset: {cards.count()}")
    assert cards.count() == 2, f"Expected 2 animals after reset, got {cards.count()}"

    browser.close()
    print("=== ALL NEAT CATTLE UI/UX TESTS PASSED SUCCESSFULLY! ===")
