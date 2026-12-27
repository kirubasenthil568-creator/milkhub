import re

# 1. Update style.css
with open("frontend/style.css", "r", encoding="utf-8") as f:
    css = f.read()

portal_css = """
/* ============================================================
   MEMBER ACCOUNT & PAYOUT PORTAL — MODERN REDESIGN
   ============================================================ */
.portal-redesign-wrap {
  background: #ffffff;
  border: 1px solid #e5e7eb;
  border-radius: 16px;
  padding: 24px 28px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
  font-family: 'Poppins', -apple-system, BlinkMacSystemFont, sans-serif;
  margin-bottom: 24px;
}

.portal-header-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 16px;
  margin-bottom: 20px;
}

.portal-member-profile {
  display: flex;
  align-items: center;
  gap: 14px;
  position: relative;
}

.portal-member-avatar {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  background: #e0f2fe;
  color: #0284c7;
  font-weight: 700;
  font-size: 1.15rem;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-shadow: 0 1px 2px rgba(2, 132, 199, 0.1);
}

.portal-member-details {
  display: flex;
  flex-direction: column;
  position: relative;
}

.portal-member-name-row {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  position: relative;
}

.portal-member-name {
  font-size: 1.05rem;
  font-weight: 700;
  color: #0f172a;
}

.portal-member-select-native {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  opacity: 0;
  cursor: pointer;
  z-index: 2;
}

.portal-select-arrow {
  font-size: 0.75rem;
  color: #64748b;
  pointer-events: none;
}

.portal-member-sub {
  font-size: 0.82rem;
  color: #64748b;
  font-weight: 500;
  margin-top: 2px;
}

.portal-header-actions-group {
  display: flex;
  align-items: center;
  gap: 10px;
}

.portal-status-pill {
  font-weight: 600;
  font-size: 0.8rem;
  padding: 6px 14px;
  border-radius: 9999px;
  display: inline-flex;
  align-items: center;
  transition: all 0.2s ease;
}

.portal-status-pill.status-pending {
  background: #fef3c7;
  color: #b45309;
}

.portal-status-pill.status-settled {
  background: #dcfce7;
  color: #15803d;
}

.portal-btn-dark {
  background: #0f172a;
  color: #ffffff;
  border: none;
  font-weight: 600;
  font-size: 0.84rem;
  padding: 8px 18px;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.15s ease, transform 0.1s ease;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-family: inherit;
}

.portal-btn-dark:hover {
  background: #1e293b;
}

.portal-btn-dark:active {
  transform: scale(0.98);
}

.portal-btn-outline {
  background: #ffffff;
  color: #1e293b;
  border: 1px solid #e2e8f0;
  font-weight: 600;
  font-size: 0.84rem;
  padding: 8px 16px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.15s ease;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-family: inherit;
}

.portal-btn-outline:hover {
  background: #f8fafc;
  border-color: #cbd5e1;
}

.portal-more-wrap {
  position: relative;
}

.portal-btn-more {
  width: 38px;
  height: 38px;
  border-radius: 8px;
  border: 1px solid #e2e8f0;
  background: #ffffff;
  color: #64748b;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  font-size: 1rem;
  transition: all 0.15s ease;
}

.portal-btn-more:hover {
  background: #f8fafc;
  color: #0f172a;
  border-color: #cbd5e1;
}

.portal-more-dropdown {
  position: absolute;
  top: calc(100% + 6px);
  right: 0;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.1), 0 8px 10px -6px rgba(0, 0, 0, 0.05);
  min-width: 220px;
  z-index: 100;
  padding: 6px;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.portal-more-item {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding: 9px 12px;
  border: none;
  background: transparent;
  color: #334155;
  font-size: 0.84rem;
  font-weight: 500;
  border-radius: 6px;
  cursor: pointer;
  text-align: left;
  transition: background 0.15s ease;
  font-family: inherit;
}

.portal-more-item:hover {
  background: #f1f5f9;
  color: #0f172a;
}

/* Period Row */
.portal-period-row {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 22px;
  flex-wrap: wrap;
}

.portal-period-lbl {
  font-size: 0.84rem;
  color: #64748b;
  font-weight: 500;
}

.portal-date-box {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 6px 12px;
  display: inline-flex;
  align-items: center;
  transition: border-color 0.15s;
}

.portal-date-box:focus-within {
  border-color: #3b82f6;
  box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.1);
}

.portal-date-input {
  border: none;
  background: transparent;
  font-size: 0.84rem;
  font-weight: 500;
  color: #1e293b;
  outline: none;
  font-family: inherit;
  cursor: pointer;
}

.portal-period-arrow {
  color: #94a3b8;
  font-size: 0.9rem;
}

.portal-btn-refresh {
  background: transparent;
  border: none;
  color: #64748b;
  cursor: pointer;
  padding: 6px 8px;
  border-radius: 6px;
  font-size: 0.9rem;
  transition: color 0.15s, background 0.15s;
}

.portal-btn-refresh:hover {
  color: #1F4EAA;
  background: #f1f5f9;
}

/* 4 KPI Cards Grid */
.portal-kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 20px;
}

@media (max-width: 960px) {
  .portal-kpi-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 520px) {
  .portal-kpi-grid {
    grid-template-columns: 1fr;
  }
}

.portal-kpi-card {
  background: #ffffff;
  border: 1px solid #e5e7eb;
  border-radius: 12px;
  padding: 16px 20px;
  display: flex;
  flex-direction: column;
  transition: box-shadow 0.15s ease, border-color 0.15s ease;
}

.portal-kpi-card:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.03);
}

.portal-kpi-lbl {
  font-size: 0.82rem;
  color: #64748b;
  font-weight: 500;
  margin-bottom: 4px;
}

.portal-kpi-val {
  font-size: 1.6rem;
  font-weight: 800;
  color: #0f172a;
  letter-spacing: -0.3px;
}

.portal-kpi-val.val-credits {
  color: #15803d;
}

.portal-kpi-val.val-debits {
  color: #b91c1c;
}

.portal-kpi-card.net-alert {
  border: 1.5px solid #991b1b;
}

.portal-kpi-card.net-positive {
  border: 1.5px solid #2563eb;
}

.portal-kpi-val.val-net-neg {
  color: #991b1b;
}

.portal-kpi-val.val-net-pos {
  color: #1d4ed8;
}

/* Equation Reconciliation Strip */
.portal-equation-strip {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 24px;
  flex-wrap: wrap;
}

.portal-eq-box {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 6px 14px;
  display: flex;
  flex-direction: column;
  align-items: center;
  min-width: 80px;
}

.portal-eq-lbl {
  font-size: 0.72rem;
  color: #64748b;
  font-weight: 500;
}

.portal-eq-val {
  font-size: 0.95rem;
  font-weight: 700;
  color: #0f172a;
  margin-top: 1px;
}

.portal-eq-op {
  font-size: 1.1rem;
  font-weight: 600;
  color: #64748b;
  padding: 0 2px;
}

.portal-eq-val.val-credits { color: #15803d; }
.portal-eq-val.val-debits { color: #b91c1c; }
.portal-eq-val.val-net-neg { color: #991b1b; }
.portal-eq-val.val-net-pos { color: #1d4ed8; }

/* Minimalist Underline Tabs */
.portal-nav-underline {
  display: flex;
  align-items: center;
  gap: 24px;
  border-bottom: 1px solid #f1f5f9;
  margin-bottom: 20px;
  overflow-x: auto;
}

.portal-tab-underline {
  background: transparent;
  border: none;
  border-bottom: 2px solid transparent;
  color: #64748b;
  font-size: 0.92rem;
  font-weight: 600;
  padding: 10px 4px;
  cursor: pointer;
  transition: all 0.15s ease;
  white-space: nowrap;
  font-family: inherit;
}

.portal-tab-underline:hover {
  color: #0f172a;
}

.portal-tab-underline.active {
  color: #0f172a;
  border-bottom-color: #0f172a;
}

.portal-tab-badge-pill {
  font-size: 0.72rem;
  padding: 2px 6px;
  border-radius: 9999px;
  background: #f1f5f9;
  color: #475569;
  font-weight: 600;
  margin-left: 4px;
}

/* Modern Minimalist Ledger Table */
.portal-table-wrap {
  width: 100%;
  overflow-x: auto;
}

.portal-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.88rem;
}

.portal-th-row th {
  padding: 12px 16px;
  font-weight: 600;
  color: #64748b;
  border-bottom: 1px solid #e5e7eb;
  font-size: 0.82rem;
  text-align: left;
}

.portal-table td {
  padding: 14px 16px;
  color: #1e293b;
  border-bottom: 1px solid #f1f5f9;
  vertical-align: middle;
}

.portal-table tr:hover td {
  background: #fafafa;
}

.portal-action-square-btn {
  width: 32px;
  height: 32px;
  border-radius: 6px;
  border: 1px solid #e2e8f0;
  background: #ffffff;
  color: #64748b;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.15s ease;
  font-size: 0.8rem;
}

.portal-action-square-btn:hover {
  border-color: #cbd5e1;
  color: #ef4444;
  background: #fef2f2;
}
"""

if "MEMBER ACCOUNT & PAYOUT PORTAL — MODERN REDESIGN" not in css:
    with open("frontend/style.css", "a", encoding="utf-8") as f:
        f.write("\n" + portal_css + "\n")
    print("Appended portal redesign styles to style.css")
else:
    print("Redesign styles already present in style.css")
