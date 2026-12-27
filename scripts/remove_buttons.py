import re

with open('frontend/author.html', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Remove Issue New Feed button
content, count1 = re.subn(r'\s*<button[^>]*class=["\']btn-feed-issue-top["\'][\s\S]*?Issue New Feed\s*</button>', '', content)
print(f'Removed {count1} Issue New Feed buttons')

# 2. Remove profiles-subnav-right block (Export Master List & Issue Smart Milk Card)
content, count2 = re.subn(r'\s*<div class=["\']profiles-subnav-right["\']>[\s\S]*?Issue Smart Milk Card\s*</button>\s*</div>', '', content)
print(f'Removed {count2} profiles-subnav-right blocks')

# 3. Fix the null authorBadge crash in lines 3640-3655
old_badge_code = """          if (res.success && res.data) {
            const a = res.data;
            document.getElementById("authorBadge").innerText = a.author_name || localStorage.getItem("author_name") || "Author";
            document.getElementById("authorMilkCenterBadge").innerText = a.milk_center_name || "Milk Centre";
            document.getElementById("homeMilkCenterName").innerText = a.milk_center_name || "Milk Centre";
            const amcuSpan = document.getElementById("amcuMilkCenterSpan");
            if (amcuSpan) {
              amcuSpan.innerText = a.milk_center_name || "Milk Centre";
            }
            localStorage.setItem("author_name", a.author_name);
            localStorage.setItem("milk_center_name", a.milk_center_name);
          } else {
            document.getElementById("authorBadge").innerText = localStorage.getItem("author_name") || "Author";
          }
        })
        .catch(() => {
          document.getElementById("authorBadge").innerText = localStorage.getItem("author_name") || "Author";
        });"""

safe_badge_code = """          if (res.success && res.data) {
            const a = res.data;
            const authorEl = document.getElementById("authorBadge") || document.getElementById("topNavAuthorName");
            if (authorEl) authorEl.innerText = a.author_name || localStorage.getItem("author_name") || "Author";
            const centerEl = document.getElementById("authorMilkCenterBadge") || document.getElementById("topNavCenterSubtitle");
            if (centerEl) centerEl.innerText = a.milk_center_name ? `AMCU-04 • ${a.milk_center_name}` : "AMCU-04 • Anand Dairy Cooperative Society (Anand Zone)";
            const homeCenterEl = document.getElementById("homeMilkCenterName");
            if (homeCenterEl) homeCenterEl.innerText = a.milk_center_name || "Milk Centre";
            const amcuSpan = document.getElementById("amcuMilkCenterSpan");
            if (amcuSpan) amcuSpan.innerText = a.milk_center_name || "Milk Centre";
            if (a.author_name) localStorage.setItem("author_name", a.author_name);
            if (a.milk_center_name) localStorage.setItem("milk_center_name", a.milk_center_name);
          } else {
            const authorEl = document.getElementById("authorBadge") || document.getElementById("topNavAuthorName");
            if (authorEl) authorEl.innerText = localStorage.getItem("author_name") || "Author";
          }
        })
        .catch(() => {
          const authorEl = document.getElementById("authorBadge") || document.getElementById("topNavAuthorName");
          if (authorEl) authorEl.innerText = localStorage.getItem("author_name") || "Author";
        });"""

if old_badge_code in content:
    content = content.replace(old_badge_code, safe_badge_code)
    print('Fixed authorBadge null crash with exact match')
else:
    # Try regex replacement for the badge block
    pattern = r'if \(res\.success && res\.data\) \{[\s\S]*?document\.getElementById\("authorBadge"\)\.innerText[\s\S]*?\}\)\s*\.catch\(\(\) => \{[\s\S]*?\}\);'
    content, count3 = re.subn(pattern, safe_badge_code, content)
    print(f'Regex replaced {count3} authorBadge blocks')

with open('frontend/author.html', 'w', encoding='utf-8') as f:
    f.write(content)
print('Updated author.html successfully')
