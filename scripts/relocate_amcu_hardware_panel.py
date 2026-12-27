import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

def update_css():
    with open("frontend/style.css", "r", encoding="utf-8") as f:
        content = f.read()

    css_addition = """/* ================================================
   AMCU SETTINGS MODAL & HARDWARE SECTION
   ================================================ */
.amcu-settings-modal-dialog {
  background: #ffffff;
  max-width: 680px;
  width: 95%;
  max-height: 90vh;
  overflow-y: auto;
  padding: 24px;
  border-radius: 14px;
  position: relative;
  box-shadow: 0 12px 40px rgba(0, 0, 0, 0.25);
  margin: 20px auto;
}

.amcu-settings-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid #e2e8f0;
  padding-bottom: 14px;
  margin-bottom: 18px;
}

.amcu-settings-title {
  margin: 0;
  font-size: 1.25rem;
  color: #1e293b;
  display: flex;
  align-items: center;
  gap: 10px;
  font-weight: 700;
}

.amcu-settings-title i {
  color: var(--primary);
}

.amcu-settings-section-title {
  font-size: 0.92rem;
  font-weight: 700;
  color: #334155;
  margin-bottom: 10px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.amcu-settings-fields-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
  gap: 10px;
  background: #f8fafc;
  padding: 14px;
  border-radius: 8px;
  border: 1px solid #e2e8f0;
  margin-bottom: 18px;
}
"""

    if ".amcu-settings-modal-dialog" not in content:
        target = "/* ================================================\n   AMCU FOOTER (SUMMARY)"
        target_crlf = "/* ================================================\r\n   AMCU FOOTER (SUMMARY)"
        if target in content:
            content = content.replace(target, css_addition + "\n" + target, 1)
        elif target_crlf in content:
            content = content.replace(target_crlf, css_addition.replace("\n", "\r\n") + "\r\n" + target_crlf, 1)
        else:
            print("Warning: AMCU FOOTER marker not found in style.css")
            return False
        with open("frontend/style.css", "w", encoding="utf-8") as f:
            f.write(content)
        print("Updated frontend/style.css successfully.")
    else:
        print("style.css already contains amcu-settings-modal-dialog.")
    return True

def update_author_html():
    with open("frontend/author.html", "r", encoding="utf-8") as f:
        html = f.read()

    # 1. Add Settings button to AMCU Toolbar if not already present
    settings_btn = """                  <button type="button" class="toolbar-btn" onclick="openAmcuSettings()" title="AMCU & Hardware Settings" style="background: #0f766e; color: white;">
                    <i class="fa-solid fa-gear"></i> Settings
                  </button>"""
    if "openAmcuSettings()\" title=\"AMCU & Hardware Settings\"" not in html:
        rfid_btn = '<button type="button" class="toolbar-btn auto-style-daa67d" onclick="simulateRfidScan()"><i\n                      class="fa-solid fa-rss"></i> Simulate RFID Can</button>'
        rfid_btn_crlf = '<button type="button" class="toolbar-btn auto-style-daa67d" onclick="simulateRfidScan()"><i\r\n                      class="fa-solid fa-rss"></i> Simulate RFID Can</button>'
        if rfid_btn in html:
            html = html.replace(rfid_btn, rfid_btn + "\n" + settings_btn, 1)
            print("Added Settings button to AMCU toolbar (LF).")
        elif rfid_btn_crlf in html:
            html = html.replace(rfid_btn_crlf, rfid_btn_crlf + "\r\n" + settings_btn.replace("\n", "\r\n"), 1)
            print("Added Settings button to AMCU toolbar (CRLF).")

    # 2. Make telemetry chips clickable
    chip_scale_old = '<div class="amcu-telemetry-chip online">\n                    <span class="pulse-dot pulse-dot-green"></span>\n                    <span>Scale: 0.00 kg Tare OK</span>\n                  </div>'
    chip_scale_old_crlf = '<div class="amcu-telemetry-chip online">\r\n                    <span class="pulse-dot pulse-dot-green"></span>\r\n                    <span>Scale: 0.00 kg Tare OK</span>\r\n                  </div>'
    chip_scale_new = '<div class="amcu-telemetry-chip online" onclick="openAmcuSettings()" style="cursor: pointer;" title="Scale Status - Click to open settings">\n                    <span class="pulse-dot pulse-dot-green"></span>\n                    <span>Scale: 0.00 kg Tare OK</span>\n                  </div>'
    if chip_scale_old in html:
        html = html.replace(chip_scale_old, chip_scale_new, 1)
    elif chip_scale_old_crlf in html:
        html = html.replace(chip_scale_old_crlf, chip_scale_new.replace("\n", "\r\n"), 1)

    chip_analyzer_old = '<div class="amcu-telemetry-chip online">\n                    <i class="fa-solid fa-microchip"></i>\n                    <span>Analyzer: Ready</span>\n                  </div>'
    chip_analyzer_old_crlf = '<div class="amcu-telemetry-chip online">\r\n                    <i class="fa-solid fa-microchip"></i>\r\n                    <span>Analyzer: Ready</span>\r\n                  </div>'
    chip_analyzer_new = '<div class="amcu-telemetry-chip online" onclick="openAmcuSettings()" style="cursor: pointer;" title="Analyzer Status - Click to open settings">\n                    <i class="fa-solid fa-microchip"></i>\n                    <span>Analyzer: Ready</span>\n                  </div>'
    if chip_analyzer_old in html:
        html = html.replace(chip_analyzer_old, chip_analyzer_new, 1)
    elif chip_analyzer_old_crlf in html:
        html = html.replace(chip_analyzer_old_crlf, chip_analyzer_new.replace("\n", "\r\n"), 1)

    # 3. Extract amcuHardwarePanel from top and remove it from there
    hw_panel_pattern = r'(\s*<!-- AMCU Settings Pop-up Modal -->\s*<!-- AMCU HARDWARE STATUS & NOTIFICATION BOX -->\s*<div id="amcuHardwarePanel" class="amcu-hw-panel hw-disconnected">[\s\S]*?</div>\s*</div>\s*<!-- HARDWARE GUIDE & SETUP MODAL -->)'
    match = re.search(hw_panel_pattern, html)
    if not match:
        print("Hardware panel pattern did not match directly, checking alternate regex...")
        # Check if amcuHardwarePanel exists in top amcu section
        top_hw_pattern = r'(\s*<!-- AMCU HARDWARE STATUS & NOTIFICATION BOX -->\s*<div id="amcuHardwarePanel"[\s\S]*?</div>\s*<!-- HARDWARE GUIDE & SETUP MODAL -->)'
        match = re.search(top_hw_pattern, html)

    if match:
        print("Found amcuHardwarePanel at top. Removing from top section...")
        html = html[:match.start()] + "\n\n" + html[match.end():]
    else:
        print("Note: amcuHardwarePanel not found in top position (may already be moved).")

    # 4. Now update amcuSettingsModal with the new dialog containing the hardware panel
    new_modal = """          <div id="amcuSettingsModal" class="modal auto-style-8784d9">
              <div class="modal-content erp-card amcu-settings-modal-dialog">
                <div class="amcu-settings-header">
                  <h3 class="amcu-settings-title"><i class="fa-solid fa-gear"></i> AMCU Settings & Hardware</h3>
                  <span onclick="closeAmcuSettings()" class="auto-style-432b50 modal-close-btn">&times;</span>
                </div>

                <!-- HARDWARE SECTION -->
                <div class="amcu-settings-section-title">
                  <i class="fa-solid fa-microchip" style="color: var(--primary);"></i> Hardware & Machine Connection
                </div>

                <!-- AMCU HARDWARE STATUS & NOTIFICATION BOX -->
                <div id="amcuHardwarePanel" class="amcu-hw-panel hw-disconnected" style="margin: 0 0 18px 0;">
                  <div class="amcu-hw-main">
                    <div class="amcu-hw-status-col">
                      <div class="amcu-hw-badge-row">
                        <span id="hwStatusDot" class="hw-dot hw-dot-disconnected"></span>
                        <strong id="hwStatusText" class="hw-status-title">Hardware: Disconnected</strong>
                        <span id="hwProfileTag" class="hw-profile-tag is-hidden"></span>
                      </div>
                      <div id="hwStatusDesc" class="hw-status-desc">
                        Milk analyzer not streaming data. Connect USB COM port or run local bridge.
                      </div>
                    </div>

                    <!-- Live Reading Details Box -->
                    <div id="hwReadingCard" class="hw-reading-card is-hidden">
                      <div class="hw-reading-header">
                        <span><i class="fa-solid fa-microchip"></i> Machine Reading Ingested</span>
                        <span id="hwReadingAge" class="hw-reading-timer">Just now</span>
                      </div>
                      <div class="hw-reading-params">
                        <span class="hw-param-item">FAT: <strong id="hwFatVal">0.00</strong>%</span>
                        <span class="hw-param-item">SNF: <strong id="hwSnfVal">0.00</strong>%</span>
                        <span class="hw-param-item">CLR: <strong id="hwClrVal">0.0</strong></span>
                        <span id="hwWaterWrap" class="hw-param-item is-hidden">Water: <strong id="hwWaterVal">0.0</strong>%</span>
                      </div>
                    </div>

                    <!-- Action Toolbar -->
                    <div class="amcu-hw-actions">
                      <button type="button" id="btnWebSerial" class="hw-action-btn hw-btn-usb" onclick="toggleWebSerialConnection()" title="Directly connect analyzer USB/COM port in Google Chrome / MS Edge">
                        <i class="fa-solid fa-plug"></i> <span id="btnWebSerialText">Connect COM Port</span>
                      </button>
                      <button type="button" class="hw-action-btn hw-btn-test" onclick="simulateHardwareReading()" title="Test auto-fill with a sample test reading (F10)">
                        <i class="fa-solid fa-bolt"></i> Test Machine (F10)
                      </button>
                      <button type="button" class="hw-action-btn hw-btn-diag" onclick="closeAmcuSettings(); showSection('authorSettings'); showSettingsTab('hardwareSettings');" title="Open Hardware Diagnostics & Settings Tab">
                        <i class="fa-solid fa-microchip"></i> Diagnostics
                      </button>
                      <button type="button" class="hw-action-btn hw-btn-info" onclick="openHardwareGuideModal()" title="View Hardware Setup Guide">
                        <i class="fa-solid fa-circle-question"></i> Guide
                      </button>
                    </div>
                  </div>

                  <!-- Hardware Alert Notification Banner -->
                  <div id="hwNotificationBanner" class="hw-notification-banner is-hidden">
                    <div class="hw-banner-content">
                      <i id="hwBannerIcon" class="fa-solid fa-circle-info"></i>
                      <span id="hwBannerMsg">Hardware notification</span>
                    </div>
                    <button type="button" class="hw-banner-dismiss" onclick="dismissHardwareNotification()">&times;</button>
                  </div>
                </div>

                <!-- FIELD AUTO-LOCK SECTION -->
                <div class="amcu-settings-section-title">
                  <i class="fa-solid fa-sliders" style="color: var(--primary);"></i> Field Auto-Lock & Shortcuts (F2 - F8)
                </div>

                <div class="amcu-settings-fields-grid">
                  <label class="auto-style-9283ca">
                    <input type="checkbox" id="chkQtyAuto" onchange="toggleAmcuFieldEditability()" checked
                      class="auto-style-5d0dc5" title="Chkqtyauto">
                    <span>Qty Auto (F2)</span>
                  </label>
                  <label class="auto-style-9283ca">
                    <input type="checkbox" id="chkFat" onchange="toggleAmcuFieldEditability()" checked
                      class="auto-style-5d0dc5" title="Chkfat">
                    <span>FAT (F3)</span>
                  </label>
                  <label class="auto-style-9283ca">
                    <input type="checkbox" id="chkSnf" onchange="toggleAmcuFieldEditability()" checked
                      class="auto-style-5d0dc5" title="Chksnf">
                    <span>SNF (F4)</span>
                  </label>
                  <label class="auto-style-9283ca">
                    <input type="checkbox" id="chkPercent" onchange="toggleAmcuFieldEditability()" checked
                      class="auto-style-5d0dc5" title="Chkpercent">
                    <span>% (F5)</span>
                  </label>
                  <label class="auto-style-9283ca">
                    <input type="checkbox" id="chkRate" onchange="toggleAmcuFieldEditability()" checked
                      class="auto-style-5d0dc5" title="Chkrate">
                    <span>RATE (F6)</span>
                  </label>
                  <label class="auto-style-9283ca">
                    <input type="checkbox" id="chkSlip" checked class="auto-style-5d0dc5" title="Chkslip">
                    <span>Slip (F7)</span>
                  </label>
                  <label class="auto-style-9283ca">
                    <input type="checkbox" id="chkAmount" onchange="toggleAmcuFieldEditability()" checked
                      class="auto-style-5d0dc5" title="Chkamount">
                    <span>AMOUNT (F8)</span>
                  </label>
                </div>

                <div style="display: flex; justify-content: flex-end; gap: 10px;">
                  <button type="button" onclick="closeAmcuSettings()" class="auto-style-7d6e9e" style="max-width: 150px;">Done / Close</button>
                </div>
              </div>
            </div>"""

    old_modal_pattern = r'<div id="amcuSettingsModal"[\s\S]*?</div>\s*</div>\s*(?=<div id="hardwareGuideModal")'
    match_modal = re.search(old_modal_pattern, html)
    if match_modal:
        print("Found old amcuSettingsModal. Replacing with new modal...")
        html = html[:match_modal.start()] + new_modal + "\n\n          " + html[match_modal.end():]
    else:
        print("Could not match old amcuSettingsModal with regex!")
        return False

    # 5. Ensure hardwareGuideModal has proper styling & z-index
    guide_modal_old = '<div id="hardwareGuideModal" class="modal is-hidden">'
    guide_modal_new = '<div id="hardwareGuideModal" class="modal auto-style-8784d9 is-hidden" style="z-index: 1100;">'
    if guide_modal_old in html:
        html = html.replace(guide_modal_old, guide_modal_new, 1)
        print("Updated hardwareGuideModal attributes.")

    with open("frontend/author.html", "w", encoding="utf-8") as f:
        f.write(html)
    print("Successfully updated frontend/author.html!")
    return True

if __name__ == "__main__":
    c_ok = update_css()
    h_ok = update_author_html()
    print("Done. Status:", c_ok and h_ok)
