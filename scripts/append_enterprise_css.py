css_snippet = """
/* ============================================================ */
/* ENTERPRISE REDESIGN SUITE (V4.8 ENTERPRISE MATCHING DESIGNS) */
/* ============================================================ */

/* --- 1. ENTERPRISE TOP NAVIGATION BAR --- */
.enterprise-top-nav {
  position: sticky;
  top: 0;
  z-index: 1000;
  width: 100%;
  background-color: #0b1e42;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.25);
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}

.top-brand-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 24px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}

.top-brand-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.brand-title-wrap {
  display: flex;
  align-items: center;
  gap: 8px;
}

.brand-icon-drop {
  font-size: 1.3rem;
  color: #3b82f6;
}

.brand-name {
  font-size: 1.15rem;
  font-weight: 800;
  color: #ffffff;
  letter-spacing: 0.5px;
}

.brand-badge-enterprise {
  background: #1d4ed8;
  color: #ffffff;
  font-size: 0.65rem;
  font-weight: 700;
  padding: 2px 7px;
  border-radius: 4px;
  letter-spacing: 0.5px;
}

.center-status-pill {
  display: flex;
  align-items: center;
  gap: 6px;
  background: rgba(34, 197, 94, 0.12);
  border: 1px solid rgba(34, 197, 94, 0.35);
  color: #4ade80;
  font-size: 0.75rem;
  font-weight: 600;
  padding: 4px 12px;
  border-radius: 20px;
}

.top-brand-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.operator-info-wrap {
  text-align: right;
  line-height: 1.25;
}

.operator-name {
  font-size: 0.85rem;
  font-weight: 600;
  color: #f8fafc;
}

.operator-title {
  font-size: 0.72rem;
  color: #94a3b8;
}

.operator-avatar-circle {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  background: #2563eb;
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 0.85rem;
}

.top-btn-logout {
  display: flex;
  align-items: center;
  gap: 6px;
  background: #dc2626;
  color: #ffffff;
  border: none;
  padding: 6px 14px;
  border-radius: 6px;
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s;
}

.top-btn-logout:hover {
  background: #b91c1c;
}

.top-nav-tabs-row {
  background: #0f2757;
  padding: 0 20px;
  display: flex;
  align-items: center;
  overflow-x: auto;
}

.top-horizontal-nav {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 6px 0;
}

.top-nav-tab {
  background: transparent;
  border: none;
  color: #cbd5e1;
  padding: 7px 14px;
  border-radius: 20px;
  font-size: 0.82rem;
  font-weight: 600;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 7px;
  transition: all 0.2s ease;
  white-space: nowrap;
}

.top-nav-tab:hover {
  background: rgba(255, 255, 255, 0.08);
  color: #ffffff;
}

.top-nav-tab.active {
  background: #ffffff !important;
  color: #0b1e42 !important;
  font-weight: 700 !important;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15) !important;
}

.top-nav-tab.active i {
  color: #2563eb !important;
}

.nav-new-pill {
  background: #f59e0b;
  color: #ffffff;
  font-size: 0.65rem;
  font-weight: 700;
  padding: 1px 6px;
  border-radius: 10px;
  margin-left: 2px;
}

.nav-mini-badge {
  background: #10b981;
  color: #ffffff;
  font-size: 0.65rem;
  font-weight: 700;
  padding: 1px 6px;
  border-radius: 10px;
  margin-left: 2px;
}

/* Fullwidth container overrides */
.enterprise-fullwidth {
  width: 100% !important;
  max-width: 100% !important;
  margin: 0 !important;
  padding: 0 !important;
}

.enterprise-content-full {
  width: 100% !important;
  max-width: 1500px !important;
  margin: 0 auto !important;
  padding: 20px 24px !important;
}

/* --- 2. PROFILES & DIRECTORY SUBNAV BAR --- */
.profiles-subnav-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 8px 16px;
  margin-bottom: 20px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
  flex-wrap: wrap;
  gap: 12px;
}

.profiles-subnav-left,
.profiles-subnav-right {
  display: flex;
  align-items: center;
  gap: 10px;
}

.profiles-subnav-pill {
  background: #f8fafc;
  border: 1px solid #cbd5e1;
  color: #475569;
  padding: 8px 16px;
  border-radius: 8px;
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 8px;
  transition: all 0.2s;
}

.profiles-subnav-pill:hover {
  background: #f1f5f9;
  color: #0f172a;
}

.profiles-subnav-pill.active-orange {
  background: #f59e0b !important;
  border-color: #f59e0b !important;
  color: #ffffff !important;
  box-shadow: 0 2px 6px rgba(245, 158, 11, 0.35) !important;
}

.profiles-subnav-pill.active-blue {
  background: #2563eb !important;
  border-color: #2563eb !important;
  color: #ffffff !important;
}

.subnav-count-badge {
  font-size: 0.72rem;
  font-weight: 700;
  padding: 2px 7px;
  border-radius: 10px;
  margin-left: 4px;
}

.subnav-count-badge.green-badge {
  background: #dcfce7;
  color: #166534;
}

.subnav-count-badge.amber-badge {
  background: #fef3c7;
  color: #b45309;
}

.btn-outline-subnav {
  background: #ffffff;
  border: 1px solid #cbd5e1;
  color: #334155;
  padding: 8px 14px;
  border-radius: 8px;
  font-size: 0.82rem;
  font-weight: 600;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 6px;
}

.btn-primary-subnav {
  background: #2563eb;
  border: none;
  color: #ffffff;
  padding: 8px 16px;
  border-radius: 8px;
  font-size: 0.82rem;
  font-weight: 600;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 6px;
  box-shadow: 0 2px 6px rgba(37, 99, 235, 0.3);
}

.profiles-page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
  flex-wrap: wrap;
  gap: 12px;
}

.profiles-title-group {
  display: flex;
  align-items: center;
  gap: 12px;
}

.profiles-title-icon-box {
  width: 44px;
  height: 44px;
  border-radius: 10px;
  background: #eff6ff;
  color: #2563eb;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.25rem;
}

.profiles-main-title {
  font-size: 1.2rem;
  font-weight: 700;
  color: #0f172a;
  margin: 0;
}

.profiles-sub-text {
  font-size: 0.82rem;
  color: #64748b;
  margin: 2px 0 0 0;
}

.profiles-center-meta-pill {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  padding: 6px 14px;
  border-radius: 20px;
  font-size: 0.8rem;
  color: #475569;
}

.member-reg-form-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}

.reg-form-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid #f1f5f9;
}

.reg-form-title-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.reg-plus-badge {
  width: 24px;
  height: 24px;
  border-radius: 6px;
  background: #2563eb;
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.75rem;
}

.reg-title-text {
  font-size: 0.95rem;
  font-weight: 700;
  color: #0f172a;
}

.reg-enrollment-tag {
  background: #eff6ff;
  color: #2563eb;
  font-size: 0.72rem;
  font-weight: 600;
  padding: 2px 8px;
  border-radius: 4px;
}

.reg-form-auto-id {
  font-size: 0.8rem;
  color: #64748b;
}

.auto-id-dot {
  color: #f59e0b;
}

.reg-form-grid-4 {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 14px;
}

@media (max-width: 1024px) {
  .reg-form-grid-4 {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 640px) {
  .reg-form-grid-4 {
    grid-template-columns: 1fr;
  }
}

.reg-field-group {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.reg-label {
  font-size: 0.78rem;
  font-weight: 600;
  color: #475569;
}

.reg-input-field {
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  padding: 8px 12px;
  font-size: 0.85rem;
  color: #0f172a;
  outline: none;
  transition: border 0.2s;
}

.reg-input-field:focus {
  border-color: #2563eb;
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.1);
}

.input-with-action {
  display: flex;
  align-items: center;
  position: relative;
}

.input-with-action input {
  width: 100%;
  padding-right: 75px;
}

.btn-field-lock {
  position: absolute;
  right: 6px;
  background: #e2e8f0;
  border: none;
  color: #475569;
  font-size: 0.7rem;
  font-weight: 700;
  padding: 4px 8px;
  border-radius: 4px;
}

.btn-field-suggest {
  position: absolute;
  right: 6px;
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  color: #2563eb;
  font-size: 0.72rem;
  font-weight: 600;
  padding: 4px 8px;
  border-radius: 4px;
  cursor: pointer;
}

.input-phone-wrap {
  display: flex;
  align-items: center;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  overflow: hidden;
}

.phone-prefix {
  background: #f8fafc;
  padding: 8px 10px;
  font-size: 0.82rem;
  font-weight: 600;
  color: #64748b;
  border-right: 1px solid #cbd5e1;
}

.phone-field {
  border: none !important;
  border-radius: 0 !important;
  width: 100%;
}

.reg-rfid-row {
  display: flex;
  align-items: flex-end;
  gap: 12px;
  flex-wrap: wrap;
}

.reg-rfid-field-wrap {
  flex: 1;
  min-width: 240px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.btn-rfid-scan {
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  color: #2563eb;
  padding: 9px 16px;
  border-radius: 8px;
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 6px;
}

.btn-rfid-clear {
  background: #f1f5f9;
  border: 1px solid #cbd5e1;
  color: #64748b;
  padding: 9px 16px;
  border-radius: 8px;
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
}

.btn-rfid-submit {
  background: #10b981;
  border: none;
  color: #ffffff;
  padding: 9px 20px;
  border-radius: 8px;
  font-size: 0.85rem;
  font-weight: 700;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 6px;
  box-shadow: 0 2px 6px rgba(16, 185, 129, 0.3);
}

.member-directory-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}

.directory-card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
  flex-wrap: wrap;
  gap: 12px;
}

.directory-title-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.dir-dot {
  color: #2563eb;
}

.dir-title {
  font-size: 1rem;
  font-weight: 700;
  color: #0f172a;
}

.dir-count-badge {
  background: #f1f5f9;
  color: #475569;
  font-size: 0.75rem;
  font-weight: 600;
  padding: 3px 10px;
  border-radius: 20px;
}

.directory-toolbar-right {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.dir-search-input {
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  padding: 7px 12px;
  font-size: 0.82rem;
  width: 260px;
}

.dir-status-select {
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  padding: 7px 12px;
  font-size: 0.82rem;
  color: #334155;
}

.btn-dir-refresh {
  background: #ffffff;
  border: 1px solid #cbd5e1;
  color: #475569;
  padding: 7px 12px;
  border-radius: 8px;
  font-size: 0.82rem;
  cursor: pointer;
}

.enterprise-members-table {
  width: 100%;
  border-collapse: separate;
  border-spacing: 0;
}

.enterprise-members-table th {
  background: #f8fafc;
  color: #475569;
  font-size: 0.75rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  padding: 12px 14px;
  border-bottom: 1px solid #e2e8f0;
  text-align: left;
}

.enterprise-members-table td {
  padding: 12px 14px;
  border-bottom: 1px solid #f1f5f9;
  font-size: 0.85rem;
  color: #1e293b;
  vertical-align: middle;
}

.directory-card-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 16px;
  padding-top: 14px;
  border-top: 1px solid #f1f5f9;
  flex-wrap: wrap;
  gap: 12px;
}

.enterprise-hotkeys-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #0b1e42;
  color: #cbd5e1;
  padding: 10px 20px;
  border-radius: 10px;
  margin-top: 24px;
  font-size: 0.78rem;
  flex-wrap: wrap;
  gap: 12px;
}

.enterprise-hotkeys-footer kbd {
  background: #1e293b;
  color: #93c5fd;
  border: 1px solid #334155;
  padding: 2px 6px;
  border-radius: 4px;
  font-family: monospace;
  font-weight: 700;
  margin-right: 3px;
}

/* --- 3. AI INSIGHTS --- */
.ai-insights-page-wrapper {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.ai-header-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 16px 20px;
}

.ai-header-left {
  display: flex;
  align-items: center;
  gap: 14px;
}

.ai-purple-icon-box {
  width: 44px;
  height: 44px;
  border-radius: 10px;
  background: #f3e8ff;
  color: #9333ea;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.3rem;
}

.ai-main-title {
  font-size: 1.2rem;
  font-weight: 700;
  color: #0f172a;
  margin: 0;
}

.ai-main-sub {
  font-size: 0.82rem;
  color: #64748b;
  margin: 2px 0 0 0;
}

.btn-ai-refresh {
  background: #ffffff;
  border: 1px solid #cbd5e1;
  color: #475569;
  padding: 8px 14px;
  border-radius: 8px;
  font-size: 0.82rem;
  font-weight: 600;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 6px;
}

.ai-kpi-3grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 18px;
}

@media (max-width: 768px) {
  .ai-kpi-3grid {
    grid-template-columns: 1fr;
  }
}

.ai-kpi-card {
  background: #ffffff;
  border-radius: 12px;
  padding: 20px;
  border: 1px solid #e2e8f0;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}

.ai-kpi-card.card-green-tint {
  border-top: 4px solid #10b981;
}

.ai-kpi-card.card-blue-tint {
  border-top: 4px solid #2563eb;
}

.ai-kpi-card.card-red-tint {
  border-top: 4px solid #ef4444;
}

.ai-kpi-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.ai-kpi-lbl {
  font-size: 0.75rem;
  font-weight: 700;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.ai-kpi-val {
  font-size: 1.8rem;
  font-weight: 800;
  margin-bottom: 6px;
}

.ai-kpi-note {
  font-size: 0.78rem;
  color: #64748b;
  display: flex;
  align-items: center;
  gap: 6px;
}

.ai-advisory-cards-stack {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.ai-banner-card {
  display: flex;
  gap: 16px;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 20px;
}

.ai-banner-icon-box {
  width: 44px;
  height: 44px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.25rem;
  flex-shrink: 0;
}

.ai-banner-icon-box.purple-tint {
  background: #f3e8ff;
  color: #9333ea;
}

.ai-banner-icon-box.green-tint {
  background: #dcfce7;
  color: #166534;
}

.ai-banner-title {
  font-size: 1rem;
  font-weight: 700;
  color: #0f172a;
  margin: 0 0 6px 0;
}

.ai-banner-text {
  font-size: 0.88rem;
  color: #334155;
  line-height: 1.5;
  margin: 0;
}

.ai-page-footer {
  text-align: center;
  font-size: 0.8rem;
  color: #94a3b8;
  margin-top: 10px;
}

/* --- 4. CENTRAL DISPUTE INBOX --- */
.disputes-page-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}

.disputes-header-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-bottom: 16px;
  border-bottom: 1px solid #f1f5f9;
  flex-wrap: wrap;
  gap: 12px;
}

.disputes-header-left {
  display: flex;
  align-items: center;
  gap: 14px;
}

.disputes-icon-square {
  width: 44px;
  height: 44px;
  border-radius: 10px;
  background: #eff6ff;
  color: #2563eb;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.3rem;
}

.disputes-title {
  font-size: 1.2rem;
  font-weight: 700;
  color: #0f172a;
  margin: 0;
}

.disputes-live-badge {
  background: #dcfce7;
  color: #166534;
  font-size: 0.72rem;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 12px;
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.disputes-amcu-badge {
  background: #f1f5f9;
  color: #475569;
  font-size: 0.72rem;
  font-weight: 600;
  padding: 2px 8px;
  border-radius: 6px;
}

.disputes-subtitle {
  font-size: 0.82rem;
  color: #64748b;
  margin: 4px 0 0 0;
}

.disputes-header-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.btn-dispute-export {
  background: #ffffff;
  border: 1px solid #cbd5e1;
  color: #334155;
  padding: 8px 14px;
  border-radius: 8px;
  font-size: 0.82rem;
  font-weight: 600;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 6px;
}

.btn-dispute-refresh {
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  color: #2563eb;
  padding: 8px 14px;
  border-radius: 8px;
  font-size: 0.82rem;
  font-weight: 600;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 6px;
}

.disputes-toolbar-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin: 16px 0;
  flex-wrap: wrap;
  gap: 12px;
}

.dispute-status-tabs {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.btn-dispute-tab {
  background: #f8fafc;
  border: 1px solid #cbd5e1;
  color: #475569;
  padding: 6px 14px;
  border-radius: 20px;
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-dispute-tab.active {
  background: #2563eb;
  border-color: #2563eb;
  color: #ffffff;
  box-shadow: 0 2px 6px rgba(37, 99, 235, 0.3);
}

.dispute-filter-controls {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.dispute-date-range {
  display: flex;
  align-items: center;
  gap: 6px;
  background: #f8fafc;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  padding: 4px 10px;
  font-size: 0.8rem;
  color: #64748b;
}

.dispute-input-sm {
  border: none;
  background: transparent;
  font-size: 0.8rem;
  color: #334155;
  outline: none;
}

.dispute-select-sm {
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  padding: 6px 10px;
  font-size: 0.8rem;
  color: #334155;
}

.dispute-search-box {
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  padding: 6px 12px;
  font-size: 0.8rem;
  width: 220px;
}

.enterprise-disputes-table {
  width: 100%;
  border-collapse: separate;
  border-spacing: 0;
}

.enterprise-disputes-table th {
  background: #f8fafc;
  color: #475569;
  font-size: 0.74rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  padding: 12px 14px;
  border-bottom: 1px solid #e2e8f0;
  text-align: left;
}

.enterprise-disputes-table td {
  padding: 12px 14px;
  border-bottom: 1px solid #f1f5f9;
  font-size: 0.85rem;
  color: #1e293b;
  vertical-align: top;
}

.disputes-footer-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 16px;
  padding-top: 14px;
  border-top: 1px solid #f1f5f9;
  flex-wrap: wrap;
  gap: 12px;
  font-size: 0.85rem;
  color: #64748b;
}

/* Dispute Table Inner Elements */
.dispute-entry-box {
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  border-radius: 6px;
  padding: 8px 10px;
  font-size: 0.8rem;
  line-height: 1.4;
}

.dispute-entry-header {
  font-weight: 700;
  color: #166534;
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 4px;
}

.dispute-audit-link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: #2563eb;
  font-weight: 600;
  font-size: 0.75rem;
  cursor: pointer;
  margin-top: 4px;
  text-decoration: none;
}

.dispute-audit-link:hover {
  text-decoration: underline;
}

.dispute-query-bubble {
  background: #fffbeb;
  border-left: 3px solid #f59e0b;
  border-radius: 4px;
  padding: 8px 12px;
  font-size: 0.82rem;
  color: #92400e;
  font-style: italic;
}

.dispute-res-note-box {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 8px 10px;
  font-size: 0.8rem;
  color: #334155;
}

.dispute-res-header {
  color: #166534;
  font-weight: 700;
  margin-bottom: 4px;
}

/* Status Pills */
.badge-status-pill {
  display: inline-block;
  padding: 3px 10px;
  border-radius: 12px;
  font-size: 0.72rem;
  font-weight: 700;
  text-transform: uppercase;
}

.badge-status-pill.resolved {
  background: #dcfce7;
  color: #15803d;
}

.badge-status-pill.pending {
  background: #fee2e2;
  color: #b91c1c;
}

.badge-status-pill.investigating {
  background: #fef3c7;
  color: #b45309;
}

/* --- 5. MEMBER ACCOUNT & PAYOUT (Matching member payment.png) --- */
.payout-top-subnav {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 8px 16px;
  margin-bottom: 16px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
  flex-wrap: wrap;
  gap: 12px;
}

.payout-subnav-left,
.payout-subnav-right {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.payout-subnav-tab {
  background: #f8fafc;
  border: 1px solid #cbd5e1;
  color: #475569;
  padding: 7px 16px;
  border-radius: 8px;
  font-size: 0.82rem;
  font-weight: 600;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 6px;
  transition: all 0.2s;
}

.payout-subnav-tab:hover {
  background: #f1f5f9;
  color: #0f172a;
}

.payout-subnav-tab.active {
  background: #0b1e42 !important;
  border-color: #0b1e42 !important;
  color: #ffffff !important;
  box-shadow: 0 2px 6px rgba(11, 30, 66, 0.3) !important;
}

.btn-payout-green {
  background: #10b981;
  border: none;
  color: #ffffff;
  padding: 7px 16px;
  border-radius: 8px;
  font-size: 0.82rem;
  font-weight: 600;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 6px;
}

.btn-payout-navy {
  background: #0b1e42;
  border: none;
  color: #ffffff;
  padding: 7px 16px;
  border-radius: 8px;
  font-size: 0.82rem;
  font-weight: 600;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 6px;
}

.payout-member-selector-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 14px 20px;
  margin-bottom: 18px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
  flex-wrap: wrap;
  gap: 14px;
}

.payout-member-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.payout-member-avatar {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: #eff6ff;
  color: #2563eb;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 1.1rem;
}

.payout-member-select-box {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.payout-member-dropdown {
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  padding: 6px 12px;
  font-size: 0.95rem;
  font-weight: 700;
  color: #0f172a;
  outline: none;
  background: #ffffff;
}

.payout-member-caption {
  font-size: 0.78rem;
  color: #64748b;
}

.payout-period-right {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 0.85rem;
  color: #475569;
}

.payout-period-box {
  display: flex;
  align-items: center;
  gap: 6px;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  padding: 4px 10px;
  background: #ffffff;
}

.payout-period-box input {
  border: none;
  font-size: 0.85rem;
  color: #0f172a;
  outline: none;
}

.payout-kpi-6grid {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 12px;
  margin: 18px 0;
}

@media (max-width: 1200px) {
  .payout-kpi-6grid {
    grid-template-columns: repeat(3, 1fr);
  }
}

@media (max-width: 640px) {
  .payout-kpi-6grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

.payout-kpi-box {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}

.payout-kpi-box.kpi-total-members {
  border-left: 4px solid #6366f1;
}

.payout-kpi-box.kpi-milk-credits {
  border-left: 4px solid #10b981;
}

.payout-kpi-box.kpi-feed-deductions {
  border-left: 4px solid #ef4444;
}

.payout-kpi-box.kpi-open-advances {
  border-left: 4px solid #f59e0b;
}

.payout-kpi-box.kpi-net-payable {
  border-left: 4px solid #0284c7;
}

.payout-kpi-box.kpi-settled-ratio {
  border-left: 4px solid #15803d;
}

.payout-kpi-title {
  font-size: 0.72rem;
  font-weight: 700;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.payout-kpi-number {
  font-size: 1.5rem;
  font-weight: 800;
  color: #0f172a;
}

.payout-kpi-sub {
  font-size: 0.75rem;
  color: #64748b;
}

/* Overall Payout Table (matching member payment.png) */
.enterprise-overall-payout-table {
  width: 100%;
  border-collapse: separate;
  border-spacing: 0;
}

.enterprise-overall-payout-table th {
  background: #f8fafc;
  color: #475569;
  font-size: 0.74rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  padding: 12px 14px;
  border-bottom: 1px solid #e2e8f0;
  text-align: left;
}

.enterprise-overall-payout-table td {
  padding: 12px 14px;
  border-bottom: 1px solid #f1f5f9;
  font-size: 0.85rem;
  color: #1e293b;
  vertical-align: middle;
}

/* --- 6. FEED ORDERS 4-KPI GRID (Matching feed order.png) --- */
.feed-orders-kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 18px;
}

@media (max-width: 900px) {
  .feed-orders-kpi-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 500px) {
  .feed-orders-kpi-grid {
    grid-template-columns: 1fr;
  }
}

.feed-kpi-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 16px 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}

.feed-kpi-card-left {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.feed-kpi-card-label {
  font-size: 0.75rem;
  font-weight: 700;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.feed-kpi-card-val {
  font-size: 1.6rem;
  font-weight: 800;
  color: #0f172a;
}

.feed-kpi-card-sub {
  font-size: 0.75rem;
  color: #64748b;
}

.feed-kpi-icon-circle {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.2rem;
}

.feed-kpi-icon-circle.orange {
  background: #fff7ed;
  color: #f97316;
}

.feed-kpi-icon-circle.green {
  background: #f0fdf4;
  color: #16a34a;
}

.feed-kpi-icon-circle.blue {
  background: #eff6ff;
  color: #2563eb;
}

.feed-kpi-icon-circle.slate {
  background: #f8fafc;
  color: #475569;
}

/* --- 7. HARDWARE HUB & SETTINGS (Matching hardware connection.png & feed setting.png) --- */
.hw-busses-4grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 14px;
  margin: 16px 0;
}

@media (max-width: 900px) {
  .hw-busses-4grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

.hw-bus-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}

.hw-bus-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.hw-bus-title {
  font-size: 0.85rem;
  font-weight: 700;
  color: #0f172a;
  display: flex;
  align-items: center;
  gap: 6px;
}

.hw-bus-model {
  font-size: 0.72rem;
  color: #64748b;
}

.hw-bus-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 0.75rem;
  color: #475569;
  border-top: 1px solid #f1f5f9;
  padding-top: 6px;
  margin-top: 4px;
}

.hw-finding-card {
  border-radius: 10px;
  padding: 18px 20px;
  margin-bottom: 14px;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}

.hw-finding-card.critical {
  border-left: 5px solid #ef4444;
  background: #fffafa;
}

.hw-finding-card.warning {
  border-left: 5px solid #f59e0b;
  background: #fffdf5;
}

.hw-finding-card.advisory {
  border-left: 5px solid #3b82f6;
  background: #f8faff;
}

.hw-finding-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.5px;
}

.hw-finding-title {
  font-size: 1.15rem;
  font-weight: 800;
  color: #0f172a;
  margin: 0 0 12px 0;
}

.hw-finding-cols {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin-bottom: 14px;
}

.hw-finding-col-title {
  font-size: 0.7rem;
  font-weight: 700;
  color: #64748b;
  text-transform: uppercase;
  margin-bottom: 4px;
}

.hw-finding-col-text {
  font-size: 0.85rem;
  color: #334155;
  line-height: 1.4;
}

.hw-finding-actions-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-top: 1px solid rgba(0, 0, 0, 0.06);
  padding-top: 12px;
  flex-wrap: wrap;
  gap: 10px;
}

.hw-terminal-box {
  background: #0f172a;
  border-radius: 10px;
  padding: 16px;
  color: #38bdf8;
  font-family: monospace;
  font-size: 0.8rem;
  line-height: 1.5;
  height: 220px;
  overflow-y: auto;
}
"""

with open('frontend/style.css', 'a', encoding='utf-8') as f:
    f.write(css_snippet)

print("Appended complete CSS to style.css successfully.")
