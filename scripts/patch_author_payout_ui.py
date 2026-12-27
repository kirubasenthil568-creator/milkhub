import os

author_path = "frontend/author.html"
content = open(author_path, "r", encoding="utf-8").read()

# 1. Overview Block HTML
overview_html = '''
            <!-- ============================================================ -->
            <!-- 1. OVERALL REPORT: CENTER-WIDE FINANCIAL OVERVIEW & ACTIONS  -->
            <!-- ============================================================ -->
            <div class="payout-center-overview-card">
              <div class="payout-overview-header">
                <div>
                  <h2 class="payout-overview-title"><i class="fa-solid fa-wallet" style="color: #2563eb;"></i> Member Account &amp; Payout Hub</h2>
                  <p class="payout-overview-sub">Center-wide milk credit liabilities, cattle feed deductions, active loans &amp; member payouts</p>
                </div>
                <div class="payout-overview-period">
                  <span class="portal-period-lbl">Billing Cycle</span>
                  <input type="date" id="payoutOverviewFromDate" class="portal-date-input" onchange="loadCenterFinancialOverview()" />
                  <span class="portal-period-arrow">&rarr;</span>
                  <input type="date" id="payoutOverviewToDate" class="portal-date-input" onchange="loadCenterFinancialOverview()" />
                  <button type="button" class="portal-btn-refresh" onclick="loadCenterFinancialOverview()" title="Refresh overview metrics">
                    <i class="fa-solid fa-rotate-right"></i>
                  </button>
                </div>
              </div>

              <!-- 5 SUMMARY KPI CARDS -->
              <div class="payout-kpi-grid">
                <div class="payout-kpi-card">
                  <div class="payout-kpi-icon icon-credits"><i class="fa-solid fa-bottle-water"></i></div>
                  <div class="payout-kpi-info">
                    <div class="payout-kpi-lbl">Milk credits</div>
                    <div id="overviewMilkCredits" class="payout-kpi-val text-green">+₹0.00</div>
                    <div class="payout-kpi-sub">Total milk delivery credits</div>
                  </div>
                </div>
                <div class="payout-kpi-card">
                  <div class="payout-kpi-icon icon-feed"><i class="fa-solid fa-wheat-awn"></i></div>
                  <div class="payout-kpi-info">
                    <div class="payout-kpi-lbl">Feed deductions</div>
                    <div id="overviewFeedDeductions" class="payout-kpi-val text-red">-₹0.00</div>
                    <div class="payout-kpi-sub">Cattle feed store purchases</div>
                  </div>
                </div>
                <div class="payout-kpi-card">
                  <div class="payout-kpi-icon icon-advance"><i class="fa-solid fa-hand-holding-dollar"></i></div>
                  <div class="payout-kpi-info">
                    <div class="payout-kpi-lbl">Open advances</div>
                    <div id="overviewOpenAdvances" class="payout-kpi-val text-amber">-₹0.00</div>
                    <div class="payout-kpi-sub">Active unrecovered advances</div>
                  </div>
                </div>
                <div class="payout-kpi-card payout-kpi-net">
                  <div class="payout-kpi-icon icon-net"><i class="fa-solid fa-scale-balanced"></i></div>
                  <div class="payout-kpi-info">
                    <div class="payout-kpi-lbl">Total payable</div>
                    <div id="overviewTotalPayable" class="payout-kpi-val text-blue">₹0.00</div>
                    <div class="payout-kpi-sub">Net payable across all members</div>
                  </div>
                </div>
                <div class="payout-kpi-card payout-kpi-ratio">
                  <div class="payout-kpi-icon icon-ratio"><i class="fa-solid fa-users-viewfinder"></i></div>
                  <div class="payout-kpi-info">
                    <div class="payout-kpi-lbl">Paid / Not paid</div>
                    <div id="overviewPaidRatio" class="payout-kpi-val">0 / 0 Paid</div>
                    <div id="overviewPaidRatioSub" class="payout-kpi-sub">Settled vs pending dues</div>
                  </div>
                </div>
              </div>

              <!-- TWO LARGE PRIMARY BUTTONS -->
              <div class="payout-action-buttons-row">
                <button id="btnOpenMakePayment" type="button" class="btn-payout-primary" onclick="openMakePaymentModal()">
                  <div class="btn-payout-icon"><i class="fa-solid fa-credit-card"></i></div>
                  <div class="btn-payout-text">
                    <span class="btn-payout-title">Make payment</span>
                    <span class="btn-payout-desc">Select member, verify bill, choose bank &amp; transfer</span>
                  </div>
                  <i class="fa-solid fa-arrow-right btn-payout-arrow"></i>
                </button>
                <button id="btnOpenAdvanceRequest" type="button" class="btn-payout-secondary" onclick="openAdvanceCashModal()">
                  <div class="btn-payout-icon"><i class="fa-solid fa-hand-holding-dollar"></i></div>
                  <div class="btn-payout-text">
                    <span class="btn-payout-title">Advance cash request</span>
                    <span class="btn-payout-desc">15-day milk revenue cap check &amp; issue emergency advance</span>
                  </div>
                  <i class="fa-solid fa-arrow-right btn-payout-arrow"></i>
                </button>
              </div>

              <!-- RECENT ACTIVITY STREAM -->
              <div class="payout-recent-activity-wrap">
                <div class="payout-recent-header">
                  <h3 class="payout-recent-title"><i class="fa-solid fa-clock-rotate-left"></i> Recent Activity</h3>
                  <span class="payout-recent-sub">Latest member payouts &amp; advances marked Settled or Pending</span>
                </div>
                <div class="portal-table-wrap">
                  <table class="portal-minimal-table" id="recentPayoutActivityTable">
                    <thead>
                      <tr>
                        <th style="width: 110px;">Date</th>
                        <th>Member</th>
                        <th>Transaction Type</th>
                        <th style="text-align: right;">Amount</th>
                        <th>Method / Ref</th>
                        <th style="text-align: center; width: 110px;">Status</th>
                      </tr>
                    </thead>
                    <tbody id="recentPayoutActivityBody">
                      <tr><td colspan="6" style="text-align:center; padding:16px; color:#94a3b8;">Loading recent settlement activity...</td></tr>
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
'''

# 2. Modals HTML
modals_html = '''
          <!-- ============================================================ -->
          <!-- MAKE PAYMENT 5-STEP WIZARD MODAL                             -->
          <!-- ============================================================ -->
          <div id="makePaymentModal" class="cert-modal-backdrop" style="display: none; z-index: 1500;" onclick="if(event.target===this) closeMakePaymentModal();">
            <div class="cert-modal-card" style="max-width: 640px; position: relative;">
              <button type="button" class="cert-modal-close" onclick="closeMakePaymentModal()" aria-label="Close modal">&times;</button>
              
              <!-- Wizard Step Indicator -->
              <div class="payout-wizard-steps">
                <div id="payStepInd1" class="payout-wizard-step active">
                  <div class="payout-step-circle">1</div>
                  <div class="payout-step-label">Member</div>
                </div>
                <div id="payStepInd2" class="payout-wizard-step">
                  <div class="payout-step-circle">2</div>
                  <div class="payout-step-label">Bill</div>
                </div>
                <div id="payStepInd3" class="payout-wizard-step">
                  <div class="payout-step-circle">3</div>
                  <div class="payout-step-label">Bank</div>
                </div>
                <div id="payStepInd4" class="payout-wizard-step">
                  <div class="payout-step-circle">4</div>
                  <div class="payout-step-label">Transfer</div>
                </div>
                <div id="payStepInd5" class="payout-wizard-step">
                  <div class="payout-step-circle">5</div>
                  <div class="payout-step-label">Receipt</div>
                </div>
              </div>

              <!-- STEP 1: CHOOSE MEMBER -->
              <div id="payWizardStep1">
                <h3 style="margin: 0 0 4px 0; color: #0f172a; font-size: 1.2rem;">
                  <i class="fa-solid fa-user-check" style="color: #2563eb;"></i> Choose Member
                </h3>
                <p style="margin: 0 0 16px 0; color: #64748b; font-size: 0.85rem;">
                  Search supplier member by name, user ID, or phone number
                </p>

                <div style="position: relative; margin-bottom: 14px;">
                  <i class="fa-solid fa-magnifying-glass" style="position: absolute; left: 12px; top: 12px; color: #94a3b8;"></i>
                  <input type="text" id="payMemberSearchInput" class="input-field" placeholder="Search by name, ID or phone..." style="width: 100%; padding-left: 36px;" oninput="filterPaymentMembers()" />
                </div>

                <div id="payMemberListContainer" style="max-height: 320px; overflow-y: auto; padding-right: 4px;">
                  <div style="text-align: center; padding: 24px; color: #94a3b8;">Loading center members...</div>
                </div>
              </div>

              <!-- STEP 2: SEE THE BILL -->
              <div id="payWizardStep2" style="display: none;">
                <h3 style="margin: 0 0 4px 0; color: #0f172a; font-size: 1.2rem;">
                  <i class="fa-solid fa-file-invoice-dollar" style="color: #2563eb;"></i> Member Bill &amp; Settlement
                </h3>
                <p style="margin: 0 0 14px 0; color: #64748b; font-size: 0.85rem;">
                  Itemized financial accounting statement for the active cycle
                </p>

                <!-- Member mini-banner -->
                <div id="payBillMemberBanner" style="background: #f1f5f9; border-radius: 8px; padding: 10px 14px; margin-bottom: 12px; display: flex; justify-content: space-between; align-items: center;">
                  <div>
                    <strong id="payBillMemberName" style="color: #0f172a; font-size: 0.95rem;">--</strong>
                    <div id="payBillMemberSub" style="color: #64748b; font-size: 0.8rem;">ID: -- | Phone: --</div>
                  </div>
                  <span id="payBillStatusBadge" class="status-pill-not-paid">Not paid</span>
                </div>

                <!-- Itemized Bill Card -->
                <div class="payout-bill-card">
                  <div class="payout-bill-row">
                    <span style="color: #475569;">Opening Balance</span>
                    <span id="payBillOpeningBal" style="font-weight: 600;">₹0.00</span>
                  </div>
                  <div class="payout-bill-row">
                    <span style="color: #475569;">(+) Total Milk Amount</span>
                    <span id="payBillMilkAmt" style="font-weight: 600; color: #16a34a;">+₹0.00</span>
                  </div>
                  <div class="payout-bill-row">
                    <span style="color: #475569;">(−) Cattle Feed Deduction</span>
                    <span id="payBillFeedDeduction" style="font-weight: 600; color: #dc2626;">-₹0.00</span>
                  </div>
                  <div class="payout-bill-row">
                    <span style="color: #475569;">(−) Advance Cash Recovered</span>
                    <span id="payBillAdvanceRecovered" style="font-weight: 600; color: #d97706;">-₹0.00</span>
                  </div>
                  <div class="payout-bill-row total-row">
                    <span>Final Amount to Pay</span>
                    <span id="payBillFinalAmount" style="color: #1d4ed8; font-size: 1.25rem;">₹0.00</span>
                  </div>
                  <div class="payout-bill-row" style="border: none; padding-top: 8px; font-size: 0.8rem; color: #64748b;">
                    <span>Payment Status:</span>
                    <strong id="payBillPaymentStatusText" style="color: #b45309;">Not paid</strong>
                  </div>
                </div>

                <!-- Lockout Guard Warning Banner -->
                <div id="payBillLockoutAlert" style="display: none; background: #fef2f2; border: 1px solid #fecaca; color: #b91c1c; border-radius: 8px; padding: 12px; font-size: 0.85rem; margin-bottom: 16px;">
                  <i class="fa-solid fa-triangle-exclamation" style="margin-right: 6px;"></i>
                  <span id="payBillLockoutMessage">Member has no dues or owes money to the center. Payout cannot be disbursed.</span>
                </div>

                <div style="display: flex; justify-content: space-between; margin-top: 18px;">
                  <button type="button" class="btn-outline" onclick="goToPayStep(1)">&larr; Back</button>
                  <button type="button" id="btnPayContinueToBank" class="btn-primary" onclick="goToPayStep(3)">
                    Continue to Bank Selection &rarr;
                  </button>
                </div>
              </div>

              <!-- STEP 3: PICK A BANK (12 NET BANKING OPTIONS) -->
              <div id="payWizardStep3" style="display: none;">
                <h3 style="margin: 0 0 4px 0; color: #0f172a; font-size: 1.2rem;">
                  <i class="fa-solid fa-building-columns" style="color: #2563eb;"></i> Select Net Banking Option
                </h3>
                <p style="margin: 0 0 12px 0; color: #64748b; font-size: 0.85rem;">
                  Pick from the 12 verified commercial banking gateways
                </p>

                <!-- 12-Bank Grid -->
                <div class="payout-bank-grid" id="payoutBankGrid">
                  <div class="payout-bank-card selected" data-bank="State Bank of India" onclick="selectPayoutBank(this)">
                    <div class="payout-bank-badge">SBI</div>
                    <div class="payout-bank-name">State Bank of India</div>
                  </div>
                  <div class="payout-bank-card" data-bank="HDFC Bank" onclick="selectPayoutBank(this)">
                    <div class="payout-bank-badge">HDFC</div>
                    <div class="payout-bank-name">HDFC Bank</div>
                  </div>
                  <div class="payout-bank-card" data-bank="ICICI Bank" onclick="selectPayoutBank(this)">
                    <div class="payout-bank-badge">ICICI</div>
                    <div class="payout-bank-name">ICICI Bank</div>
                  </div>
                  <div class="payout-bank-card" data-bank="Axis Bank" onclick="selectPayoutBank(this)">
                    <div class="payout-bank-badge">AXIS</div>
                    <div class="payout-bank-name">Axis Bank</div>
                  </div>
                  <div class="payout-bank-card" data-bank="Kotak Mahindra Bank" onclick="selectPayoutBank(this)">
                    <div class="payout-bank-badge">KOTAK</div>
                    <div class="payout-bank-name">Kotak Mahindra</div>
                  </div>
                  <div class="payout-bank-card" data-bank="Punjab National Bank" onclick="selectPayoutBank(this)">
                    <div class="payout-bank-badge">PNB</div>
                    <div class="payout-bank-name">Punjab National Bank</div>
                  </div>
                  <div class="payout-bank-card" data-bank="Bank of Baroda" onclick="selectPayoutBank(this)">
                    <div class="payout-bank-badge">BOB</div>
                    <div class="payout-bank-name">Bank of Baroda</div>
                  </div>
                  <div class="payout-bank-card" data-bank="Canara Bank" onclick="selectPayoutBank(this)">
                    <div class="payout-bank-badge">CANARA</div>
                    <div class="payout-bank-name">Canara Bank</div>
                  </div>
                  <div class="payout-bank-card" data-bank="Indian Bank" onclick="selectPayoutBank(this)">
                    <div class="payout-bank-badge">INDIAN</div>
                    <div class="payout-bank-name">Indian Bank</div>
                  </div>
                  <div class="payout-bank-card" data-bank="Indian Overseas Bank" onclick="selectPayoutBank(this)">
                    <div class="payout-bank-badge">IOB</div>
                    <div class="payout-bank-name">Indian Overseas Bank</div>
                  </div>
                  <div class="payout-bank-card" data-bank="Union Bank of India" onclick="selectPayoutBank(this)">
                    <div class="payout-bank-badge">UNION</div>
                    <div class="payout-bank-name">Union Bank of India</div>
                  </div>
                  <div class="payout-bank-card" data-bank="Tamilnad Mercantile Bank" onclick="selectPayoutBank(this)">
                    <div class="payout-bank-badge">TMB</div>
                    <div class="payout-bank-name">Tamilnad Mercantile Bank</div>
                  </div>
                </div>

                <!-- Mode selection toggle for demo / fallback -->
                <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 10px 14px; margin-bottom: 16px; display: flex; justify-content: space-between; align-items: center;">
                  <span style="font-size: 0.85rem; color: #475569;">Payment Channel Mode:</span>
                  <select id="payoutPaymentModeSelect" class="input-field" style="width: auto; padding: 4px 10px; font-size: 0.82rem;" onchange="onPayoutModeChange()">
                    <option value="NET_BANKING" selected>Net Banking (12 Banks)</option>
                    <option value="CASH">Cash Payment</option>
                    <option value="UPI">UPI Transfer</option>
                    <option value="CHEQUE">Bank Cheque</option>
                  </select>
                </div>

                <div style="display: flex; justify-content: space-between;">
                  <button type="button" class="btn-outline" onclick="goToPayStep(2)">&larr; Back to Bill</button>
                  <button type="button" id="btnPayInitiateTransfer" class="btn-primary" onclick="initiateBankTransfer()">
                    Pay Now (<span id="payBtnAmountText">₹0.00</span>) &rarr;
                  </button>
                </div>
              </div>

              <!-- STEP 4: TAKING YOU TO YOUR BANK SCREEN -->
              <div id="payWizardStep4" class="payout-redirect-screen" style="display: none;">
                <div class="payout-spinner"></div>
                <h3 style="color: #0f172a; margin: 0 0 8px 0; font-size: 1.25rem;">Taking you to your bank...</h3>
                <p style="color: #64748b; margin: 0 0 16px 0; font-size: 0.88rem;">
                  Connecting to <strong id="redirectBankName">State Bank of India</strong> secure net banking gateway
                </p>
                <div style="width: 200px; height: 6px; background: #e2e8f0; border-radius: 9999px; margin: 0 auto 16px auto; overflow: hidden;">
                  <div style="width: 75%; height: 100%; background: #2563eb; border-radius: 9999px; animation: payout-spin 2s ease infinite;"></div>
                </div>
                <small style="color: #94a3b8; font-size: 0.78rem;">Status: <span style="color: #d97706; font-weight: 600;">Processing bank transfer...</span></small>
              </div>

              <!-- STEP 5: SUCCESS & RECEIPT SCREEN -->
              <div id="payWizardStep5" class="payout-success-screen" style="display: none;">
                <div class="payout-success-checkmark">
                  <i class="fa-solid fa-check"></i>
                </div>
                <h3 style="color: #15803d; margin: 0 0 6px 0; font-size: 1.3rem;">Payment Disbursed Successfully!</h3>
                <p style="color: #64748b; margin: 0 0 10px 0; font-size: 0.88rem;">
                  Member account has been settled and updated in the digital ledger.
                </p>

                <div class="payout-ref-box">
                  <span>Ref: <span id="paySuccessRefNumber">PAY-20261105-0000</span></span>
                  <button type="button" class="btn-outline" style="padding: 2px 8px; font-size: 0.75rem;" onclick="copyPayRefNumber()" title="Copy Reference Number">
                    <i class="fa-solid fa-copy"></i>
                  </button>
                </div>

                <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 14px 18px; text-align: left; margin-bottom: 20px; font-size: 0.85rem;">
                  <div style="display: flex; justify-content: space-between; padding: 4px 0;">
                    <span style="color: #64748b;">Member Beneficiary:</span>
                    <strong id="paySuccessMember" style="color: #0f172a;">--</strong>
                  </div>
                  <div style="display: flex; justify-content: space-between; padding: 4px 0;">
                    <span style="color: #64748b;">Amount Disbursed:</span>
                    <strong id="paySuccessAmount" style="color: #16a34a; font-size: 1rem;">₹0.00</strong>
                  </div>
                  <div style="display: flex; justify-content: space-between; padding: 4px 0;">
                    <span style="color: #64748b;">Bank Gateway / Channel:</span>
                    <strong id="paySuccessBank">State Bank of India</strong>
                  </div>
                  <div style="display: flex; justify-content: space-between; padding: 4px 0;">
                    <span style="color: #64748b;">Date &amp; Time:</span>
                    <span id="paySuccessTimestamp">--</span>
                  </div>
                </div>

                <div style="display: flex; justify-content: center; gap: 12px;">
                  <button type="button" class="btn-success" onclick="downloadPayoutReceipt()">
                    <i class="fa-solid fa-file-pdf"></i> Print / Download Receipt
                  </button>
                  <button type="button" class="btn-primary" onclick="closeMakePaymentModal()">
                    Done
                  </button>
                </div>
              </div>
            </div>
          </div>

          <!-- ============================================================ -->
          <!-- ADVANCE CASH REQUEST 4-STEP WIZARD MODAL                    -->
          <!-- ============================================================ -->
          <div id="advanceCashModal" class="cert-modal-backdrop" style="display: none; z-index: 1500;" onclick="if(event.target===this) closeAdvanceCashModal();">
            <div class="cert-modal-card" style="max-width: 580px; position: relative;">
              <button type="button" class="cert-modal-close" onclick="closeAdvanceCashModal()" aria-label="Close modal">&times;</button>

              <!-- STEP 1: CHOOSE MEMBER -->
              <div id="advWizardStep1">
                <h3 style="margin: 0 0 4px 0; color: #0f172a; font-size: 1.2rem;">
                  <i class="fa-solid fa-hand-holding-dollar" style="color: #d97706;"></i> Advance Cash Request: Choose Member
                </h3>
                <p style="margin: 0 0 14px 0; color: #64748b; font-size: 0.85rem;">
                  Select supplier member to check their 15-day milk revenue cap
                </p>

                <div style="position: relative; margin-bottom: 14px;">
                  <i class="fa-solid fa-magnifying-glass" style="position: absolute; left: 12px; top: 12px; color: #94a3b8;"></i>
                  <input type="text" id="advMemberSearchInput" class="input-field" placeholder="Search by name, ID or phone..." style="width: 100%; padding-left: 36px;" oninput="filterAdvanceMembers()" />
                </div>

                <div id="advMemberListContainer" style="max-height: 320px; overflow-y: auto; padding-right: 4px;">
                  <div style="text-align: center; padding: 24px; color: #94a3b8;">Loading members...</div>
                </div>
              </div>

              <!-- STEP 2: CEILING LIMIT CHECK & AMOUNT INPUT -->
              <div id="advWizardStep2" style="display: none;">
                <h3 style="margin: 0 0 4px 0; color: #0f172a; font-size: 1.2rem;">
                  <i class="fa-solid fa-calculator" style="color: #d97706;"></i> Advance Limit &amp; Eligibility
                </h3>
                <p style="margin: 0 0 14px 0; color: #64748b; font-size: 0.85rem;">
                  Calculated against member's last 15 days of milk collection and center cap %
                </p>

                <!-- Member Mini-Info -->
                <div id="advMemberBanner" style="background: #f1f5f9; border-radius: 8px; padding: 10px 14px; margin-bottom: 14px;">
                  <strong id="advMemberName" style="color: #0f172a; font-size: 0.95rem;">--</strong>
                  <div id="advMemberSub" style="color: #64748b; font-size: 0.8rem;">ID: -- | Phone: --</div>
                </div>

                <!-- 4 Parameter Grid -->
                <div style="display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; margin-bottom: 16px;">
                  <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 12px;">
                    <div style="font-size: 0.72rem; color: #64748b; text-transform: uppercase; font-weight: 600;">Last 15 Days Milk</div>
                    <div id="advMilkLast15d" style="font-size: 1.15rem; font-weight: 700; color: #0f172a; margin-top: 2px;">₹0.00</div>
                  </div>
                  <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 12px;">
                    <div style="font-size: 0.72rem; color: #64748b; text-transform: uppercase; font-weight: 600;">Center Cap %</div>
                    <div id="advCapPercent" style="font-size: 1.15rem; font-weight: 700; color: #2563eb; margin-top: 2px;">50%</div>
                  </div>
                  <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 12px;">
                    <div style="font-size: 0.72rem; color: #64748b; text-transform: uppercase; font-weight: 600;">Advance Already Taken</div>
                    <div id="advOpenAdvance" style="font-size: 1.15rem; font-weight: 700; color: #dc2626; margin-top: 2px;">₹0.00</div>
                  </div>
                  <div style="background: #eff6ff; border: 1.5px solid #bfdbfe; border-radius: 8px; padding: 12px;">
                    <div style="font-size: 0.72rem; color: #1e40af; text-transform: uppercase; font-weight: 700;">Maximum You Can Give</div>
                    <div id="advMaxEligibleCeiling" style="font-size: 1.25rem; font-weight: 800; color: #1d4ed8; margin-top: 2px;">₹0.00</div>
                  </div>
                </div>

                <!-- Limit Reached Warning -->
                <div id="advLockedWarning" style="display: none; background: #fef2f2; border: 1px solid #fecaca; color: #b91c1c; border-radius: 8px; padding: 12px; font-size: 0.85rem; margin-bottom: 16px;">
                  <i class="fa-solid fa-triangle-exclamation" style="margin-right: 6px;"></i>
                  Member has reached the advance limit. Cannot disburse further advances until existing ones are cleared.
                </div>

                <!-- Amount Input Field -->
                <div style="margin-bottom: 14px;">
                  <label for="advInputAmount" style="display: block; font-size: 0.85rem; font-weight: 600; color: #1e293b; margin-bottom: 6px;">
                    Advance Cash Amount to Issue (₹) *
                  </label>
                  <input type="number" id="advInputAmount" class="input-field" placeholder="Enter amount..." style="width: 100%; font-size: 1.1rem; font-weight: 600;" oninput="validateAdvanceInput()" />
                  <div id="advInputError" style="display: none; color: #dc2626; font-size: 0.8rem; margin-top: 4px;"></div>
                </div>

                <div style="margin-bottom: 16px;">
                  <label for="advChannelSelect" style="display: block; font-size: 0.85rem; font-weight: 600; color: #1e293b; margin-bottom: 6px;">
                    Disbursal Channel / Mode
                  </label>
                  <select id="advChannelSelect" class="input-field" style="width: 100%;">
                    <option value="CASH" selected>Cash Payment</option>
                    <option value="NET_BANKING">Net Banking Transfer</option>
                    <option value="UPI">UPI Transfer</option>
                  </select>
                </div>

                <div style="display: flex; justify-content: space-between;">
                  <button type="button" class="btn-outline" onclick="goToAdvStep(1)">&larr; Back</button>
                  <button type="button" id="btnSubmitAdvanceDisbursal" class="btn-warning" onclick="submitAdvanceRequest()">
                    <i class="fa-solid fa-hand-holding-dollar"></i> Issue Advance Cash &rarr;
                  </button>
                </div>
              </div>

              <!-- STEP 3: ADVANCE SUCCESS SCREEN -->
              <div id="advWizardStep3" class="payout-success-screen" style="display: none;">
                <div class="payout-success-checkmark">
                  <i class="fa-solid fa-check"></i>
                </div>
                <h3 style="color: #15803d; margin: 0 0 6px 0; font-size: 1.3rem;">Advance Cash Issued Successfully!</h3>
                <p style="color: #64748b; margin: 0 0 10px 0; font-size: 0.88rem;">
                  The cash advance has been recorded as an <strong>OPEN</strong> loan and debited in the member's digital passbook.
                </p>

                <div class="payout-ref-box">
                  <span>Ref: <span id="advSuccessRefNumber">ADV-20261105-0000</span></span>
                </div>

                <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 14px 18px; text-align: left; margin-bottom: 20px; font-size: 0.85rem;">
                  <div style="display: flex; justify-content: space-between; padding: 4px 0;">
                    <span style="color: #64748b;">Member:</span>
                    <strong id="advSuccessMember" style="color: #0f172a;">--</strong>
                  </div>
                  <div style="display: flex; justify-content: space-between; padding: 4px 0;">
                    <span style="color: #64748b;">Disbursed Advance:</span>
                    <strong id="advSuccessAmount" style="color: #d97706; font-size: 1rem;">₹0.00</strong>
                  </div>
                  <div style="display: flex; justify-content: space-between; padding: 4px 0;">
                    <span style="color: #64748b;">Accounting Note:</span>
                    <span style="color: #475569;">Automatically subtracted on next payment</span>
                  </div>
                </div>

                <div style="display: flex; justify-content: center;">
                  <button type="button" class="btn-primary" onclick="closeAdvanceCashModal()">
                    Done
                  </button>
                </div>
              </div>
            </div>
          </div>
'''

# Insert Overview Block
target_pb = '<div id="authorPassbookSection" class="section auto-style-93b8ea">'
if "payout-center-overview-card" not in content:
    content = content.replace(target_pb, target_pb + "\n" + overview_html)
    print("Inserted payout overview card into authorPassbookSection!")
else:
    print("Overview card already present!")

# Insert Modals before </body>
if "makePaymentModal" not in content:
    content = content.replace("</body>", modals_html + "\n</body>")
    print("Inserted payout & advance modals before </body>!")
else:
    print("Modals already present!")

open(author_path, "w", encoding="utf-8").write(content)
print("Saved author.html successfully!")
