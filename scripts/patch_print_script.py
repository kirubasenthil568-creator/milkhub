import sys
sys.stdout.reconfigure(encoding='utf-8')

with open('frontend/script.js', 'r', encoding='utf-8') as f:
    content = f.read()

target = """        <tfoot>
          <tr>
            <th colspan="${footerColspan}" style="text-align: right;">GRAND TOTAL</th>
            <th>${totalQty}</th>
            <th>-</th>
            <th>-</th>
            <th>-</th>
            <th class="total-row">₹${totalAmt}</th>
          </tr>
        </tfoot>"""

replacement = """${tfootHtml}"""

before_target = """  const footerColspan = isBoth ? 4 : 3;"""

before_replacement = """  const footerColspan = isBoth ? 4 : 3;

  let tfootHtml = "";
  if (isBoth) {
    let amQty = 0, amAmt = 0, amFatQty = 0, amSnfQty = 0;
    let pmQty = 0, pmAmt = 0, pmFatQty = 0, pmSnfQty = 0;
    currentDetailedMilkData.forEach(r => {
      const q = parseFloat(r.quantity || 0);
      const a = parseFloat(r.total_amount || 0);
      const f = parseFloat(r.fat || 0);
      const s = parseFloat(r.snf || 0);
      if ((r.shift || "").toUpperCase() === "AM") {
        amQty += q; amAmt += a; amFatQty += (f * q); amSnfQty += (s * q);
      } else {
        pmQty += q; pmAmt += a; pmFatQty += (f * q); pmSnfQty += (s * q);
      }
    });
    const amFatAvg = amQty > 0 ? (amFatQty / amQty).toFixed(2) : "-";
    const amSnfAvg = amQty > 0 ? (amSnfQty / amQty).toFixed(2) : "-";
    const amRateAvg = amQty > 0 ? (amAmt / amQty).toFixed(2) : "-";
    const pmFatAvg = pmQty > 0 ? (pmFatQty / pmQty).toFixed(2) : "-";
    const pmSnfAvg = pmQty > 0 ? (pmSnfQty / pmQty).toFixed(2) : "-";
    const pmRateAvg = pmQty > 0 ? (pmAmt / pmQty).toFixed(2) : "-";
    const totQtyNum = parseFloat(totalQty) || 0;
    const totAmtNum = parseFloat(totalAmt) || 0;
    const gFatAvg = totQtyNum > 0 ? ((amFatQty + pmFatQty) / totQtyNum).toFixed(2) : "-";
    const gSnfAvg = totQtyNum > 0 ? ((amSnfQty + pmSnfQty) / totQtyNum).toFixed(2) : "-";
    const gRateAvg = totQtyNum > 0 ? (totAmtNum / totQtyNum).toFixed(2) : "-";

    tfootHtml = `
        <tfoot>
          <tr style="background:#fef3c7;">
            <th colspan="4" style="text-align: right; color:#b45309;">AM Shift Total</th>
            <th>${amQty.toFixed(2)}</th>
            <th>${amFatAvg}</th>
            <th>${amSnfAvg}</th>
            <th>₹${amRateAvg}</th>
            <th style="color:#059669;">₹${amAmt.toFixed(2)}</th>
          </tr>
          <tr style="background:#eff6ff;">
            <th colspan="4" style="text-align: right; color:#1d4ed8;">PM Shift Total</th>
            <th>${pmQty.toFixed(2)}</th>
            <th>${pmFatAvg}</th>
            <th>${pmSnfAvg}</th>
            <th>₹${pmRateAvg}</th>
            <th style="color:#059669;">₹${pmAmt.toFixed(2)}</th>
          </tr>
          <tr style="background:#f1f5f9;">
            <th colspan="4" style="text-align: right; font-weight:800;">GRAND TOTAL</th>
            <th>${totalQty}</th>
            <th>${gFatAvg}</th>
            <th>${gSnfAvg}</th>
            <th>₹${gRateAvg}</th>
            <th class="total-row">₹${totalAmt}</th>
          </tr>
        </tfoot>
    `;
  } else {
    tfootHtml = `
        <tfoot>
          <tr>
            <th colspan="${footerColspan}" style="text-align: right;">GRAND TOTAL</th>
            <th>${totalQty}</th>
            <th>-</th>
            <th>-</th>
            <th>-</th>
            <th class="total-row">₹${totalAmt}</th>
          </tr>
        </tfoot>
    `;
  }"""

if before_target in content and target in content:
    content = content.replace(before_target, before_replacement, 1)
    content = content.replace(target, replacement, 1)
    with open('frontend/script.js', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Successfully updated printDetailedMilkReport in frontend/script.js!")
else:
    print("Could not find targets in frontend/script.js")
