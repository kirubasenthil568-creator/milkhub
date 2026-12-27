import re

print("=== REMOVING EDIT BUTTON FROM AMCU HISTORY TABLE ===")

with open("frontend/script.js", "r", encoding="utf-8") as f:
    js_text = f.read()

# Target block in loadRecentAmcu
old_btn_block = """            <td>
              <div style="display:flex; gap:6px;">
                <button type="button" class="btn-outline" style="padding: 4px 8px; font-size: 0.75rem; border-color:var(--primary); color:var(--primary);" onclick='openEditMilkModal(${r.id}, ${escapeJsArg(r.user_id)}, ${escapeJsArg(r.user_name)}, ${escapeJsArg(r.milk_type || "Cow")}, ${r.quantity}, ${r.clr || 0}, ${r.fat || 0}, ${r.snf || 0}, ${r.per_litre || 0}, ${r.total_amount || 0}, ${escapeJsArg(r.adulteration_urea || "Negative")}, ${escapeJsArg(r.adulteration_starch || "Negative")}, ${escapeJsArg(r.adulteration_detergent || "Negative")}, ${r.adulteration_water || 0.0}, ${escapeJsArg(status)}, ${escapeJsArg(r.payment_utr || "")})'>
                  <i class="fa-solid fa-pen-to-square"></i> Edit
                </button>
                <button type="button" class="btn-outline" style="padding: 4px 8px; font-size: 0.75rem; border-color:#10b981; color:#10b981;" onclick="downloadReceipt(${r.id})">
                  <i class="fa-solid fa-print"></i> Print
                </button>
              </div>
            </td>"""

new_btn_block = """            <td>
              <div style="display:flex; gap:6px;">
                <button type="button" class="btn-outline" style="padding: 4px 8px; font-size: 0.75rem; border-color:#10b981; color:#10b981;" onclick="downloadReceipt(${r.id})">
                  <i class="fa-solid fa-print"></i> Print
                </button>
              </div>
            </td>"""

if old_btn_block in js_text:
    js_text = js_text.replace(old_btn_block, new_btn_block, 1)
    print("Replaced old button block in script.js (exact match)")
else:
    # Try regex replacement if whitespace differed slightly
    btn_regex = re.compile(
        r'<td>\s*<div style="display:flex;\s*gap:6px;">\s*<button type="button" class="btn-outline"[^>]*openEditMilkModal[^>]*>.*?<\/button>\s*<button type="button" class="btn-outline"[^>]*downloadReceipt[^>]*>.*?<\/button>\s*<\/div>\s*<\/td>',
        re.DOTALL
    )
    if btn_regex.search(js_text):
        js_text = btn_regex.sub(new_btn_block, js_text, count=1)
        print("Replaced button block in script.js (regex match)")
    else:
        print("ERROR: Could not locate Edit button in script.js")

with open("frontend/script.js", "w", encoding="utf-8") as f:
    f.write(js_text)
print("Updated frontend/script.js")

# Bump cache busters in author.html, user.html, index.html
html_files = ["frontend/author.html", "frontend/user.html", "frontend/index.html"]
for hf in html_files:
    with open(hf, "r", encoding="utf-8") as f:
        html = f.read()
    html = re.sub(r'script\.js(?:\?v=\w+)?', 'script.js?v=20261102_08', html)
    html = re.sub(r'style\.css(?:\?v=\w+)?', 'style.css?v=20261102_08', html)
    with open(hf, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Updated cache buster in {hf}")

print("=== COMPLETE ===")
