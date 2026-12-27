import sys
sys.stdout.reconfigure(encoding='utf-8')

with open('frontend/script.js', 'r', encoding='utf-8') as f:
    content = f.read()

target = """      // Render Footer Grand Total
      if (tfoot) {
        const grandColSpan = shift === "both" ? 4 : 3;
        const gQty = parseFloat(res.grand_total_quantity || 0).toFixed(2);
        const gAmt = parseFloat(res.grand_total_amount || 0).toFixed(2);
        const avgFat = res.avg_fat ? parseFloat(res.avg_fat).toFixed(2) : "-";
        const avgSnf = res.avg_snf ? parseFloat(res.avg_snf).toFixed(2) : "-";

        tfoot.innerHTML = `
          <tr>
            <th colspan="${grandColSpan}" style="text-align: right; font-weight: 800; font-size: 13px; letter-spacing: 0.5px;">GRAND TOTAL</th>
            <th id="grandQty" style="font-weight: 800; font-size: 13px; color: #0284c7;">${gQty}</th>
            <th id="grandAvgFat" style="font-weight: 700; font-size: 12px; color: #475569;" title="Weighted Avg Fat">${avgFat}</th>
            <th id="grandAvgSnf" style="font-weight: 700; font-size: 12px; color: #475569;" title="Weighted Avg SNF">${avgSnf}</th>
            <th style="color: #94a3b8;">-</th>
            <th id="grandAmt" style="font-weight: 800; font-size: 14px; color: #059669;">₹${gAmt}</th>
          </tr>
        `;
      }"""

replacement = """      // Render Footer Grand Total & Shift Subtotals
      if (tfoot) {
        const grandColSpan = shift === "both" ? 4 : 3;
        const gQtyNum = parseFloat(res.grand_total_quantity || 0);
        const gAmtNum = parseFloat(res.grand_total_amount || 0);
        const gQty = gQtyNum.toFixed(2);
        const gAmt = gAmtNum.toFixed(2);
        const avgFat = res.avg_fat ? parseFloat(res.avg_fat).toFixed(2) : "-";
        const avgSnf = res.avg_snf ? parseFloat(res.avg_snf).toFixed(2) : "-";
        const avgRate = gQtyNum > 0 ? (gAmtNum / gQtyNum).toFixed(2) : "-";

        if (shift === "both" && data.length > 0) {
          // Calculate AM and PM separate subtotals
          let amQty = 0, amAmt = 0, amFatQty = 0, amSnfQty = 0;
          let pmQty = 0, pmAmt = 0, pmFatQty = 0, pmSnfQty = 0;

          data.forEach(r => {
            const q = parseFloat(r.quantity || 0);
            const a = parseFloat(r.total_amount || 0);
            const f = parseFloat(r.fat || 0);
            const s = parseFloat(r.snf || 0);
            const isAm = (r.shift || "").toUpperCase() === "AM";
            if (isAm) {
              amQty += q;
              amAmt += a;
              amFatQty += (f * q);
              amSnfQty += (s * q);
            } else {
              pmQty += q;
              pmAmt += a;
              pmFatQty += (f * q);
              pmSnfQty += (s * q);
            }
          });

          const amFatAvg = amQty > 0 ? (amFatQty / amQty).toFixed(2) : "-";
          const amSnfAvg = amQty > 0 ? (amSnfQty / amQty).toFixed(2) : "-";
          const amRateAvg = amQty > 0 ? (amAmt / amQty).toFixed(2) : "-";

          const pmFatAvg = pmQty > 0 ? (pmFatQty / pmQty).toFixed(2) : "-";
          const pmSnfAvg = pmQty > 0 ? (pmSnfQty / pmQty).toFixed(2) : "-";
          const pmRateAvg = pmQty > 0 ? (pmAmt / pmQty).toFixed(2) : "-";

          tfoot.innerHTML = `
            <tr style="background: #fef3c7; border-top: 2px solid #fde68a; font-size: 13px;">
              <th colspan="4" style="text-align: right; font-weight: 700; color: #b45309;"><i class="fa-solid fa-sun" style="color: #f59e0b; margin-right: 4px;"></i> AM Shift Total</th>
              <th style="font-weight: 700; color: #0284c7;">${amQty.toFixed(2)}</th>
              <th style="font-weight: 600; color: #475569;">${amFatAvg}</th>
              <th style="font-weight: 600; color: #475569;">${amSnfAvg}</th>
              <th style="font-weight: 600; color: #475569;">₹${amRateAvg}</th>
              <th style="font-weight: 700; color: #059669;">₹${amAmt.toFixed(2)}</th>
            </tr>
            <tr style="background: #eff6ff; border-top: 1px solid #dbeafe; font-size: 13px;">
              <th colspan="4" style="text-align: right; font-weight: 700; color: #1d4ed8;"><i class="fa-solid fa-moon" style="color: #3b82f6; margin-right: 4px;"></i> PM Shift Total</th>
              <th style="font-weight: 700; color: #0284c7;">${pmQty.toFixed(2)}</th>
              <th style="font-weight: 600; color: #475569;">${pmFatAvg}</th>
              <th style="font-weight: 600; color: #475569;">${pmSnfAvg}</th>
              <th style="font-weight: 600; color: #475569;">₹${pmRateAvg}</th>
              <th style="font-weight: 700; color: #059669;">₹${pmAmt.toFixed(2)}</th>
            </tr>
            <tr style="background: #f1f5f9; border-top: 2px solid #cbd5e1; font-size: 13px;">
              <th colspan="4" style="text-align: right; font-weight: 800; letter-spacing: 0.5px; color: #0f172a;">GRAND TOTAL</th>
              <th id="grandQty" style="font-weight: 800; color: #0284c7;">${gQty}</th>
              <th id="grandAvgFat" style="font-weight: 700; color: #334155;" title="Weighted Avg Fat">${avgFat}</th>
              <th id="grandAvgSnf" style="font-weight: 700; color: #334155;" title="Weighted Avg SNF">${avgSnf}</th>
              <th style="font-weight: 700; color: #334155;">₹${avgRate}</th>
              <th id="grandAmt" style="font-weight: 800; font-size: 14px; color: #059669;">₹${gAmt}</th>
            </tr>
          `;
        } else {
          tfoot.innerHTML = `
            <tr style="background: #f1f5f9; border-top: 2px solid #cbd5e1; font-size: 13px;">
              <th colspan="${grandColSpan}" style="text-align: right; font-weight: 800; letter-spacing: 0.5px; color: #0f172a;">GRAND TOTAL</th>
              <th id="grandQty" style="font-weight: 800; color: #0284c7;">${gQty}</th>
              <th id="grandAvgFat" style="font-weight: 700; color: #334155;" title="Weighted Avg Fat">${avgFat}</th>
              <th id="grandAvgSnf" style="font-weight: 700; color: #334155;" title="Weighted Avg SNF">${avgSnf}</th>
              <th style="font-weight: 700; color: #334155;">₹${avgRate}</th>
              <th id="grandAmt" style="font-weight: 800; font-size: 14px; color: #059669;">₹${gAmt}</th>
            </tr>
          `;
        }
      }"""

# Normalise newlines for replacement matching
target_crlf = target.replace("\r\n", "\n").replace("\n", "\r\n")
replacement_crlf = replacement.replace("\r\n", "\n").replace("\n", "\r\n")

if target_crlf in content:
    content = content.replace(target_crlf, replacement_crlf, 1)
    with open('frontend/script.js', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Successfully updated frontend/script.js!")
else:
    print("Target not found with CRLF. Trying LF...")
    if target in content:
        content = content.replace(target, replacement, 1)
        with open('frontend/script.js', 'w', encoding='utf-8') as f:
            f.write(content)
        print("Successfully updated frontend/script.js (LF)!")
    else:
        print("Target still not found.")
