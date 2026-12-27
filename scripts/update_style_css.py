import re

path = 'frontend/style.css'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

is_crlf = '\r\n' in text
nl = '\r\n' if is_crlf else '\n'

# 1. Revert the header styles around char 12000
ribbon_marker = '/* Operational Status & Hardware Ribbon in Header */'
header_right_marker = '/* Header Right Zone (Theme Switcher, User info, Logout) */'
pos_ribbon = text.find(ribbon_marker)
pos_hr = text.find(header_right_marker)

if pos_ribbon != -1 and pos_hr != -1:
    # Find end of btn-theme-toggle
    pos_btn_theme = text.find('.btn-theme-toggle {', pos_hr)
    if pos_btn_theme != -1:
        # find closing brace of btn-theme-toggle
        brace_end = text.find('}', pos_btn_theme)
        if brace_end != -1:
            clean_hdr_css = f"""/* Header right zone (logout, badge) */
.header-right {{
  display: flex;
  align-items: center;
  gap: 12px;
}}""".replace('\n', nl)
            text = text[:pos_ribbon] + clean_hdr_css + text[brace_end+1:]
            print("Header ribbon and theme toggle CSS removed from style.css!")

# 2. Remove the MODERN AGRI-TECH & HIGH-VISIBILITY AMCU REDESIGN SYSTEM block
redesign_start = text.find('/* ============================================================\n   MODERN AGRI-TECH & HIGH-VISIBILITY AMCU REDESIGN SYSTEM')
if redesign_start == -1:
    redesign_start = text.find('MODERN AGRI-TECH & HIGH-VISIBILITY AMCU REDESIGN SYSTEM')
    if redesign_start != -1:
        # backtrack to preceding comment
        c_start = text.rfind('/*', 0, redesign_start)
        if c_start != -1:
            redesign_start = c_start

passbook_kpi_marker = '/* Compact Passbook KPI Cards & Zero Wasted Space */'
pos_kpi = text.find(passbook_kpi_marker)

if redesign_start != -1 and pos_kpi != -1 and redesign_start < pos_kpi:
    text = text[:redesign_start] + text[pos_kpi:]
    print("MODERN AGRI-TECH redesign system removed from style.css!")
else:
    print(f"WARNING: redesign_start={redesign_start}, pos_kpi={pos_kpi}")

# 3. Append the Farmer Mobile Smart Card View CSS
farmer_mobile_css = f"""

/* ============================================================
   FARMER MOBILE SMART CARD VIEW (As per user uploaded design)
============================================================ */
.farmer-mobile-container {{
  max-width: 440px;
  margin: 0 auto 24px auto;
  background: #090e17;
  border: 1px solid #1e293b;
  border-radius: 28px;
  padding: 20px 18px;
  color: #f8fafc;
  display: flex;
  flex-direction: column;
  gap: 16px;
  box-shadow: 0 16px 40px rgba(0, 0, 0, 0.4);
}}

.farmer-profile-bar {{
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 4px 6px 6px 6px;
}}

.farmer-profile-info {{
  display: flex;
  align-items: center;
  gap: 12px;
}}

.farmer-avatar-circle {{
  width: 44px;
  height: 44px;
  border-radius: 50%;
  background: #059669;
  color: #ffffff;
  font-weight: 800;
  font-size: 1.05rem;
  display: flex;
  align-items: center;
  justify-content: center;
  letter-spacing: 0.5px;
  box-shadow: 0 0 12px rgba(5, 150, 105, 0.4);
}}

.farmer-name-text {{
  font-size: 1.05rem;
  font-weight: 800;
  color: #ffffff;
  margin: 0;
  line-height: 1.2;
}}

.farmer-meta-text {{
  font-size: 0.72rem;
  color: #94a3b8;
  font-family: monospace;
  margin-top: 3px;
}}

.farmer-kyc-pill {{
  font-size: 0.68rem;
  font-weight: 700;
  color: #34d399;
  background: rgba(6, 78, 59, 0.6);
  border: 1px solid #065f46;
  padding: 4px 10px;
  border-radius: 9999px;
  display: inline-flex;
  align-items: center;
  gap: 5px;
}}

/* 1. Collection Slip Card */
.farmer-slip-card {{
  background: linear-gradient(135deg, rgba(6, 78, 59, 0.35) 0%, #0f172a 50%, #020617 100%);
  border: 2px solid rgba(16, 185, 129, 0.35);
  border-radius: 24px;
  padding: 18px 16px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
}}

.farmer-slip-top {{
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 0.78rem;
  font-weight: 700;
  margin-bottom: 12px;
}}

.farmer-slip-shift {{
  color: #34d399;
  display: flex;
  align-items: center;
  gap: 6px;
}}

.farmer-pulse-dot {{
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #34d399;
  box-shadow: 0 0 8px #34d399;
  animation: pulse-ring 2s infinite;
}}

.farmer-slip-time {{
  color: #94a3b8;
  font-family: monospace;
}}

.farmer-slip-hero {{
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 14px;
}}

.farmer-slip-qty {{
  font-size: 1.85rem;
  font-weight: 900;
  color: #ffffff;
  font-family: monospace;
  line-height: 1;
}}

.farmer-slip-qty-unit {{
  font-size: 0.85rem;
  font-weight: 500;
  color: #94a3b8;
}}

.farmer-slip-sub {{
  font-size: 0.72rem;
  color: #94a3b8;
  font-weight: 500;
  margin-top: 4px;
}}

.farmer-slip-amount-box {{
  text-align: right;
}}

.farmer-slip-amount {{
  font-size: 1.45rem;
  font-weight: 900;
  color: #34d399;
  font-family: monospace;
  line-height: 1;
}}

.farmer-slip-rate {{
  font-size: 0.7rem;
  color: #94a3b8;
  font-family: monospace;
  display: block;
  margin-top: 4px;
}}

.farmer-slip-params {{
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  background: rgba(2, 6, 23, 0.75);
  border: 1px solid #1e293b;
  border-radius: 14px;
  padding: 10px 6px;
  text-align: center;
  margin-bottom: 14px;
}}

.farmer-param-col.border-center {{
  border-left: 1px solid #1e293b;
  border-right: 1px solid #1e293b;
}}

.farmer-param-label {{
  font-size: 0.65rem;
  font-weight: 700;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}}

.farmer-param-val {{
  font-size: 0.95rem;
  font-weight: 800;
  color: #ffffff;
  font-family: monospace;
  margin-top: 2px;
}}

.farmer-param-val.emerald {{
  color: #34d399;
}}

.farmer-slip-whatsapp-btn {{
  width: 100%;
  padding: 11px;
  background: #059669;
  color: #ffffff;
  border: none;
  border-radius: 14px;
  font-size: 0.82rem;
  font-weight: 800;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  box-shadow: 0 4px 14px rgba(5, 150, 105, 0.4);
  transition: all 0.2s ease;
}}

.farmer-slip-whatsapp-btn:hover {{
  background: #10b981;
  transform: translateY(-1px);
}}

/* 2. Cycle Payout Status Card */
.farmer-cycle-card {{
  background: rgba(15, 23, 42, 0.6);
  border: 1px solid #1e293b;
  border-radius: 24px;
  padding: 16px;
}}

.farmer-cycle-top {{
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}}

.farmer-cycle-title {{
  font-size: 0.85rem;
  font-weight: 800;
  color: #ffffff;
  margin: 0;
}}

.farmer-cycle-disbursing {{
  font-size: 0.72rem;
  font-weight: 800;
  color: #fbbf24;
  font-family: monospace;
}}

.farmer-cycle-box {{
  background: #020617;
  border: 1px solid #1e293b;
  border-radius: 16px;
  padding: 12px 14px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  font-size: 0.78rem;
}}

.farmer-cycle-row {{
  display: flex;
  justify-content: space-between;
  color: #cbd5e1;
}}

.farmer-cycle-row.amber {{
  color: #fbbf24;
}}

.farmer-cycle-row.net {{
  border-top: 1px solid #1e293b;
  padding-top: 8px;
  font-weight: 800;
  font-size: 0.88rem;
  color: #34d399;
}}

.farmer-cycle-num {{
  font-family: monospace;
  font-weight: 700;
  color: #ffffff;
}}

.farmer-cycle-num.amber {{
  color: #fbbf24;
}}

.farmer-cycle-net-num {{
  font-family: monospace;
  font-weight: 900;
  color: #34d399;
}}

.farmer-steps-row {{
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 4px;
  text-align: center;
  font-size: 0.68rem;
  font-weight: 800;
  margin-top: 12px;
}}

.farmer-step-col.active {{
  color: #34d399;
}}

.farmer-step-col.pending {{
  color: #fbbf24;
}}

/* 3. Quality Trend Card */
.farmer-trend-card {{
  background: rgba(15, 23, 42, 0.6);
  border: 1px solid #1e293b;
  border-radius: 24px;
  padding: 16px;
}}

.farmer-trend-top {{
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}}

.farmer-trend-title {{
  font-size: 0.85rem;
  font-weight: 800;
  color: #ffffff;
  margin: 0;
}}

.farmer-trend-avg {{
  font-size: 0.72rem;
  font-weight: 800;
  color: #34d399;
  font-family: monospace;
}}

.farmer-trend-bars-row {{
  display: flex;
  align-items: flex-end;
  gap: 8px;
  height: 64px;
  padding: 0 4px;
}}

.farmer-bar-wrap {{
  flex: 1;
  height: 100%;
  display: flex;
  align-items: flex-end;
}}

.farmer-bar {{
  width: 100%;
  background: #1e293b;
  border-radius: 4px 4px 0 0;
  transition: all 0.2s ease;
}}

.farmer-bar-wrap:hover .farmer-bar,
.farmer-bar.active {{
  background: #10b981;
  box-shadow: 0 0 10px rgba(16, 185, 129, 0.4);
}}

.farmer-trend-days-row {{
  display: flex;
  justify-content: space-between;
  font-size: 0.65rem;
  font-family: monospace;
  color: #64748b;
  margin-top: 6px;
  padding: 0 4px;
}}

.farmer-trend-days-row span.active-day {{
  color: #34d399;
  font-weight: 800;
}}
""".replace('\n', nl)

text = text + farmer_mobile_css

with open(path, 'w', encoding='utf-8') as f:
    f.write(text)

print("style.css updated successfully!")
