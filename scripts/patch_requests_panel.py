# Update author.html to have both Card 1 and Card 2 in profilesRequestsPanel
import re

with open('frontend/author.html', 'r', encoding='utf-8') as f:
    content = f.read()

# Pattern to locate profilesRequestsPanel
panel_pattern = r'<div id="profilesRequestsPanel" class="profiles-panel-content is-hidden">[\s\S]*?</div>\s*</div>\s*(?=<div id="authorSettings")'

new_requests_panel = """<div id="profilesRequestsPanel" class="profiles-panel-content is-hidden">
              <!-- CARD 1: MEMBER REQUESTS & KYC UPDATES matching profile setting.png -->
              <div class="member-directory-card" style="margin-bottom: 24px;">
                <div class="directory-card-header" style="align-items: flex-start; padding-bottom: 12px; border-bottom: 1px solid #f1f5f9;">
                  <div class="profiles-title-group" style="gap: 12px;">
                    <div class="cattle-reg-icon-box" style="width: 36px; height: 36px; border-radius: 8px; border: 1.5px solid #cbd5e1; display: flex; align-items: center; justify-content: center; background: #ffffff;">
                      <i class="fa-solid fa-square-check" style="font-size: 1.15rem; color: #0f172a;"></i>
                    </div>
                    <div>
                      <h3 class="erp-card-title" style="margin: 0; font-size: 1.15rem; font-weight: 700; color: #0f172a;">Member Requests &amp; KYC Updates</h3>
                      <p class="animals-sub-text" style="margin: 3px 0 0 0; font-size: 0.82rem; color: #64748b;">Review and approve farmer cash advances, feed orders, and KYC profile update requests.</p>
                    </div>
                  </div>

                  <div class="directory-toolbar-right" style="gap: 8px;">
                    <select id="adminReqStatusFilter" class="cattle-select-filter" onchange="loadAdminRequests()" title="Filter requests by status">
                      <option value="PENDING" selected>Pending Review</option>
                      <option value="APPROVED">Approved</option>
                      <option value="REJECTED">Rejected</option>
                      <option value="CANCELLED">Cancelled</option>
                      <option value="">All Statuses</option>
                    </select>
                    <select id="adminReqTypeFilter" class="cattle-select-filter" onchange="loadAdminRequests()" title="Filter requests by type">
                      <option value="" selected>All Types</option>
                      <option value="CASH_ADVANCE">Cash Advance</option>
                      <option value="FEED_ORDER">Feed Order</option>
                    </select>
                    <button type="button" class="btn-dir-refresh" onclick="loadAdminRequests()" title="Refresh requests">
                      <i class="fa-solid fa-rotate-right"></i> Refresh
                    </button>
                  </div>
                </div>

                <div style="display: flex; align-items: center; gap: 8px; padding: 14px 0 10px 0; font-size: 0.95rem; font-weight: 600; color: #1e293b;">
                  <i class="fa-solid fa-list-check" style="color: #64748b;"></i> Member Requests &amp; Approvals
                </div>

                <div class="table-wrap">
                  <table class="enterprise-members-table">
                    <thead>
                      <tr>
                        <th style="width: 100px;">REQ ID</th>
                        <th style="min-width: 200px;">USER ID &amp; NAME</th>
                        <th style="width: 130px;">REQUEST TYPE</th>
                        <th style="width: 170px;">DETAILS (AMOUNT / BAGS)</th>
                        <th style="min-width: 220px;">NOTE</th>
                        <th style="width: 120px; text-align: center;">STATUS</th>
                        <th style="width: 110px;">DATE</th>
                        <th style="width: 140px; text-align: center;">ACTION</th>
                      </tr>
                    </thead>
                    <tbody id="authorRequestsTable">
                      <tr>
                        <td colspan="8" style="text-align: center; padding: 24px; color: #94a3b8;">
                          <i class="fa-solid fa-spinner fa-spin"></i> Loading member requests...
                        </td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </div>

              <!-- CARD 2: PROFILE KYC & ACCOUNT UPDATE REQUESTS matching profile setting.png -->
              <div class="member-directory-card">
                <div class="directory-card-header" style="align-items: flex-start; padding-bottom: 12px; border-bottom: 1px solid #f1f5f9;">
                  <div class="profiles-title-group" style="gap: 12px;">
                    <div class="cattle-reg-icon-box" style="width: 36px; height: 36px; border-radius: 8px; border: 1.5px solid #cbd5e1; display: flex; align-items: center; justify-content: center; background: #ffffff;">
                      <i class="fa-solid fa-address-card" style="font-size: 1.15rem; color: #0f172a;"></i>
                    </div>
                    <div>
                      <h3 class="erp-card-title" style="margin: 0; font-size: 1.15rem; font-weight: 700; color: #0f172a;">Profile KYC &amp; Account Update Requests</h3>
                      <p class="animals-sub-text" style="margin: 3px 0 0 0; font-size: 0.82rem; color: #64748b;">Verify and authorize member bank account detail changes, phone number updates, and KYC documents.</p>
                    </div>
                  </div>

                  <div class="directory-toolbar-right">
                    <button type="button" class="btn-dir-refresh" onclick="loadAdminKycRequests()" title="Refresh KYC Requests">
                      <i class="fa-solid fa-rotate-right"></i> Refresh KYC
                    </button>
                  </div>
                </div>

                <div class="table-wrap" style="margin-top: 14px;">
                  <table class="enterprise-members-table">
                    <thead>
                      <tr>
                        <th style="min-width: 220px;">USER ID</th>
                        <th style="min-width: 200px;">FIELD</th>
                        <th style="min-width: 220px;">NEW VALUE</th>
                        <th style="width: 180px; text-align: center;">ACTION</th>
                      </tr>
                    </thead>
                    <tbody id="adminKycRequestsTable">
                      <tr>
                        <td colspan="4" style="text-align: center; padding: 24px; color: #94a3b8;">
                          <i class="fa-solid fa-spinner fa-spin"></i> Loading KYC update requests...
                        </td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </div>
"""

# Test match
m = re.search(panel_pattern, content)
if m:
    content = content[:m.start()] + new_requests_panel + content[m.end():]
    with open('frontend/author.html', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Replaced profilesRequestsPanel successfully!")
else:
    print("Could not match panel_pattern!")
