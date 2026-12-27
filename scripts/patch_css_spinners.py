with open('frontend/style.css', encoding='utf-8') as f:
    text = f.read()

target = """.font-mono, .tabular-num, .data-mono,
input[type="number"], .cell-input,
.rate-badge, .kpi-num, .ledger-amt {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  letter-spacing: -0.02em;
}"""

replacement = """.font-mono, .tabular-num, .data-mono,
input[type="number"], .cell-input,
.rate-badge, .kpi-num, .ledger-amt {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  letter-spacing: -0.02em;
}

/* Remove up/down spin buttons (stepper arrows) from all number inputs */
input[type="number"]::-webkit-outer-spin-button,
input[type="number"]::-webkit-inner-spin-button {
  -webkit-appearance: none !important;
  margin: 0 !important;
}

input[type="number"] {
  -moz-appearance: textfield !important;
  appearance: textfield !important;
}"""

if target in text:
    text = text.replace(target, replacement, 1)
    with open('frontend/style.css', 'w', encoding='utf-8') as f:
        f.write(text)
    print("Updated style.css successfully!")
elif target.replace('\n', '\r\n') in text:
    text = text.replace(target.replace('\n', '\r\n'), replacement.replace('\n', '\r\n'), 1)
    with open('frontend/style.css', 'w', encoding='utf-8') as f:
        f.write(text)
    print("Updated style.css successfully (CRLF)!")
else:
    print("Target not found in style.css!")
