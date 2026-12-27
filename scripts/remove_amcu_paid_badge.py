import re

with open("frontend/script.js", "r", encoding="utf-8") as f:
    js = f.read()

target_block = """          let payColor = "#6b7280";
          let payBg = "#f3f4f6";
          const status = (r.payment_status || "Pending").trim();
          if (status === "Paid") {
            payColor = "#15803d";
            payBg = "#dcfce7";
          } else if (status === "Processing") {
            payColor = "#b45309";
            payBg = "#fef3c7";
          }
          const payBadge = `<br/><span class="badge" style="background:${payBg}; color:${payColor}; font-weight:600; font-size:0.7rem; padding: 2px 6px; border-radius: 4px; display:inline-block; margin-top:4px;">${status.toUpperCase()}</span>`;"""

if target_block in js:
    js = js.replace(target_block + "\n", "")
    print("Removed payBadge definition block (exact LF)")
elif target_block.replace("\n", "\r\n") in js:
    js = js.replace(target_block.replace("\n", "\r\n") + "\r\n", "")
    print("Removed payBadge definition block (CRLF)")
else:
    pattern_block = r'\s*let payColor = "#6b7280";.*?const payBadge = `[^`]+`;'
    js, c = re.subn(pattern_block, "", js, count=1, flags=re.DOTALL)
    print(f"Removed payBadge definition block via regex (count: {c})")

# Remove ${payBadge} from table row
js = js.replace("${payBadge}</td>", "</td>")
print("Removed ${payBadge} from total amount cell")

with open("frontend/script.js", "w", encoding="utf-8") as f:
    f.write(js)

# Bump cache buster in html files to ?v=20261102_17
for fn in ["frontend/author.html", "frontend/user.html", "frontend/index.html"]:
    with open(fn, "r", encoding="utf-8") as f:
        c = f.read()
    c = c.replace("style.css?v=20261102_16", "style.css?v=20261102_17")
    c = c.replace("script.js?v=20261102_16", "script.js?v=20261102_17")
    with open(fn, "w", encoding="utf-8") as f:
        f.write(c)

print("Successfully removed AMCU PAID badge and bumped cache busters!")
