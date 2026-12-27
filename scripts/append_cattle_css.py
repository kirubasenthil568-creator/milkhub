# Append cattle and KYC styles to frontend/style.css

cattle_and_kyc_css = """
/* ==========================================================================
   CATTLE REGISTER & PROFILE KYC SPECIFIC STYLES (Matching Reference Designs)
   ========================================================================== */

/* Cattle Register Top Filter Header Card */
.cattle-register-header-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 14px 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.03);
  margin-bottom: 20px;
  flex-wrap: wrap;
  gap: 14px;
}

.cattle-reg-header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.cattle-reg-icon-box {
  width: 38px;
  height: 38px;
  border-radius: 8px;
  border: 1.5px solid #cbd5e1;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f8fafc;
  color: #0f172a;
  font-size: 1.15rem;
}

.cattle-reg-title {
  margin: 0;
  font-size: 1.05rem;
  font-weight: 700;
  color: #0f172a;
}

.badge-head-count {
  display: inline-block;
  font-size: 0.85rem;
  font-weight: 700;
  color: #0f172a;
  background: transparent;
  padding: 0;
  margin-left: 6px;
}

.cattle-reg-sub {
  margin: 2px 0 0 0;
  font-size: 0.8rem;
  color: #64748b;
}

.cattle-reg-filters-right {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.cattle-select-filter {
  height: 38px;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  padding: 0 12px;
  font-size: 0.86rem;
  background: #ffffff;
  color: #334155;
  outline: none;
  cursor: pointer;
}

.cattle-select-filter:focus {
  border-color: #2563eb;
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.1);
}

.btn-register-animal-top {
  height: 38px;
  background: #2563eb;
  color: #ffffff;
  border: none;
  border-radius: 8px;
  padding: 0 16px;
  font-size: 0.88rem;
  font-weight: 600;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  transition: background 0.15s;
}

.btn-register-animal-top:hover {
  background: #1d4ed8;
}

/* Cattle Cards Grid (2-column layout matching cattle register.png) */
.cattle-cards-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(440px, 1fr));
  gap: 20px;
  margin-top: 10px;
}

@media (max-width: 768px) {
  .cattle-cards-grid {
    grid-template-columns: 1fr;
  }
}

/* Individual Animal Card Polish */
.animal-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.03);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  transition: transform 0.15s, box-shadow 0.15s;
}

.animal-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 18px rgba(0, 0, 0, 0.06);
}

.animal-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 12px;
}

.animal-title-area {
  display: flex;
  align-items: flex-start;
  gap: 12px;
}

.animal-avatar {
  font-size: 1.6rem;
  color: #92400e;
  line-height: 1;
  margin-top: 2px;
}

.animal-avatar.cow {
  color: #78350f;
}

.animal-avatar.buffalo {
  color: #1e293b;
}

.animal-tag {
  font-size: 0.82rem;
  font-weight: 700;
  color: #0f172a;
}

.animal-name {
  font-size: 1.25rem;
  font-weight: 700;
  color: #0f172a;
  margin: 1px 0;
}

.animal-breed {
  font-size: 0.82rem;
  color: #64748b;
}

.animal-status-badge {
  display: inline-block;
  font-size: 0.72rem;
  font-weight: 800;
  letter-spacing: 0.5px;
  text-transform: uppercase;
  padding: 3px 10px;
  border-radius: 6px;
  background: #f1f5f9;
  color: #0f172a;
}

.animal-status-badge.status-dry {
  background: #f1f5f9;
  color: #0f172a;
}

.animal-status-badge.status-sold {
  background: #f1f5f9;
  color: #0f172a;
}

.animal-status-badge.status-milking {
  background: #ecfdf5;
  color: #059669;
}

.animal-status-badge.status-pregnant {
  background: #eff6ff;
  color: #2563eb;
}

.member-owner-tag {
  font-size: 0.85rem;
  color: #334155;
  margin: 8px 0 16px 0;
  display: flex;
  align-items: center;
  gap: 6px;
}

.animal-stats-strip {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px 20px;
  margin-bottom: 14px;
}

.animal-stat-label {
  font-size: 0.78rem;
  color: #64748b;
  font-weight: 500;
}

.animal-stat-val {
  font-size: 0.92rem;
  font-weight: 700;
  color: #0f172a;
  margin-top: 2px;
}

.animal-notes {
  font-size: 0.8rem;
  color: #64748b;
  font-style: italic;
  margin-bottom: 12px;
}

.animal-actions {
  display: flex;
  justify-content: flex-start;
  gap: 28px;
  border-top: 1px solid #f1f5f9;
  padding-top: 14px;
  margin-top: auto;
}

.animal-btn-status,
.animal-btn-edit {
  background: none !important;
  border: none !important;
  padding: 0 !important;
  font-size: 0.86rem !important;
  font-weight: 600 !important;
  color: #0f172a !important;
  cursor: pointer !important;
  display: inline-flex !important;
  align-items: center !important;
  gap: 6px !important;
  box-shadow: none !important;
}

.animal-btn-status:hover,
.animal-btn-edit:hover {
  color: #2563eb !important;
}
"""

with open('frontend/style.css', 'r', encoding='utf-8') as f:
    css_content = f.read()

if "CATTLE REGISTER & PROFILE KYC SPECIFIC STYLES" not in css_content:
    with open('frontend/style.css', 'a', encoding='utf-8') as f:
        f.write(cattle_and_kyc_css)
    print("Appended cattle_and_kyc_css to style.css successfully!")
else:
    print("cattle_and_kyc_css already present in style.css")
