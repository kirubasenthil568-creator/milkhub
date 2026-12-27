# scripts/fix_foot_injection.py
with open("frontend/script.js", "r", encoding="utf-8") as f:
    content = f.read()

target = '    </tr>\n  `).join("");\n}\n\nfunction filterRegisterTable()'
target_crlf = '    </tr>\r\n  `).join("");\r\n}\r\n\r\nfunction filterRegisterTable()'

replacement = """    </tr>
  `).join("");

  if (foot) {
    foot.innerHTML = `
      <tr style="background:#f1f5f9; border-top:2px solid #94a3b8; font-weight:800; font-size:0.92rem; color:#0f172a;">
        <td colspan="5" style="padding:12px 14px; text-align:left;">
          <span style="display:inline-flex; align-items:center; gap:8px;">
            <i class="fa-solid fa-calculator" style="color:#0284c7;"></i>
            <span>TOTAL (${shiftLabel}) — ${records.length} Members</span>
          </span>
        </td>
        <td style="text-align:right; font-weight:800; color:#0f172a; font-size:0.95rem;">${totQty.toFixed(2)} L</td>
        <td style="text-align:right; color:#475569;">${avgFat.toFixed(2)}%</td>
        <td style="text-align:right; color:#475569;">${avgSnf.toFixed(2)}%</td>
        <td style="text-align:right; color:#94a3b8;">—</td>
        <td style="text-align:right; color:#94a3b8;">—</td>
        <td style="text-align:right; color:#475569;">₹${avgRate.toFixed(2)}</td>
        <td style="text-align:right; color:#059669;">${totInc > 0 ? '+₹' + totInc.toFixed(2) : '—'}</td>
        <td style="text-align:right; font-weight:800; color:#1e3a8a; font-size:1.02rem;">₹${totAmt.toFixed(2)}</td>
        <td colspan="2" style="text-align:center; color:#059669; font-size:0.85rem; font-weight:700;">Shift Total</td>
      </tr>
    `;
  }
}

function filterRegisterTable()"""

if target_crlf in content:
    content = content.replace(target_crlf, replacement.replace("\n", "\r\n"), 1)
    print("Replaced with CRLF!")
elif target in content:
    content = content.replace(target, replacement, 1)
    print("Replaced with LF!")
else:
    print("Direct target not found, checking...")

with open("frontend/script.js", "w", encoding="utf-8") as f:
    f.write(content)
print("Updated frontend/script.js")
