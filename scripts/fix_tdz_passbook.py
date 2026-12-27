with open("frontend/script.js", "r", encoding="utf-8") as f:
    js = f.read()

target_block = """      // 1. Always-Visible Summary Cards (Backbone of Single Source of Truth)
      const opBal = Number(data.opening_balance || 0);
      const totCredits = Number(data.total_credit || 0);
      const totDebits = Number(data.total_debit || 0);
      const closBal = Number(data.closing_balance || 0);"""

replacement_block = """      // 1. Always-Visible Summary Cards (Backbone of Single Source of Truth)
      const opBal = Number(data.opening_balance || 0);
      const totCredits = Number(data.total_credit || 0);
      const totDebits = Number(data.total_debit || 0);
      const closBal = Number(data.closing_balance || 0);
      const milkTot = Number(data.milk_total || 0);
      const feedTot = Number(data.feed_total || 0);
      const finalAmt = Number(data.final_amount || 0);
      const advTot = Number(data.advance_total || 0);
      const payTot = Number(data.payout_total || 0);
      const cashHandover = Number(data.cash_to_hand_over !== undefined ? data.cash_to_hand_over : closBal);"""

assert target_block in js, "target_block not found in script.js"
js = js.replace(target_block, replacement_block)

# Also remove duplicate declarations on lines 6826-6831 if present
old_duplicate_decls = """      // 2. Tab 2: Payday Settlement & Reconciliation (Reconciled with Ledger)
      const milkTot = Number(data.milk_total || 0);
      const feedTot = Number(data.feed_total || 0);
      const finalAmt = Number(data.final_amount || 0);
      const advTot = Number(data.advance_total || 0);
      const payTot = Number(data.payout_total || 0);
      const cashHandover = Number(data.cash_to_hand_over !== undefined ? data.cash_to_hand_over : closBal);"""

new_duplicate_decls = """      // 2. Tab 2: Payday Settlement & Reconciliation (Reconciled with Ledger)"""

if old_duplicate_decls in js:
    js = js.replace(old_duplicate_decls, new_duplicate_decls)
    print("Removed duplicate declarations")

# Update .catch to log error
js = js.replace(".catch(() => {\n      if (tbody) tbody.innerHTML = `<tr><td colspan=\"${userId === 'OVERALL' ? 7 : 5}\" class=\"pb-loading-cell\" style=\"color:var(--danger);\">Error loading passbook ledger.</td></tr>`;\n    });", """.catch(err => {
      console.error("Passbook load error:", err);
      if (tbody) tbody.innerHTML = `<tr><td colspan="${userId === 'OVERALL' ? 7 : 5}" class="pb-loading-cell" style="color:var(--danger);">Error loading passbook ledger: ${safeText(err.message || err)}</td></tr>`;
    });""")

with open("frontend/script.js", "w", encoding="utf-8") as f:
    f.write(js)

print("Fixed TDZ variable initialization bug in script.js")
