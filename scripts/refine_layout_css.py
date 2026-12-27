css_refinement = """
/* ============================================================ */
/* PERFECT ALIGNMENT & RESPONSIVE POLISH REFINEMENTS            */
/* ============================================================ */

/* Top Subnav single-row flex alignment */
.payout-top-subnav {
  display: flex !important;
  align-items: center !important;
  justify-content: space-between !important;
  background: #ffffff !important;
  border: 1px solid #e2e8f0 !important;
  border-radius: 12px !important;
  padding: 8px 16px !important;
  margin-bottom: 16px !important;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04) !important;
  flex-wrap: nowrap !important;
  overflow-x: auto !important;
  gap: 12px !important;
  scrollbar-width: none !important;
}

.payout-top-subnav::-webkit-scrollbar {
  display: none !important;
}

.payout-subnav-left {
  display: flex !important;
  align-items: center !important;
  gap: 8px !important;
  flex-shrink: 0 !important;
}

.payout-subnav-right {
  display: flex !important;
  align-items: center !important;
  gap: 8px !important;
  flex-shrink: 0 !important;
}

.payout-subnav-tab {
  white-space: nowrap !important;
}

/* Disputes header & toolbar single-row flex */
.disputes-header-banner {
  display: flex !important;
  align-items: center !important;
  justify-content: space-between !important;
  padding-bottom: 16px !important;
  border-bottom: 1px solid #f1f5f9 !important;
  flex-wrap: nowrap !important;
  gap: 16px !important;
}

.disputes-header-left {
  display: flex !important;
  align-items: center !important;
  gap: 14px !important;
}

.disputes-header-actions {
  display: flex !important;
  align-items: center !important;
  gap: 10px !important;
  flex-shrink: 0 !important;
}

.disputes-toolbar-row {
  display: flex !important;
  align-items: center !important;
  justify-content: space-between !important;
  margin: 16px 0 !important;
  flex-wrap: nowrap !important;
  gap: 16px !important;
  overflow-x: auto !important;
  scrollbar-width: none !important;
}

.disputes-toolbar-row::-webkit-scrollbar {
  display: none !important;
}

.dispute-status-tabs {
  display: flex !important;
  align-items: center !important;
  gap: 8px !important;
  flex-shrink: 0 !important;
}

.btn-dispute-tab {
  white-space: nowrap !important;
}

.dispute-filter-controls {
  display: flex !important;
  align-items: center !important;
  gap: 10px !important;
  flex-shrink: 0 !important;
}

/* Directory Header Single-row Flex */
.directory-card-header {
  display: flex !important;
  align-items: center !important;
  justify-content: space-between !important;
  margin-bottom: 16px !important;
  flex-wrap: nowrap !important;
  gap: 16px !important;
}

.directory-toolbar-right {
  display: flex !important;
  align-items: center !important;
  gap: 10px !important;
  flex-shrink: 0 !important;
}

.profiles-subnav-bar {
  display: flex !important;
  align-items: center !important;
  justify-content: space-between !important;
  flex-wrap: nowrap !important;
  overflow-x: auto !important;
  gap: 12px !important;
  scrollbar-width: none !important;
}

.profiles-subnav-bar::-webkit-scrollbar {
  display: none !important;
}

.profiles-subnav-left, .profiles-subnav-right {
  display: flex !important;
  align-items: center !important;
  gap: 10px !important;
  flex-shrink: 0 !important;
}

.profiles-subnav-pill {
  white-space: nowrap !important;
}
"""

with open('frontend/style.css', 'a', encoding='utf-8') as f:
    f.write(css_refinement)

print("Appended layout refinement CSS to style.css.")
