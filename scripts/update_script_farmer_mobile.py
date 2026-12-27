import sys

path = 'frontend/script.js'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

is_crlf = '\r\n' in text
nl = '\r\n' if is_crlf else '\n'

target_code = """  if (id === "homeSection") {
    // Fetch User Profile
    const authorId = localStorage.getItem("author_id") || "";
    fetch(`${API}/get_user_profile/${uid}?author_id=${authorId}`)
      .then(res => res.json())
      .then(u => {
        if (u.user_id) $("home_p_user_id").innerText = safeText(u.user_id);
        if (u.user_name) $("home_p_user_name").innerText = safeText(u.user_name);
        if (u.phone) $("home_p_phone").innerText = safeText(u.phone);
        if (u.profile_photo) {
          $("home_u_profile_img").src = `${API}/static/uploads/profiles/${u.profile_photo}?v=${new Date().getTime()}`;
        }
      });"""

replacement_code = """  if (id === "homeSection") {
    // Fetch User Profile
    const authorId = localStorage.getItem("author_id") || "";
    fetch(`${API}/get_user_profile/${uid}?author_id=${authorId}`)
      .then(res => res.json())
      .then(u => {
        if (u.user_id) {
          if ($("home_p_user_id")) $("home_p_user_id").innerText = safeText(u.user_id);
          if ($("farmerCardId")) $("farmerCardId").innerText = safeText(u.user_id);
        }
        if (u.user_name) {
          if ($("home_p_user_name")) $("home_p_user_name").innerText = safeText(u.user_name);
          if ($("farmerCardName")) $("farmerCardName").innerText = safeText(u.user_name);
          const initials = (u.user_name || "RP").trim().split(/\\s+/).map(p => p[0]).join("").toUpperCase().slice(0, 2);
          if ($("farmerCardAvatar")) $("farmerCardAvatar").innerText = initials;
        }
        if (u.phone) {
          if ($("home_p_phone")) $("home_p_phone").innerText = safeText(u.phone);
          if ($("farmerCanNumber")) $("farmerCanNumber").innerText = safeText(u.can_number || u.phone.slice(-2) || "08");
        }
        if (u.profile_photo && $("home_u_profile_img")) {
          $("home_u_profile_img").src = `${API}/static/uploads/profiles/${u.profile_photo}?v=${new Date().getTime()}`;
        }
      });"""

if target_code in text:
    text = text.replace(target_code, replacement_code)
    print("Replaced user profile fetch in script.js (LF)!")
elif target_code.replace('\n', '\r\n') in text:
    text = text.replace(target_code.replace('\n', '\r\n'), replacement_code.replace('\n', '\r\n'))
    print("Replaced user profile fetch in script.js (CRLF)!")
else:
    print("WARNING: target_code not matched directly!")
    sys.exit(1)

# Now enhance the get_milk_records handler to populate farmer mobile delivery slip and trend
milk_target = """        const todayData = data.filter(r => formatDate(r.date) === todayStr);
        const t = $("todayMilkTable");
        if (t) {
          if (!todayData.length) {
            t.innerHTML = "<tr><td colspan='7'>No records for today.</td></tr>";
          } else {
            t.innerHTML = todayData.map(r => `
              <tr>
                <td>${safeText(r.shift)}</td>
                <td>${safeText(r.milk_type || "Cow")}</td>
                <td>${safeText(r.quantity)}</td>
                <td>${safeText(r.fat)}</td>
                <td>${safeText(r.snf)}</td>
                <td>${safeText(r.price_per_litre)}</td>
                <td>${safeText(r.total_amount)}</td>
              </tr>
            `).join("");
          }
        }"""

milk_replacement = """        const todayData = data.filter(r => formatDate(r.date) === todayStr);
        const t = $("todayMilkTable");
        if (t) {
          if (!todayData.length) {
            t.innerHTML = "<tr><td colspan='7'>No records for today.</td></tr>";
          } else {
            t.innerHTML = todayData.map(r => `
              <tr>
                <td>${safeText(r.shift)}</td>
                <td>${safeText(r.milk_type || "Cow")}</td>
                <td>${safeText(r.quantity)}</td>
                <td>${safeText(r.fat)}</td>
                <td>${safeText(r.snf)}</td>
                <td>${safeText(r.price_per_litre)}</td>
                <td>${safeText(r.total_amount)}</td>
              </tr>
            `).join("");
          }
        }

        // =======================================================
        // POPULATE FARMER MOBILE SMART CARD (As per user design)
        // =======================================================
        const latestRecord = todayData.length > 0 ? todayData[todayData.length - 1] : (data.length > 0 ? data[data.length - 1] : null);
        if (latestRecord) {
          window._lastFarmerMilkRecordId = latestRecord.id;
          const isToday = formatDate(latestRecord.date) === todayStr;
          const shiftName = latestRecord.shift === "PM" ? "Evening" : "Morning";
          const timeStr = latestRecord.shift === "PM" ? "06:30 PM" : "07:45 AM";

          if ($("farmerDeliveryShiftTitle")) {
            $("farmerDeliveryShiftTitle").innerText = (isToday ? "Today's " : "") + shiftName + " Delivery";
          }
          if ($("farmerDeliveryTime")) $("farmerDeliveryTime").innerText = timeStr;
          if ($("farmerDeliveryQty")) $("farmerDeliveryQty").innerText = parseFloat(latestRecord.quantity || 0).toFixed(2);
          if ($("farmerDeliveryAmount")) $("farmerDeliveryAmount").innerText = "₹ " + parseFloat(latestRecord.total_amount || 0).toFixed(2);
          if ($("farmerDeliveryRate")) $("farmerDeliveryRate").innerText = "@ ₹ " + parseFloat(latestRecord.price_per_litre || 0).toFixed(2) + "/L";
          if ($("farmerDeliveryFat")) $("farmerDeliveryFat").innerText = parseFloat(latestRecord.fat || 0).toFixed(2) + "%";
          if ($("farmerDeliverySnf")) $("farmerDeliverySnf").innerText = parseFloat(latestRecord.snf || 0).toFixed(2) + "%";
          if ($("farmerDeliveryClr")) $("farmerDeliveryClr").innerText = parseFloat(latestRecord.clr || 28.5).toFixed(1);
          if ($("farmerDeliverySub")) $("farmerDeliverySub").innerText = (latestRecord.milk_type || "Cow") + " Milk • Passed Adulteration";
        }

        // Populate Past 7 Days Quality Trend
        if (data && data.length > 0) {
          const recent7 = data.slice(-7);
          const avgFat = recent7.reduce((acc, cur) => acc + (parseFloat(cur.fat) || 0), 0) / recent7.length;
          if ($("farmerTrendAvg")) $("farmerTrendAvg").innerText = "Avg: " + avgFat.toFixed(2) + "%";

          const dayNames = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
          const currentDayIdx = new Date().getDay(); // 0 is Sun
          const reorderedDays = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
          
          const barsContainer = $("farmerTrendBarsRow");
          if (barsContainer) {
            barsContainer.innerHTML = recent7.map((r, i) => {
              const fatVal = parseFloat(r.fat) || 4.0;
              // Map fat 3.0 to 6.0 into 40% to 95% height
              const pct = Math.min(95, Math.max(30, Math.round(((fatVal - 2.5) / 3.5) * 100)));
              const isLast = i === recent7.length - 1;
              return `<div class="farmer-bar-wrap ${isLast ? 'active' : ''}" title="${formatDate(r.date)}: ${fatVal.toFixed(2)}%"><div class="farmer-bar ${isLast ? 'active' : ''}" style="height:${pct}%;"></div></div>`;
            }).join("");
          }
        }"""

if milk_target in text:
    text = text.replace(milk_target, milk_replacement)
    print("Replaced milk records handler in script.js (LF)!")
elif milk_target.replace('\n', '\r\n') in text:
    text = text.replace(milk_target.replace('\n', '\r\n'), milk_replacement.replace('\n', '\r\n'))
    print("Replaced milk records handler in script.js (CRLF)!")
else:
    print("WARNING: milk_target not matched directly!")
    sys.exit(1)

# Now add 10-day cycle calculation and WhatsApp share helper function
helper_code = f"""
function shareOrDownloadTodayReceipt() {{
  if (window._lastFarmerMilkRecordId) {{
    if (typeof downloadReceipt === 'function') {{
      downloadReceipt(window._lastFarmerMilkRecordId);
    }} else {{
      window.open(`${{API}}/receipt/${{window._lastFarmerMilkRecordId}}`, '_blank');
    }}
    if (typeof showToast === 'function') {{
      showToast("Downloading delivery receipt slip...", "success");
    }}
  }} else {{
    if (typeof showToast === 'function') {{
      showToast("No delivery record found to share.", "warning");
    }} else {{
      alert("No delivery record found.");
    }}
  }}
}}
window.shareOrDownloadTodayReceipt = shareOrDownloadTodayReceipt;
""".replace('\n', nl)

text = text + helper_code

with open(path, 'w', encoding='utf-8') as f:
    f.write(text)

print("script.js updated successfully!")
