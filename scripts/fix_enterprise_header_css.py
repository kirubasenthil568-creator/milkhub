header_fix_css = """
/* ============================================================ */
/* CRITICAL FIX: ENTERPRISE TOP NAV & HEADER ALIGNMENT          */
/* ============================================================ */

body {
  overflow-x: hidden !important;
}

.enterprise-top-nav {
  position: sticky !important;
  top: 0 !important;
  z-index: 1000 !important;
  width: 100% !important;
  background-color: #0b1e42 !important;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.25) !important;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08) !important;
}

.top-nav-brand-row {
  display: flex !important;
  align-items: center !important;
  justify-content: space-between !important;
  padding: 10px 24px !important;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08) !important;
  background: #0b1e42 !important;
  color: #ffffff !important;
  width: 100% !important;
  box-sizing: border-box !important;
}

.top-brand-left {
  display: flex !important;
  align-items: center !important;
  gap: 12px !important;
}

.top-brand-icon {
  width: 36px !important;
  height: 36px !important;
  border-radius: 8px !important;
  background: #2563eb !important;
  color: #ffffff !important;
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
  font-size: 1.1rem !important;
  flex-shrink: 0 !important;
}

.top-brand-info {
  display: flex !important;
  flex-direction: column !important;
  gap: 2px !important;
}

.top-brand-title {
  font-size: 1.15rem !important;
  font-weight: 800 !important;
  color: #ffffff !important;
  letter-spacing: 0.5px !important;
  display: flex !important;
  align-items: center !important;
  gap: 8px !important;
}

.top-version-badge {
  background: #1d4ed8 !important;
  color: #ffffff !important;
  font-size: 0.65rem !important;
  font-weight: 700 !important;
  padding: 2px 7px !important;
  border-radius: 4px !important;
  letter-spacing: 0.5px !important;
}

.top-brand-sub {
  font-size: 0.74rem !important;
  color: #94a3b8 !important;
}

.top-sync-status-pill {
  display: flex !important;
  align-items: center !important;
  gap: 6px !important;
  background: rgba(34, 197, 94, 0.12) !important;
  border: 1px solid rgba(34, 197, 94, 0.35) !important;
  color: #4ade80 !important;
  font-size: 0.75rem !important;
  font-weight: 600 !important;
  padding: 5px 14px !important;
  border-radius: 20px !important;
  white-space: nowrap !important;
}

.top-sync-dot {
  font-size: 0.55rem !important;
  color: #22c55e !important;
}

.top-operator-profile {
  display: flex !important;
  align-items: center !important;
  gap: 14px !important;
}

.operator-meta {
  display: flex !important;
  flex-direction: column !important;
  align-items: flex-end !important;
  line-height: 1.25 !important;
}

.operator-name {
  font-size: 0.85rem !important;
  font-weight: 700 !important;
  color: #f8fafc !important;
}

.operator-title {
  font-size: 0.72rem !important;
  color: #94a3b8 !important;
}

.operator-avatar-circle {
  width: 36px !important;
  height: 36px !important;
  border-radius: 50% !important;
  background: #2563eb !important;
  color: #ffffff !important;
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
  font-weight: 700 !important;
  font-size: 0.85rem !important;
  border: 2px solid rgba(255, 255, 255, 0.15) !important;
  flex-shrink: 0 !important;
}

.top-btn-logout {
  display: flex !important;
  align-items: center !important;
  gap: 6px !important;
  background: #dc2626 !important;
  color: #ffffff !important;
  border: none !important;
  padding: 6px 14px !important;
  border-radius: 6px !important;
  font-size: 0.8rem !important;
  font-weight: 600 !important;
  cursor: pointer !important;
  transition: background 0.2s !important;
  white-space: nowrap !important;
}

.top-btn-logout:hover {
  background: #b91c1c !important;
}

/* --- Enterprise Top Nav Row 2: Tabs --- */
.top-nav-tabs-row {
  background: #0f2757 !important;
  padding: 0 20px !important;
  display: flex !important;
  align-items: center !important;
  overflow-x: auto !important;
  scrollbar-width: none !important;
  -ms-overflow-style: none !important;
}

.top-nav-tabs-row::-webkit-scrollbar {
  display: none !important;
  width: 0 !important;
  height: 0 !important;
}

.top-horizontal-nav {
  display: flex !important;
  align-items: center !important;
  gap: 4px !important;
  padding: 6px 0 !important;
  white-space: nowrap !important;
}

.top-nav-tab {
  background: transparent !important;
  border: none !important;
  color: #cbd5e1 !important;
  padding: 7px 14px !important;
  border-radius: 20px !important;
  font-size: 0.82rem !important;
  font-weight: 600 !important;
  cursor: pointer !important;
  display: flex !important;
  align-items: center !important;
  gap: 7px !important;
  transition: all 0.2s ease !important;
  white-space: nowrap !important;
}

.top-nav-tab:hover {
  background: rgba(255, 255, 255, 0.08) !important;
  color: #ffffff !important;
}

.top-nav-tab.active {
  background: #ffffff !important;
  color: #0b1e42 !important;
  font-weight: 700 !important;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2) !important;
}

.top-nav-tab.active i {
  color: #2563eb !important;
}

/* Layout container fix */
.dashboard.enterprise-fullwidth {
  width: 100% !important;
  max-width: 100% !important;
  padding: 0 !important;
  margin: 0 !important;
  box-sizing: border-box !important;
  overflow-x: hidden !important;
}

.content.enterprise-content-full {
  width: 100% !important;
  max-width: 1440px !important;
  margin: 0 auto !important;
  padding: 20px 24px !important;
  box-sizing: border-box !important;
}
"""

with open('frontend/style.css', 'a', encoding='utf-8') as f:
    f.write(header_fix_css)

print("Appended header fix CSS to style.css.")
