import re

path = 'frontend/author.html'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

is_crlf = '\r\n' in text
nl = '\r\n' if is_crlf else '\n'

# 1. Fonts in <head>
extra_fonts = """    <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@20..48,100..700,0..1,-50..200" />"""
extra_fonts_crlf = extra_fonts.replace('\n', '\r\n')
if extra_fonts in text:
    text = text.replace(extra_fonts + '\n', '')
elif extra_fonts_crlf in text:
    text = text.replace(extra_fonts_crlf + '\r\n', '')

# 2. Header
header_re = re.compile(
    r'<!-- ===== ERP HEADER ===== -->\s*<div class="header">.*?<!-- End ERP Header / content -->',
    re.DOTALL
)
# Let's find the header block precisely
header_start = text.find('<!-- ===== ERP HEADER ===== -->')
sidebar_start = text.find('<!-- ===== SIDEBAR ===== -->')

clean_header = f"""<!-- ===== ERP HEADER ===== -->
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
      </div>\n\n      """.replace('\n', nl)

if header_start != -1 and sidebar_start != -1:
    text = text[:header_start] + clean_header + text[sidebar_start:]
    print("Header reverted successfully!")
else:
    print("WARNING: Header tags not found!")

# 3. #home section
home_start = text.find('<div id="home" class="section active">')
amcu_start = text.find('<div id="amcu" class="section')

clean_home = f"""<div id="home" class="section active">
            <div class="erp-card">
              <div class="erp-card-title"><i class="fa-solid fa-house"></i> Dashboard Home</div>
              <div class="auto-style-fb8485">
                <!-- Clock Card -->
                <div class="auto-style-00b1a5">
                  <div id="homeDate" class="auto-style-f42ca4"></div>
                  <div id="homeDay" class="auto-style-ea8db8"></div>
                  <div id="homeTime" class="auto-style-9b77d6"></div>
                  <div id="homeShift" class="auto-style-42529c"></div>
                </div>
                <!-- Milk Centre -->
                <div class="erp-card auto-style-a2d48c">
                  <div class="auto-style-435648">Active Milk Centre</div>
                  <div id="homeMilkCenterName" class="auto-style-eadd37"></div>
                </div>
              </div>
            </div>
          </div>\n\n          """.replace('\n', nl)

if home_start != -1 and amcu_start != -1:
    text = text[:home_start] + clean_home + text[amcu_start:]
    print("Home section reverted successfully!")
else:
    print("WARNING: Home or AMCU start not found!")

# 4. Remove .amcu-hardware-telemetry-strip
strip_re = re.compile(
    r'\s*<div class="amcu-hardware-telemetry-strip">.*?</div>\s*</div>',
    re.DOTALL
)
# Let's see what is inside amcu-metrics-bar
metrics_pattern = """                <div class="amcu-hardware-telemetry-strip">
                  <div class="amcu-telemetry-chip online" onclick="openAmcuSettings()" style="cursor: pointer;" title="Scale Status - Click to open settings">
                    <span class="pulse-dot pulse-dot-green"></span>
                    <span>Scale: 0.00 kg Tare OK</span>
                  </div>
                  <div class="amcu-telemetry-chip online" onclick="openAmcuSettings()" style="cursor: pointer;" title="Analyzer Status - Click to open settings">
                    <i class="fa-solid fa-microchip"></i>
                    <span>Analyzer: Ready</span>
                  </div>
                </div>"""
if metrics_pattern in text:
    text = text.replace(metrics_pattern, "")
    print("amcu-hardware-telemetry-strip removed (LF)!")
elif metrics_pattern.replace('\n', '\r\n') in text:
    text = text.replace(metrics_pattern.replace('\n', '\r\n'), "")
    print("amcu-hardware-telemetry-strip removed (CRLF)!")
else:
    print("Telemetry pattern not matched directly, checking regex...")
    m = re.search(r'\s*<div class="amcu-hardware-telemetry-strip">.*?</div>\s*</div>\s*</div>', text, re.DOTALL)
    if m:
        text = text[:m.start()] + text[m.end()-6:]
        print("amcu-hardware-telemetry-strip removed via regex!")

with open(path, 'w', encoding='utf-8') as f:
    f.write(text)

print("author.html updated!")
