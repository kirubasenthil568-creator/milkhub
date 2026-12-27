passbook_kpi_css = """
/* ==========================================================================
   MEMBER PASSBOOK & ACCOUNT LEDGER CARDS & EQUATION BAR
   ========================================================================== */

.pb-kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-top: 16px;
  margin-bottom: 14px;
}

@media (max-width: 900px) {
  .pb-kpi-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 500px) {
  .pb-kpi-grid {
    grid-template-columns: 1fr;
  }
}

.pb-kpi-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 16px 18px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.03);
  transition: transform 0.15s, box-shadow 0.15s;
}

.pb-kpi-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 16px rgba(0, 0, 0, 0.06);
}

.pb-kpi-label {
  font-size: 0.75rem;
  font-weight: 700;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.pb-kpi-val {
  font-size: 1.45rem;
  font-weight: 800;
  color: #0f172a;
  margin: 6px 0 2px 0;
}

.pb-val-green {
  color: #10b981 !important;
}

.pb-val-red {
  color: #ef4444 !important;
}

.pb-val-navy {
  color: #1e3a8a !important;
}

.pb-kpi-sub {
  font-size: 0.78rem;
  color: #94a3b8;
}

/* Equation Bar: Opening + Milk - Feed - Advance = Net */
.portal-equation-bar {
  display: flex;
  align-items: center;
  justify-content: flex-start;
  gap: 14px;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 10px 18px;
  margin-bottom: 18px;
  overflow-x: auto;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.02);
}

.eq-item {
  display: flex;
  flex-direction: column;
}

.eq-label {
  font-size: 0.7rem;
  font-weight: 700;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.4px;
}

.eq-val {
  font-size: 0.95rem;
  font-weight: 700;
  color: #0f172a;
}

.eq-highlight .eq-val {
  color: #1e3a8a;
  font-weight: 800;
  font-size: 1.05rem;
}

.eq-op {
  font-size: 1.1rem;
  font-weight: 700;
  color: #94a3b8;
  margin-top: 10px;
}
"""

with open('frontend/style.css', 'r', encoding='utf-8') as f:
    css_content = f.read()

if "MEMBER PASSBOOK & ACCOUNT LEDGER CARDS" not in css_content:
    with open('frontend/style.css', 'a', encoding='utf-8') as f:
        f.write(passbook_kpi_css)
    print("Appended passbook_kpi_css to style.css successfully!")
else:
    print("passbook_kpi_css already in style.css")
