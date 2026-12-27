# scripts/patch_top_nav.py
with open('frontend/author.html', 'r', encoding='utf-8') as f:
    c = f.read()

old_nav_block = """      <!-- ===== ERP HEADER ===== -->
      <div class="header">
        <!-- Sidebar Toggle -->
        <button type="button" class="btn-sidebar-toggle" onclick="toggleSidebar()" title="Menu">
          <i class="fa-solid fa-bars"></i>
        </button>

        <!-- Brand Center -->
        <div class="header-brand">
          <div class="header-brand-title"><i class="fa-solid fa-droplet auto-style-d70f0b"></i> &nbsp;Milk Hub ERP</div>
          <div class="header-brand-subtitle">Milk Collection Management System</div>
        </div>

        <!-- Right side -->
        <div class="header-right">
          <div class="header-user-info">
            <span class="header-user-name" id="authorBadge">Loading...</span>
            <span class="header-center-badge" id="authorMilkCenterBadge">Milk Centre</span>
          </div>
          <button id="authorLogoutBtn" type="button" onclick="logout()">
            <i class="fa-solid fa-right-from-bracket"></i> Logout
          </button>
        </div>
      </div>

      <div class="dashboard">

        <!-- ===== SIDEBAR ===== -->
        <div class="sidebar">
          <div class="sidebar-header">
            <span class="sidebar-logo"><i class="fa-solid fa-droplet auto-style-0de2aa"></i> Navigation</span>
            <button class="close-sidebar-btn" type="button" onclick="toggleSidebar()" title="Close Sidebar">
              <i class="fa-solid fa-xmark"></i>
            </button>
          </div>

          <nav class="sidebar-nav">
            <span class="sidebar-nav-item" onclick="showSection('home')">
              <i class="fa-solid fa-house icon-home"></i> Home
            </span>
            <span class="sidebar-nav-item" onclick="showSection('amcu')">
              <i class="fa-solid fa-clipboard-list icon-amcu"></i> AMCU Direct Entry
            </span>

            <span class="sidebar-nav-item" onclick="showSection('feed')">
              <i class="fa-solid fa-wheat-awn icon-feed"></i> Feed Entry <span id="sidebarFeedOrdersBadge" class="badge auto-style-3db850">0</span>
            </span>
            <span class="sidebar-nav-item" onclick="showSection('rate'); loadAuthorRateTrends();">
              <i class="fa-solid fa-chart-line icon-rate"></i> Rate Chart & Trends
            </span>
            <span class="sidebar-nav-item" onclick="showSection('reportSection')">
              <i class="fa-solid fa-chart-bar icon-reports"></i> Reports
            </span>
            <span class="sidebar-nav-item" onclick="showSection('disputesSection'); loadAdminDisputes();">
              <i class="fa-solid fa-triangle-exclamation icon-disputes"></i> Disputes
            </span>
            <span class="sidebar-nav-item" onclick="showSection('authorAiInsightsSection'); loadAuthorAiInsights();">
              <i class="fa-solid fa-brain icon-ai"></i> AI Insights
            </span>
            <span class="sidebar-nav-item" onclick="showSection('authorProfilesSection'); switchProfilesTab('members');">
              <i class="fa-solid fa-address-card icon-profiles"></i> Member &amp; Cattle Profiles
            </span>
            <span class="sidebar-nav-item" onclick="showSection('authorPassbookSection'); initAuthorPassbook(); switchPortalTab('overallReport');">
              <i class="fa-solid fa-wallet icon-passbook"></i> Member Account & Payout
            </span>
          </nav>

          <div class="settings-btn-container">
            <button id="btnAuthorSidebarSettings" type="button" class="settings-icon-btn"
              onclick="showSection('authorSettings'); loadCenterSettings();" title="Settings">
              <i class="fa-solid fa-gear"></i> Settings
            </button>
          </div>
        </div>

        <!-- ===== CONTENT AREA ===== -->
        <div class="content">"""

new_nav_block = """      <!-- ===== ENTERPRISE TOP NAVIGATION BAR ===== -->
      <header class="enterprise-top-nav">
        <!-- Row 1: Brand, Status Pill, Operator Profile -->
        <div class="top-nav-brand-row">
          <div class="top-brand-left">
            <div class="top-brand-icon">
              <i class="fa-solid fa-droplet"></i>
            </div>
            <div class="top-brand-info">
              <div class="top-brand-title">
                MILK HUB ERP <span class="top-version-badge">V4.8 ENTERPRISE</span>
              </div>
              <div class="top-brand-sub" id="topNavCenterSubtitle">
                AMCU-04 • Anand Dairy Cooperative Society (Anand Zone)
              </div>
            </div>
          </div>

          <div class="top-sync-status-pill">
            <i class="fa-solid fa-circle top-sync-dot"></i>
            <span id="topNavSyncStatus">AMCU-04 • Online (Cloud Sync Master)</span>
          </div>

          <div class="top-operator-profile">
            <div class="operator-meta">
              <span class="operator-name" id="topNavAuthorName">Rajesh Kumar</span>
              <span class="operator-title" id="topNavAuthorRole">Supervisor / Lab Incharge</span>
            </div>
            <div class="operator-avatar-circle" id="topNavAuthorAvatar">RK</div>
            <button id="authorLogoutBtn" type="button" class="top-btn-logout" onclick="authorLogout()" title="Logout">
              <i class="fa-solid fa-arrow-right-from-bracket"></i> Logout
            </button>
          </div>
        </div>

        <!-- Row 2: Horizontal Section Tabs -->
        <div class="top-nav-tabs-row">
          <nav class="top-horizontal-nav" id="topHorizontalNav">
            <button type="button" class="top-nav-tab active" data-section="home" onclick="showSection('home')">
              <i class="fa-solid fa-house"></i> Home
            </button>
            <button type="button" class="top-nav-tab" data-section="amcu" onclick="showSection('amcu')">
              <i class="fa-solid fa-clipboard-list"></i> AMCU Direct Entry
            </button>
            <button type="button" class="top-nav-tab" data-section="feed" onclick="showSection('feed')">
              <i class="fa-solid fa-wheat-awn"></i> Feed Entry <span id="sidebarFeedOrdersBadge" class="nav-mini-badge is-hidden">0</span>
            </button>
            <button type="button" class="top-nav-tab" data-section="rate" onclick="showSection('rate'); loadAuthorRateTrends();">
              <i class="fa-solid fa-chart-line"></i> Rate Chart &amp; Trends
            </button>
            <button type="button" class="top-nav-tab" data-section="reportSection" onclick="showSection('reportSection')">
              <i class="fa-solid fa-chart-bar"></i> Reports
            </button>
            <button type="button" class="top-nav-tab" data-section="disputesSection" onclick="showSection('disputesSection'); loadAdminDisputes();">
              <i class="fa-solid fa-triangle-exclamation"></i> Disputes
            </button>
            <button type="button" class="top-nav-tab" data-section="authorAiInsightsSection" onclick="showSection('authorAiInsightsSection'); loadAuthorAiInsights();">
              <i class="fa-solid fa-brain"></i> AI Insights <span class="nav-new-pill">NEW</span>
            </button>
            <button type="button" class="top-nav-tab" data-section="authorProfilesSection" onclick="showSection('authorProfilesSection'); switchProfilesTab('members');">
              <i class="fa-solid fa-address-card"></i> Member &amp; Cattle Profiles
            </button>
            <button type="button" class="top-nav-tab" data-section="authorPassbookSection" onclick="showSection('authorPassbookSection'); initAuthorPassbook(); switchPortalTab('overallReport');">
              <i class="fa-solid fa-wallet"></i> Member Account &amp; Payout
            </button>
            <button type="button" class="top-nav-tab" data-section="authorSettings" onclick="showSection('authorSettings'); loadCenterSettings();">
              <i class="fa-solid fa-gear"></i> Settings
            </button>
          </nav>
        </div>
      </header>

      <div class="dashboard enterprise-fullwidth">
        <!-- ===== CONTENT AREA ===== -->
        <div class="content enterprise-content-full">"""

c = c.replace('\r\n', '\n')
old_nav_block = old_nav_block.replace('\r\n', '\n')
new_nav_block = new_nav_block.replace('\r\n', '\n')

if old_nav_block in c:
    c = c.replace(old_nav_block, new_nav_block)
    with open('frontend/author.html', 'w', encoding='utf-8') as f:
        f.write(c)
    print("Successfully replaced top navigation in author.html.")
else:
    print("old_nav_block not found in author.html.")
