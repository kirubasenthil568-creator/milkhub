import re

path = 'frontend/user.html'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

is_crlf = '\r\n' in text
nl = '\r\n' if is_crlf else '\n'

# 1. Fonts in <head>
extra_fonts = """    <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@20..48,100..700,0..1,-50..200" />"""
if extra_fonts in text:
    text = text.replace(extra_fonts + '\n', '')
elif extra_fonts.replace('\n', '\r\n') in text:
    text = text.replace(extra_fonts.replace('\n', '\r\n') + '\r\n', '')

# 2. Clean Header
header_start = text.find('<!-- ===== ERP HEADER ===== -->')
sidebar_start = text.find('<!-- ===== SIDEBAR ===== -->')

clean_header = f"""<!-- ===== ERP HEADER ===== -->
      <div class="header">
        <button type="button" class="btn-sidebar-toggle" onclick="toggleSidebar()" title="Menu">
          <i class="fa-solid fa-bars"></i>
        </button>

        <div class="header-brand">
          <div class="header-brand-title"><i class="fa-solid fa-droplet auto-style-d70f0b"></i> &nbsp;Milk Hub ERP</div>
          <div class="header-brand-subtitle">Milk Collection Management System</div>
        </div>

        <div class="header-right">
          <div class="header-user-info">
            <span class="header-user-name">
              <span id="userBadge">User</span>
              <span class="auto-style-0ec730"> | <span id="userMilkCenterBadge">Milk Centre</span></span>
            </span>
          </div>
          <button id="userLogoutBtn" type="button" onclick="logout()">
            <i class="fa-solid fa-right-from-bracket"></i> Logout
          </button>
        </div>
      </div>\n\n      """.replace('\n', nl)

if header_start != -1 and sidebar_start != -1:
    text = text[:header_start] + clean_header + text[sidebar_start:]
    print("User header reverted successfully!")
else:
    print("WARNING: User header not found!")

# 3. Farmer Mobile Card inside #homeSection
home_sec_start = text.find('<div id="homeSection" class="section active">')
today_milk_start = text.find('<!-- TODAY\'S MILK COLLECTION -->')

farmer_mobile_html = f"""<div id="homeSection" class="section active">

            <!-- Top info row -->
            <div class="auto-style-427730">
              <h3 class="auto-style-46dcee"><i class="fa-solid fa-house icon-home"></i> Overview</h3>
              <div class="auto-style-08a0ed">
                <div id="currentDate" class="auto-style-bd8d8a"></div>
                <div id="currentTime" class="auto-style-ef4fec"></div>
                <div id="homeUserMilkCenterName" class="auto-style-693a54"></div>
              </div>
            </div>

            <!-- ============================================== -->
            <!-- FARMER MOBILE SMART CARD VIEW (As requested)   -->
            <!-- ============================================== -->
            <div class="farmer-mobile-container" id="farmerMobileDashboard">

              <!-- Top Profile Bar -->
              <div class="farmer-profile-bar">
                <div class="farmer-profile-info">
                  <div class="farmer-avatar-circle" id="farmerCardAvatar">RP</div>
                  <div>
                    <h3 class="farmer-name-text" id="farmerCardName">Farmer Member</h3>
                    <p class="farmer-meta-text">
                      Member ID: <span id="farmerCardId">--</span> &bull; Can #<span id="farmerCanNumber">08</span>
                    </p>
                  </div>
                </div>
                <div>
                  <span class="farmer-kyc-pill"><i class="fa-solid fa-circle-check"></i> Active KYC</span>
                </div>
              </div>

              <!-- 1. Latest Collection Slip Card -->
              <div class="farmer-slip-card">
                <div class="farmer-slip-top">
                  <span class="farmer-slip-shift">
                    <span class="farmer-pulse-dot"></span>
                    <span id="farmerDeliveryShiftTitle">Today's Morning Delivery</span>
                  </span>
                  <span class="farmer-slip-time" id="farmerDeliveryTime">--:-- AM</span>
                </div>

                <div class="farmer-slip-hero">
                  <div>
                    <div class="farmer-slip-qty">
                      <span id="farmerDeliveryQty">0.00</span> <span class="farmer-slip-qty-unit">Liters</span>
                    </div>
                    <p class="farmer-slip-sub" id="farmerDeliverySub">Cow Milk &bull; Passed Adulteration</p>
                  </div>
                  <div class="farmer-slip-amount-box">
                    <div class="farmer-slip-amount" id="farmerDeliveryAmount">₹ 0.00</div>
                    <span class="farmer-slip-rate" id="farmerDeliveryRate">@ ₹ 0.00/L</span>
                  </div>
                </div>

                <!-- Parameters Grid -->
                <div class="farmer-slip-params">
                  <div class="farmer-param-col">
                    <div class="farmer-param-label">FAT</div>
                    <div class="farmer-param-val" id="farmerDeliveryFat">0.00%</div>
                  </div>
                  <div class="farmer-param-col border-center">
                    <div class="farmer-param-label">SNF</div>
                    <div class="farmer-param-val emerald" id="farmerDeliverySnf">0.00%</div>
                  </div>
                  <div class="farmer-param-col">
                    <div class="farmer-param-label">CLR</div>
                    <div class="farmer-param-val" id="farmerDeliveryClr">0.0</div>
                  </div>
                </div>

                <!-- WhatsApp Slip Action -->
                <button type="button" class="farmer-slip-whatsapp-btn" onclick="shareOrDownloadTodayReceipt()">
                  <i class="fa-brands fa-whatsapp"></i> Get Receipt on WhatsApp
                </button>
              </div>

              <!-- 2. 10-Day Settlement / Cycle Payout Status -->
              <div class="farmer-cycle-card">
                <div class="farmer-cycle-top">
                  <h4 class="farmer-cycle-title">Cycle Payout Status</h4>
                  <span class="farmer-cycle-disbursing" id="farmerCycleDisbursing">Disbursing in 3 Days</span>
                </div>

                <div class="farmer-cycle-box">
                  <div class="farmer-cycle-row">
                    <span id="farmerCycleMilkLabel">Milk Earned (0 Deliveries):</span>
                    <span class="farmer-cycle-num" id="farmerCycleMilkEarned">₹ 0.00</span>
                  </div>
                  <div class="farmer-cycle-row amber">
                    <span id="farmerCycleFeedLabel">Feed Deduction (0 Bags):</span>
                    <span class="farmer-cycle-num amber" id="farmerCycleFeedDeduction">- ₹ 0.00</span>
                  </div>
                  <div class="farmer-cycle-row net">
                    <span>Net Bank Credit:</span>
                    <span class="farmer-cycle-net-num" id="farmerCycleNetCredit">₹ 0.00</span>
                  </div>
                </div>

                <!-- Settlement Step Progress -->
                <div class="farmer-steps-row">
                  <div class="farmer-step-col active" id="stepCollected">✓ Collected</div>
                  <div class="farmer-step-col active" id="stepVerified">✓ Verified</div>
                  <div class="farmer-step-col pending" id="stepBankNeft">⏳ Bank NEFT</div>
                </div>
              </div>

              <!-- 3. Past 7 Days Quality Trend Card (Fat %) -->
              <div class="farmer-trend-card">
                <div class="farmer-trend-top">
                  <h4 class="farmer-trend-title">Your Quality Trend (Fat %)</h4>
                  <span class="farmer-trend-avg" id="farmerTrendAvg">Avg: 0.00%</span>
                </div>

                <!-- 7 Daily Sparkline Bars -->
                <div class="farmer-trend-bars-row" id="farmerTrendBarsRow">
                  <div class="farmer-bar-wrap" title="Mon"><div class="farmer-bar" style="height: 60%;"></div></div>
                  <div class="farmer-bar-wrap" title="Tue"><div class="farmer-bar" style="height: 70%;"></div></div>
                  <div class="farmer-bar-wrap" title="Wed"><div class="farmer-bar" style="height: 65%;"></div></div>
                  <div class="farmer-bar-wrap" title="Thu"><div class="farmer-bar" style="height: 80%;"></div></div>
                  <div class="farmer-bar-wrap" title="Fri"><div class="farmer-bar" style="height: 85%;"></div></div>
                  <div class="farmer-bar-wrap" title="Sat"><div class="farmer-bar" style="height: 75%;"></div></div>
                  <div class="farmer-bar-wrap active" title="Sun"><div class="farmer-bar active" style="height: 80%;"></div></div>
                </div>
                <div class="farmer-trend-days-row" id="farmerTrendDaysRow">
                  <span>Mon</span><span>Tue</span><span>Wed</span><span>Thu</span><span>Fri</span><span>Sat</span><span class="active-day">Sun</span>
                </div>
              </div>

            </div>

            <!-- Profile Summary & Compatibility Anchors -->
            <div class="home-overview-grid auto-style-7002f9" style="display: none;">
              <div class="overview-card auto-style-25ef71">
                <h4><i class="fa-solid fa-user"></i> My Profile</h4>
                <div class="auto-style-6841c5">
                  <img id="home_u_profile_img" class="profile-pic auto-style-35e902"
                    src="static/default_avatar.png" alt="Profile Photo" onerror="this.onerror=null; this.src='static/default_avatar.png';">
                  <div>
                    <h5 id="home_p_user_name" class="auto-style-05ec06">Loading...</h5>
                    <p class="auto-style-601c1f">
                      <i class="fa-solid fa-id-badge auto-style-0de2aa"></i> ID: <span id="home_p_user_id"></span>
                    </p>
                    <p class="auto-style-2e41dd">
                      <i class="fa-solid fa-phone auto-style-82531c"></i> <span id="home_p_phone"></span>
                    </p>
                  </div>
                </div>
              </div>
            </div>\n\n            """.replace('\n', nl)

if home_sec_start != -1 and today_milk_start != -1:
    text = text[:home_sec_start] + farmer_mobile_html + text[today_milk_start:]
    print("Farmer Mobile Card added to user.html!")
else:
    print("WARNING: homeSection boundaries not found!")

with open(path, 'w', encoding='utf-8') as f:
    f.write(text)

print("user.html updated successfully!")
