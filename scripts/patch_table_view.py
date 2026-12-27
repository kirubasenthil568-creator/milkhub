with open("frontend/script.js", "r", encoding="utf-8") as f:
    js = f.read()

old_tbody_section = """        // INDIVIDUAL MEMBER LEDGER VIEW
        if (thead) {
          thead.innerHTML = `
            <tr class="pb-th-row">
              <th class="pb-th">Date</th>
              <th class="pb-th">Description</th>
              <th class="pb-th-credit" style="text-align: right;">Credit (₹)</th>
              <th class="pb-th-debit" style="text-align: right;">Debit (₹)</th>
              <th class="pb-th-balance" style="text-align: right;">Balance (₹)</th>
            </tr>
          `;
        }
        if (tfoot) tfoot.innerHTML = '';

        const rows = data.rows || [];
        if (rows.length === 0) {
          tbody.innerHTML = '<tr><td colspan="5" class="pb-loading-cell">No transactions found for this period.</td></tr>';
          return;
        }

        let html = "";
        rows.forEach((r, idx) => {
          const isCredit = Number(r.credit) > 0;
          const isDebit = Number(r.debit) > 0;
          const rowBg = idx % 2 === 0 ? "background:#ffffff;" : "background:#f8fafc;";
          let typeBadge = "";
          if (r.type === "MILK") {
            typeBadge = `<span class="badge" style="background:#dcfce7; color:#15803d; font-size:0.75rem; margin-right:6px;"><i class="fa-solid fa-droplet"></i> Milk</span>`;
          } else if (r.type === "FEED") {
            typeBadge = `<span class="badge" style="background:#fee2e2; color:#b91c1c; font-size:0.75rem; margin-right:6px;"><i class="fa-solid fa-wheat-awn"></i> Feed</span>`;
          } else if (r.type === "ADVANCE") {
            typeBadge = `<span class="badge" style="background:#fef3c7; color:#b45309; font-size:0.75rem; margin-right:6px;"><i class="fa-solid fa-hand-holding-dollar"></i> Advance</span>`;
          } else if (r.type === "PAYOUT") {
            typeBadge = `<span class="badge" style="background:#fef08a; color:#854d0e; font-size:0.75rem; margin-right:6px;"><i class="fa-solid fa-building-columns"></i> Settled</span>`;
          } else {
            typeBadge = `<span class="badge" style="background:#e2e8f0; color:#334155; font-size:0.75rem; margin-right:6px;"><i class="fa-solid fa-scale-balanced"></i> ${safeText(r.type)}</span>`;
          }
          const creditStr = isCredit ? `<span style="color:#15803d; font-weight:600;">₹${Number(r.credit).toFixed(2)}</span>` : `<span style="color:#94a3b8;">-</span>`;
          const debitStr = isDebit ? `<span style="color:#b91c1c; font-weight:600;">₹${Number(r.debit).toFixed(2)}</span>` : `<span style="color:#94a3b8;">-</span>`;
          const balColor = r.balance >= 0 ? "#1d4ed8" : "#dc2626";

          html += `
            <tr style="${rowBg} border-bottom:1px solid #f1f5f9;">
              <td style="padding:10px 14px; white-space:nowrap; color:#475569;">${safeText(r.date)}</td>
              <td style="padding:10px 14px; color:#1e293b;">${typeBadge}${safeText(r.description)}</td>
              <td style="padding:10px 14px; text-align:right;">${creditStr}</td>
              <td style="padding:10px 14px; text-align:right;">${debitStr}</td>
              <td style="padding:10px 14px; text-align:right; font-weight:700; color:${balColor};">₹${Number(r.balance).toFixed(2)}</td>
            </tr>
          `;
        });
        tbody.innerHTML = html;"""

new_tbody_section = """        // INDIVIDUAL MEMBER LEDGER VIEW (Clean Modern Layout)
        if (thead) {
          thead.innerHTML = `
            <tr class="portal-th-row">
              <th style="width: 110px;">Date</th>
              <th>Description</th>
              <th style="text-align: right; width: 130px;">Credit</th>
              <th style="text-align: right; width: 130px;">Debit</th>
              <th style="text-align: right; width: 140px;">Balance</th>
              <th style="text-align: center; width: 70px;">Action</th>
            </tr>
          `;
        }
        if (tfoot) tfoot.innerHTML = '';

        const rows = data.rows || [];
        if (rows.length === 0) {
          tbody.innerHTML = '<tr><td colspan="6" class="pb-loading-cell">No transactions found for this period.</td></tr>';
          return;
        }

        let html = "";
        rows.forEach((r, idx) => {
          const isCredit = Number(r.credit) > 0;
          const isDebit = Number(r.debit) > 0;

          // Format date as e.g. "02 Nov"
          let dStr = safeText(r.date);
          try {
            const parts = dStr.slice(0, 10).split("-");
            if (parts.length === 3) {
              const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
              const mIdx = parseInt(parts[1], 10) - 1;
              dStr = `${parts[2]} ${months[mIdx] || parts[1]}`;
            }
          } catch(e) {}

          const creditStr = isCredit ? `<span style="color:#15803d; font-weight:600;">${Number(r.credit).toFixed(2)}</span>` : `<span style="color:#94a3b8;">—</span>`;
          const debitStr = isDebit ? `<span style="color:#1e293b; font-weight:600;">${Number(r.debit).toLocaleString('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2})}</span>` : `<span style="color:#94a3b8;">—</span>`;
          const balPrefix = r.balance < 0 ? "-₹" : "₹";
          const balColor = r.balance < 0 ? "#991b1b" : "#1e293b";

          // Format clean description without badges
          let descText = safeText(r.description);
          if (r.type === "MILK") {
            descText = "Milk " + descText.replace(" - ", " · ");
          } else if (r.type === "FEED") {
            descText = "Cattle feed · " + descText.replace(" x ", " · ").replace(" × ", " · ");
          } else if (r.type === "ADVANCE") {
            descText = "Cash advance" + (descText.includes("(") ? " · " + descText.split("(")[1].replace(")", "") : "");
          }

          html += `
            <tr style="border-bottom:1px solid #f1f5f9;">
              <td style="font-weight:500; color:#475569; white-space:nowrap;">${dStr}</td>
              <td style="font-weight:600; color:#0f172a;">${descText}</td>
              <td style="text-align:right;">${creditStr}</td>
              <td style="text-align:right;">${debitStr}</td>
              <td style="text-align:right; font-weight:700; color:${balColor};">${balPrefix}${Math.abs(r.balance).toLocaleString('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2})}</td>
              <td style="text-align:center;">
                <button type="button" class="portal-action-square-btn" title="View details" onclick="downloadReceipt(${r.id || 0})">
                  <i class="fa-solid fa-xmark"></i>
                </button>
              </td>
            </tr>
          `;
        });
        tbody.innerHTML = html;"""

if old_tbody_section in js:
    js = js.replace(old_tbody_section, new_tbody_section)
    print("Replaced individual member ledger view with modern table layout")
else:
    print("Could not find exact old_tbody_section; checking partial match")

with open("frontend/script.js", "w", encoding="utf-8") as f:
    f.write(js)
