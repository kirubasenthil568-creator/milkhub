import re

# 1. Update frontend/style.css
with open("frontend/style.css", "r", encoding="utf-8") as f:
    css = f.read()

neat_cattle_css = """
/* ============================================================
   LIVESTOCK TOOLBAR, CARDS & EMPTY STATE MODERN DESIGN
   ============================================================ */
.animals-header-bar {
  display: flex !important;
  justify-content: space-between !important;
  align-items: center !important;
  flex-wrap: wrap !important;
  gap: 16px !important;
  margin-bottom: 20px !important;
  padding-bottom: 16px !important;
  border-bottom: 1px solid #e2e8f0 !important;
}

.animals-header-info {
  display: flex;
  align-items: center;
  gap: 12px;
}

.animals-header-title-row {
  display: flex;
  align-items: center;
  gap: 14px;
}

.animals-header-icon-box {
  width: 44px;
  height: 44px;
  border-radius: 10px;
  background: #eff6ff;
  color: #1F4EAA;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.35rem;
  flex-shrink: 0;
  border: 1px solid #dbeafe;
  box-shadow: 0 1px 3px rgba(31, 78, 170, 0.08);
}

.animals-main-title {
  margin: 0;
  font-size: 1.18rem;
  font-weight: 700;
  color: #0f172a;
  display: flex;
  align-items: center;
  gap: 8px;
  line-height: 1.25;
  letter-spacing: -0.2px;
}

.animals-count-badge {
  display: inline-flex;
  align-items: center;
  padding: 2px 9px;
  border-radius: 12px;
  font-size: 0.75rem;
  font-weight: 600;
  background: #f1f5f9;
  color: #475569;
  border: 1px solid #e2e8f0;
}

.animals-sub-text {
  margin: 3px 0 0 0;
  font-size: 0.82rem;
  color: #64748b;
  line-height: 1.35;
  display: block;
}

.animals-filter-actions {
  display: flex !important;
  align-items: center !important;
  gap: 10px !important;
  flex-wrap: wrap !important;
}

.animals-filter-select {
  height: 38px !important;
  min-height: 38px !important;
  width: auto !important;
  min-width: 145px !important;
  max-width: 185px !important;
  padding: 0 28px 0 12px !important;
  font-size: 0.82rem !important;
  font-weight: 500 !important;
  font-family: 'Poppins', Arial, sans-serif !important;
  color: #334155 !important;
  background-color: #ffffff !important;
  border: 1px solid #cbd5e1 !important;
  border-radius: 8px !important;
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04) !important;
  cursor: pointer !important;
  appearance: none !important;
  -webkit-appearance: none !important;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 24 24' fill='none' stroke='%2364748b' stroke-width='2.5' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpolyline points='6 9 12 15 18 9'%3E%3C/polyline%3E%3C/svg%3E") !important;
  background-repeat: no-repeat !important;
  background-position: right 10px center !important;
  background-size: 11px !important;
  transition: border-color 0.18s ease, box-shadow 0.18s ease, background-color 0.18s ease !important;
  margin-bottom: 0 !important;
  margin-top: 0 !important;
  display: inline-block !important;
}

.animals-filter-select:hover {
  border-color: #94a3b8 !important;
  background-color: #f8fafc !important;
}

.animals-filter-select:focus {
  border-color: #1F4EAA !important;
  outline: none !important;
  box-shadow: 0 0 0 3px rgba(31, 78, 170, 0.14) !important;
  background-color: #ffffff !important;
}

.animals-add-btn {
  height: 38px !important;
  min-height: 38px !important;
  padding: 0 16px !important;
  font-size: 0.84rem !important;
  font-weight: 600 !important;
  font-family: 'Poppins', Arial, sans-serif !important;
  border-radius: 8px !important;
  display: inline-flex !important;
  align-items: center !important;
  justify-content: center !important;
  gap: 7px !important;
  background: #1F4EAA !important;
  color: #ffffff !important;
  border: none !important;
  cursor: pointer !important;
  white-space: nowrap !important;
  box-shadow: 0 2px 6px rgba(31, 78, 170, 0.22) !important;
  transition: background 0.18s ease, transform 0.18s ease, box-shadow 0.18s ease !important;
  margin-bottom: 0 !important;
  margin-top: 0 !important;
}

.animals-add-btn:hover {
  background: #183e88 !important;
  transform: translateY(-1px);
  box-shadow: 0 4px 10px rgba(31, 78, 170, 0.3) !important;
}

.animals-add-btn:active {
  transform: translateY(0);
}

.cattle-active-filter-banner {
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  color: #1e40af;
  padding: 6px 14px;
  border-radius: 8px;
  font-size: 0.84rem;
  font-weight: 600;
  display: inline-flex;
  align-items: center;
  gap: 10px;
  box-shadow: 0 1px 2px rgba(30, 64, 175, 0.05);
}

.cattle-clear-filter-btn {
  border: 1px solid #fca5a5;
  background: #ffffff;
  color: #dc2626;
  cursor: pointer;
  font-weight: 600;
  font-size: 0.78rem;
  padding: 2px 8px;
  border-radius: 5px;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  transition: all 0.15s ease;
}

.cattle-clear-filter-btn:hover {
  background: #fee2e2;
  border-color: #f87171;
}

.animals-empty-state {
  grid-column: 1 / -1;
  padding: 44px 24px !important;
  text-align: center !important;
  background: #ffffff !important;
  border: 1.5px dashed #cbd5e1 !important;
  border-radius: 14px !important;
  display: flex !important;
  flex-direction: column !important;
  align-items: center !important;
  justify-content: center !important;
  box-shadow: 0 1px 4px rgba(15, 23, 42, 0.02) !important;
  margin-top: 10px !important;
}

.empty-state-icon-wrapper {
  width: 64px;
  height: 64px;
  border-radius: 50%;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.8rem;
  color: #64748b;
  margin-bottom: 14px;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.03);
  transition: transform 0.2s ease, background-color 0.2s ease, color 0.2s ease;
}

.animals-empty-state:hover .empty-state-icon-wrapper {
  transform: scale(1.05);
  background: #eff6ff;
  color: #1F4EAA;
  border-color: #bfdbfe;
}

.empty-title {
  font-size: 1.12rem !important;
  font-weight: 700 !important;
  color: #0f172a !important;
  margin: 0 0 6px 0 !important;
  letter-spacing: -0.2px;
}

.empty-sub {
  font-size: 0.86rem !important;
  color: #64748b !important;
  max-width: 440px !important;
  margin: 0 auto 16px auto !important;
  line-height: 1.5 !important;
}

.empty-state-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  justify-content: center;
}

.empty-action-btn {
  height: 36px;
  padding: 0 14px;
  font-size: 0.82rem;
  border-radius: 7px;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s ease;
}

.empty-action-btn.btn-primary {
  background: #1F4EAA;
  color: #ffffff;
  border: none;
}
.empty-action-btn.btn-primary:hover {
  background: #183e88;
}

.empty-action-btn.btn-outline {
  background: #ffffff;
  color: #475569;
  border: 1px solid #cbd5e1;
}
.empty-action-btn.btn-outline:hover {
  background: #f8fafc;
  border-color: #94a3b8;
  color: #0f172a;
}

.animal-card.status-milking { border-top: 3.5px solid #16a34a !important; }
.animal-card.status-dry { border-top: 3.5px solid #f59e0b !important; }
.animal-card.status-pregnant { border-top: 3.5px solid #6366f1 !important; }
.animal-card.status-sold { border-top: 3.5px solid #64748b !important; opacity: 0.88; }
.animal-card.status-dead { border-top: 3.5px solid #ef4444 !important; opacity: 0.8; }

.animal-btn-status {
  padding: 6px 12px !important;
  font-size: 0.8rem !important;
  background: #f8fafc !important;
  color: #334155 !important;
  border: 1px solid #cbd5e1 !important;
  border-radius: 7px !important;
  cursor: pointer !important;
  font-weight: 600 !important;
  display: inline-flex !important;
  align-items: center !important;
  gap: 5px !important;
  transition: all 0.15s ease !important;
}
.animal-btn-status:hover {
  background: #f1f5f9 !important;
  border-color: #94a3b8 !important;
  color: #0f172a !important;
}

.animal-btn-edit {
  padding: 6px 14px !important;
  font-size: 0.8rem !important;
  background: #eff6ff !important;
  color: #1e40af !important;
  border: 1px solid #bfdbfe !important;
  border-radius: 7px !important;
  cursor: pointer !important;
  font-weight: 600 !important;
  display: inline-flex !important;
  align-items: center !important;
  gap: 5px !important;
  transition: all 0.15s ease !important;
}
.animal-btn-edit:hover {
  background: #dbeafe !important;
  border-color: #93c5fd !important;
  color: #1d4ed8 !important;
}

@media (max-width: 820px) {
  .animals-header-bar {
    flex-direction: column !important;
    align-items: flex-start !important;
    gap: 12px !important;
  }
  .animals-filter-actions {
    width: 100% !important;
    justify-content: flex-start !important;
  }
  .animals-filter-select {
    flex: 1 1 140px !important;
    max-width: none !important;
  }
  .animals-add-btn {
    width: 100% !important;
    justify-content: center !important;
  }
}
"""

if "LIVESTOCK TOOLBAR, CARDS & EMPTY STATE MODERN DESIGN" not in css:
    css += "\n" + neat_cattle_css
    with open("frontend/style.css", "w", encoding="utf-8") as f:
        f.write(css)
    print("Updated frontend/style.css with neat cattle toolbar styling.")
else:
    print("frontend/style.css already has neat cattle toolbar styling.")
