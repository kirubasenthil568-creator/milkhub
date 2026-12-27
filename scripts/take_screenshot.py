import os
import time
from playwright.sync_api import sync_playwright

html_path = os.path.abspath("frontend/author.html")
out_home = os.path.abspath("reports/screenshots/redesign_admin_home.png")
out_amcu = os.path.abspath("reports/screenshots/redesign_admin_amcu.png")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    
    # Inject localStorage before any script runs
    page.add_init_script("""
        localStorage.clear();
        sessionStorage.clear();
        localStorage.setItem("author_id", "A-101");
        localStorage.setItem("author_name", "Rajesh Patel");
        localStorage.setItem("milk_center_name", "Anand Primary Milk Center");
    """)
    
    # Prevent alert redirects
    page.on("dialog", lambda d: d.accept())
    
    page.goto(f"file:///{html_path.replace(os.sep, '/')}")
    page.wait_for_timeout(1500)
    
    # Screenshot Home
    page.screenshot(path=out_home, full_page=True)
    print("Saved Home screenshot:", out_home)
    
    # Navigate to AMCU
    page.evaluate("() => showSection('amcu')")
    page.wait_for_timeout(1500)
    page.screenshot(path=out_amcu, full_page=True)
    print("Saved AMCU screenshot:", out_amcu)
    
    browser.close()
