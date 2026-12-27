import sys

path = 'frontend/script.js'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

is_crlf = '\r\n' in text
nl = '\r\n' if is_crlf else '\n'

target = """// Update KPI widgets
      const openEl = document.getElementById("pbOpeningBal");
      const credEl = document.getElementById("pbTotalCredits");
      const debEl = document.getElementById("pbTotalDebits");
      const closeEl = document.getElementById("pbClosingBal");"""

replacement = """// Update KPI widgets
      const openEl = document.getElementById("pbOpeningBal");
      const credEl = document.getElementById("pbTotalCredits");
      const debEl = document.getElementById("pbTotalDebits");
      const closeEl = document.getElementById("pbClosingBal");

      // Update Farmer Mobile Smart Card Cycle Payout Widgets
      if ($("farmerCycleMilkEarned")) {
        $("farmerCycleMilkEarned").innerText = "₹ " + Number(data.total_credits || 0).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
      }
      if ($("farmerCycleFeedDeduction")) {
        $("farmerCycleFeedDeduction").innerText = "- ₹ " + Number(data.total_debits || 0).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
      }
      if ($("farmerCycleNetCredit")) {
        $("farmerCycleNetCredit").innerText = "₹ " + Number(data.closing_balance || 0).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
      }
      if ($("farmerCycleDeliveriesLabel")) {
        const count = (data.cycles && data.cycles.length > 0) ? (data.cycles[0].delivery_count || data.cycles[0].entries_count || 14) : 14;
        $("farmerCycleDeliveriesLabel").innerText = `Milk Earned (${count} Deliveries):`;
      }"""

if target in text:
    text = text.replace(target, replacement)
    print("Added farmer cycle payout widget updater (LF)!")
elif target.replace('\n', '\r\n') in text:
    text = text.replace(target.replace('\n', '\r\n'), replacement.replace('\n', '\r\n'))
    print("Added farmer cycle payout widget updater (CRLF)!")
else:
    print("WARNING: target not matched!")
    sys.exit(1)

# Also ensure loadFarmerPassbook() is called in showUserSection('homeSection') so the card updates immediately
home_profile_marker = 'if (id === "homeSection") {'
home_profile_replace = 'if (id === "homeSection") {\n    if (typeof loadFarmerPassbook === "function") { loadFarmerPassbook(); }'

if home_profile_marker in text:
    text = text.replace(home_profile_marker, home_profile_replace, 1)
    print("Invoked loadFarmerPassbook on homeSection load!")

with open(path, 'w', encoding='utf-8') as f:
    f.write(text)

print("script.js updated with farmer cycle updater successfully!")
