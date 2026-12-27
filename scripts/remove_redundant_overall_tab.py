# scripts/remove_redundant_overall_tab.py
with open("frontend/author.html", "r", encoding="utf-8") as f:
    content = f.read()

target = """              <button id="tabBtnOverallReport" type="button" class="portal-tab-btn" onclick="switchPortalTab('overallReport')">
                <i class="fa-solid fa-chart-pie"></i> Overall Report
              </button>
"""

if target not in content:
    target = target.replace("\n", "\r\n")

if target in content:
    content = content.replace(target, "", 1)
    print("Successfully removed tabBtnOverallReport from portal-tabs-nav")
else:
    print("Warning: target not found, trying regex...")
    import re
    pattern = r'\s*<button id="tabBtnOverallReport"[\s\S]*?</button>'
    content = re.sub(pattern, "", content, count=1)
    print("Removed via regex!")

with open("frontend/author.html", "w", encoding="utf-8") as f:
    f.write(content)
print("Updated frontend/author.html")
