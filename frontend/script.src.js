const _isFile = window.location.protocol === "file:" || !window.location.hostname;
const _isLocal = _isFile || window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1";
const API = window.MILK_HUB_API_URL
  ? window.MILK_HUB_API_URL
  : (_isLocal
      ? (window.location.port === "5000" ? window.location.origin : "http://127.0.0.1:5000")
      : window.location.origin);

// Disable right-click context menu
document.addEventListener("contextmenu", (e) => {
  e.preventDefault();
});

// Disable inspector keyboard shortcuts
document.addEventListener("keydown", (e) => {
  if (
    e.key === "F12" || 
    e.keyCode === 123 ||
    (e.ctrlKey && e.shiftKey && (e.key === "I" || e.key === "J" || e.key === "C" || e.keyCode === 73 || e.keyCode === 74 || e.keyCode === 67)) ||
    (e.ctrlKey && (e.key === "U" || e.key === "u" || e.keyCode === 85))
  ) {
    e.preventDefault();
    return false;
  }
});


/* ======================
   HELPERS
====================== */
function $(id) {
  return document.getElementById(id);
}

function safeText(v) {
  return (v === null || v === undefined) ? "" : v;
}

function escapeHtml(str) {
  if (!str) return "";
  return str.toString()
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

/* ======================
   LOGOUT
====================== */
function logout() {
  localStorage.clear();
  window.location.href = "index.html";
}

/* ======================
   USER LOGIN
====================== */
function userLogin() {
  fetch(`${API}/user_login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      user_id: $("user_id").value.trim(),
      password: $("user_pass").value
    })
  })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        localStorage.setItem("user_id", data.user_id);
        localStorage.setItem("user_name", data.user_name || "");
        localStorage.setItem("author_id", data.author_id || "");
        window.location.href = "user.html";
      } else {
        alert("Invalid User Login");
      }
    })
    .catch(() => alert("User login failed"));
}

/* ======================
   AUTHOR LOGIN
====================== */
function authorLogin() {
  fetch(`${API}/author_login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      author_input: $("author_input").value.trim(),
      password: $("author_pass").value
    })
  })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        localStorage.setItem("author_id", data.author.author_id);
        localStorage.setItem("author_name", data.author.author_name);
        window.location.href = "author.html";
      } else {
        alert("Invalid Author Login");
      }
    })
    .catch(() => alert("Author login failed"));
}

/* ======================
   USER DASHBOARD
====================== */
function toggleProfile() {
  const box = $("profileBox");
  box.style.display = box.style.display === "block" ? "none" : "block";

  const aid = localStorage.getItem("author_id") || "";
  fetch(`${API}/get_user_profile/${localStorage.getItem("user_id")}?author_id=${aid}`)
    .then(res => res.json())
    .then(u => {
      $("p_user_id").innerText = safeText(u.user_id);
      $("p_user_name").innerText = safeText(u.user_name);
      $("p_phone").innerText = safeText(u.phone);
      if ($("p_aadhar"))      $("p_aadhar").innerText      = safeText(u.aadhar_no);
      if ($("p_bank_account")) $("p_bank_account").innerText = safeText(u.bank_account_no);
      if ($("p_ifsc"))        $("p_ifsc").innerText         = safeText(u.ifsc_code);
      if ($("p_bank_name"))   $("p_bank_name").innerText    = safeText(u.bank_name);
    });

  loadAuthorDetails();
}

function showMilk() {
  document.querySelectorAll(".section").forEach(s => s.classList.remove("active"));
  const milkEl = $("milk");
  if (milkEl) milkEl.classList.add("active");
  loadMilkRecords();
}

function showFeed() {
  document.querySelectorAll(".section").forEach(s => s.classList.remove("active"));
  const feedEl = $("feed");
  if (feedEl) feedEl.classList.add("active");
  loadFeedDetails();
}




/* ======================
   LOAD MILK / FEED (FIXED)
====================== */
let milkCache = [];
let feedCache = [];

function loadMilkRecords() {
  const uid = localStorage.getItem("user_id");
  if (!uid) return;

  const aid = localStorage.getItem("author_id") || "";
  fetch(`${API}/get_milk_records/${uid}?author_id=${aid}`)
    .then(res => res.json())
    .then(res => {
      milkCache = (res.success && Array.isArray(res.data)) ? res.data : [];
      renderMilk(milkCache);
      drawQualityTrendChart(milkCache);
    })
    .catch(() => renderMilk([]));
}

function renderMilk(data) {
  const t = $("milkTable");

  if (!data.length) {
    t.innerHTML = "<tr><td colspan='14'>No records</td></tr>";
    return;
  }

  t.innerHTML = data.map(r => {
    // Payment Status Badge Setup
    let badgeColor = "#6b7280";
    let badgeBg = "#f3f4f6";
    const status = (r.payment_status || "Pending").trim();
    if (status === "Paid") {
      badgeColor = "#15803d";
      badgeBg = "#dcfce7";
    } else if (status === "Processing") {
      badgeColor = "#b45309";
      badgeBg = "#fef3c7";
    }
    const statusBadge = `<span class="badge" style="background:${badgeBg}; color:${badgeColor}; font-weight:600; font-size:0.75rem; padding: 4px 8px; border-radius: 4px;">${status.toUpperCase()}</span>`;

    return `
      <tr>
        <td>${safeText(r.user_id)}</td>
        <td>${safeText(r.user_name)}</td>
        <td>${formatDate(r.date)}</td>
        <td>${safeText(r.shift)}</td>
        <td>${safeText(r.milk_type || "Cow")}</td>
        <td>${safeText(r.quantity)}</td>
        <td>${safeText(r.fat)}</td>
        <td>${safeText(r.snf)}</td>
        <td>
          ${(() => {
            let details = [];
            let explanations = [];
            if (r.adulteration_urea === "Positive") {
              details.push("Urea");
              explanations.push("Urea detected (chemical additive)");
            }
            if (r.adulteration_starch === "Positive") {
              details.push("Starch");
              explanations.push("Starch detected (density modifier)");
            }
            if (r.adulteration_detergent === "Positive") {
              details.push("Detergent");
              explanations.push("Detergent detected (emulsifier)");
            }
            const waterVal = parseFloat(r.adulteration_water) || 0.0;
            if (waterVal > 0) {
              details.push(`Water: ${waterVal}%`);
              explanations.push(`Added water detected (${waterVal}%)`);
            }

            if (details.length > 0) {
              return `
                <div style="display:flex; flex-direction:column; gap:4px;">
                  <span style="color:#e53e3e; font-weight:600; font-size:0.85rem;"><i class="fa-solid fa-triangle-exclamation"></i> Flagged</span>
                  <span style="color:#4b5563; font-size:0.72rem; line-height:1.2; font-style:italic;">${explanations.join(", ")}</span>
                </div>
              `;
            } else {
              return `<span style="color:#10b981; font-weight:500;"><i class="fa-solid fa-circle-check"></i> Pure</span>`;
            }
          })()}
        </td>
        <td>${safeText(r.per_litre)}</td>
        <td>${safeText(r.total_amount)}</td>
        <td>${statusBadge}</td>
        <td style="font-family:monospace; font-size:0.82rem;">${safeText(r.payment_utr || "—")}</td>
        <td>
          <div style="display:flex; gap:6px;">
            <button type="button" class="btn-outline" style="padding: 4px 8px; font-size: 0.75rem; border-color:#e53e3e; color:#e53e3e;" onclick="openRaiseDisputeModal(${r.id})">
              <i class="fa-solid fa-triangle-exclamation"></i> Dispute
            </button>
            <button type="button" class="btn-outline" style="padding: 4px 8px; font-size: 0.75rem;" onclick="openAuditTrailModal(${r.id})">
              <i class="fa-solid fa-clock-rotate-left"></i> History
            </button>
            <button type="button" class="btn-outline" style="padding: 4px 8px; font-size: 0.75rem; border-color:#10b981; color:#10b981;" onclick="downloadReceipt(${r.id})">
              <i class="fa-solid fa-print"></i> Receipt
            </button>
          </div>
        </td>
      </tr>
    `;
  }).join("");
}

function loadFeedDetails() {
  const uid = localStorage.getItem("user_id");
  if (!uid) {
    console.warn("User not logged in, skipping feed load");
    return;
  }

  const aid = localStorage.getItem("author_id") || "";
  fetch(`${API}/get_feed_details/${uid}?author_id=${aid}`)
    .then(res => res.json())
    .then(res => {
      feedCache = res.success ? res.data : [];
      renderFeed(feedCache);
    });
}


function renderFeed(data) {
  const t = $("feedTable");

  if (!data.length) {
    t.innerHTML = "<tr><td colspan='6'>No records</td></tr>";
    return;
  }

  t.innerHTML = data.map(r => `
    <tr>
      <td>${safeText(r.user_id)}</td>
      <td>${safeText(r.user_name)}</td>
      <td>${formatDate(r.date)}</td>
      <td>${safeText(r.feed_type)}</td>
      <td>${safeText(r.quantity)}</td>
      <td>${safeText(r.amount)}</td>
    </tr>
  `).join("");
}

/* ======================
   SEARCH
====================== */
function searchMilk() {
  const q = $("milkSearch").value.toLowerCase();
  renderMilk(
    milkCache.filter(r =>
      safeText(r.date).toLowerCase().includes(q) ||
      safeText(r.shift).toLowerCase().includes(q)
    )
  );
}

function searchFeed() {
  const q = $("feedSearch").value.toLowerCase();
  renderFeed(
    feedCache.filter(r =>
      safeText(r.date).toLowerCase().includes(q) ||
      safeText(r.feed_type).toLowerCase().includes(q)
    )
  );
}

/* ======================
   AUTHOR DETAILS (USER VIEW)
====================== */
function loadAuthorUsers() {
  const aid = localStorage.getItem("author_id");
  if (!aid) {
    console.error("No author_id in localStorage");
    return;
  }
  if (!$("userTable")) return;

  fetch(`${API}/get_users_by_author/${aid}`)
    .then(res => res.json())
    .then(data => {
      console.log("Author users:", data);

      if (!$("userTable")) return;
      $("userTable").innerHTML = data.length
        ? data.map(u => `
          <tr>
            <td>${safeText(u.user_id)}</td>
            <td>
              <span style="display:inline-flex; align-items:center; justify-content:center; width:40px; height:40px; border-radius:4px; vertical-align:middle; border:1px dashed var(--border); font-family:monospace; font-size:0.65rem; font-weight:700; color:#1e40af;" title="Member ID">${safeText(u.user_id)}</span>
            </td>
            <td>${safeText(u.login_id)}</td>
            <td>${safeText(u.user_name)}</td>
            <td>${safeText(u.phone)}</td>
            <td>${safeText(u.password)}</td>
            <td>${safeText(u.aadhar_no)}</td>
            <td>${safeText(u.bank_account_no)}</td>
            <td>${safeText(u.ifsc_code)}</td>
            <td>${safeText(u.bank_name)}</td>
            <td>${safeText(u.rfid_tag || "—")}</td>
            <td>
              <div style="display:flex; gap:6px;">
                <button type="button" class="btn-outline" style="padding:4px 8px; font-size:0.75rem;" onclick="openEditUserModal('${u.user_id}', '${escapeHtml(u.user_name)}', '${u.phone}', '${escapeHtml(u.password)}', '${u.aadhar_no || ''}', '${u.bank_account_no || ''}', '${u.ifsc_code || ''}', '${u.bank_name || ''}', '${u.rfid_tag || ''}')">
                  <i class="fa-solid fa-pen"></i> Edit
                </button>
                <button type="button" class="btn-outline" style="padding:4px 8px; font-size:0.75rem; border-color:#8b5cf6; color:#8b5cf6;" onclick="printQrCard('${u.user_id}', '${escapeHtml(u.user_name)}')">
                  <i class="fa-solid fa-qrcode"></i> Card
                </button>
              </div>
            </td>
          </tr>
        `).join("")
        : "<tr><td colspan='11'>No users found</td></tr>";
    })
    .catch(err => {
      console.error("User load error:", err);
      if ($("userTable")) {
        $("userTable").innerHTML =
          "<tr><td colspan='9'>Error loading users</td></tr>";
      }
    });
}

/* ======================
   SEARCH USERS TABLE (AUTHOR)
====================== */
function filterUsersTable() {
  if (!$("userTable")) return;
  const q = ($("userSearchBox") ? $("userSearchBox").value : "").toLowerCase();
  const rows = document.querySelectorAll("#userTable tr");
  rows.forEach(row => {
    const text = row.innerText.toLowerCase();
    row.style.display = text.includes(q) ? "" : "none";
  });
}


/* ======================
   PAGE INIT
====================== */
document.addEventListener("DOMContentLoaded", () => {
  if ($("milkTable")) {
    showMilk();
  }
  if ($("reportUserId")) {
    $("reportUserId").value = localStorage.getItem("user_id") || "";
  }
  if (window.location.href.includes("author.html")) {
    loadRateChart('Cow');
    loadRateChart('Buffalo');
    toggleAmcuFieldEditability();
  }
});


/* ======================
   EXCEL UPLOAD (AUTO REFRESH)
====================== */
function uploadMilkExcel() {
  const f = document.getElementById("excelFile").files[0];
  if (!f) return alert("Select Milk Excel file");

  const fd = new FormData();
  fd.append("file", f);
  fd.append("author_id", localStorage.getItem("author_id"));

  fetch(`${API}/upload_excel`, { method: "POST", body: fd })
    .then(res => res.json())
    .then(d => alert(d.message))
    .catch(() => alert("Milk upload failed"));
}


function uploadFeedExcel() {
  const fileInput = document.getElementById("feedExcelFile");
  const file = fileInput.files[0];

  if (!file) {
    alert("Please select Feed Excel file");
    return;
  }

  const authorId = localStorage.getItem("author_id");
  if (!authorId) {
    alert("Author not logged in");
    return;
  }

  const formData = new FormData();
  formData.append("file", file);
  formData.append("author_id", authorId);

  fetch(`${API}/upload_feed_excel`, {
    method: "POST",
    body: formData
  })
    .then(res => res.json())
    .then(data => {
      alert(data.message);
      fileInput.value = "";
    })
    .catch(() => alert("Feed upload failed"));
}



/* ======================
   AMCU DIRECT ENTRY (AUTHOR)
====================== */
// Store rate charts locally for quick lookup during calculation
let rateChartCacheCow = [];
let rateChartCacheBuffalo = [];
let activeRateChartTab = 'Cow'; // Tracks which tab is currently selected in Rate Configuration

function fetchAmcuUserName() {
  const uid = $("amcuUserId").value.trim();
  if (!uid) {
    $("amcuUserName").value = "";
    return;
  }
  const authorId = localStorage.getItem("author_id") || "";
  fetch(`${API}/get_user_profile/${uid}?author_id=${authorId}`)
    .then(res => res.json())
    .then(u => {
      $("amcuUserName").value = u.user_name || "Not Found";
    })
    .catch(() => {
      $("amcuUserName").value = "Error";
    });
}

function calculateAmcuPrice() {
  const qty = parseFloat($("amcuQuantity").value) || 0;
  const fat = parseFloat($("amcuFat").value) || 0;

  const clrElem = $("amcuClr");
  const clrText = clrElem ? clrElem.value.trim() : "";
  const clr = parseFloat(clrText);

  let snf = parseFloat($("amcuSnf").value) || 0;

  // Auto calculate SNF if CLR is present
  if (clrText !== "" && !isNaN(clr) && fat > 0) {
    // Formula: SNF = (CLR / 4) + (0.2 * FAT) + 0.36
    let calculatedSnf = (clr / 4) + (0.2 * fat) + 0.36;
    // Round to 1 decimal place to match typical Indian dairy formats
    calculatedSnf = Math.round(calculatedSnf * 10) / 10;

    // Auto update the SNF input if it's different
    if ($("amcuSnf").value != calculatedSnf) {
      $("amcuSnf").value = calculatedSnf;
    }
    snf = calculatedSnf;
  }

  // Calculate Rate dynamically using the correct Rate Chart (Cow vs. Buffalo)
  let rate = 0;
  const milkType = $("amcuMilkType") ? $("amcuMilkType").value : "Cow";
  const rateChartCache = (milkType === "Buffalo") ? rateChartCacheBuffalo : rateChartCacheCow;

  if (fat > 0 && snf > 0) {
    let ts = fat + snf; // Total Solids formula
    // Fix any JS floating point precision issues
    ts = Math.round(ts * 100) / 100;
    console.log("Calculated TS:", ts, "for Milk Type:", milkType);

    if (rateChartCache.length > 0) {
      // Find matching row in rate chart
      let matchingRow = null;
      for (const row of rateChartCache) {
        // Handle floating point weirdness by parsing everything to float and rounding
        const t1 = parseFloat(row.ts1);
        const t2 = parseFloat(row.ts2);

        if (ts >= t1 && ts <= t2) {
          matchingRow = row;
          break; // Found the appropriate tier
        }
      }

      console.log("Matching Rate Row:", matchingRow);

      if (matchingRow) {
        let baseRate = (ts * parseFloat(matchingRow.kgfat)) / 100;
        rate = baseRate + (parseFloat(matchingRow.rate_inc) || 0); // Applying any increment specified
      } else {
        console.warn("TS value out of bounds of current Rate Chart:", ts);
      }
    } else {
      console.log("No rate chart cache found, using fallback formula.");
      // Old static Simple formula for fallback if no rate chart is uploaded yet
      rate = (fat * 1.5) + (snf * 0.5);
    }
  }

  console.log("Final Rate:", rate);
  const total = qty * rate;

  $("amcuRate").value = rate.toFixed(2);
  $("amcuTotal").value = total.toFixed(2);
}

function clearAmcuForm() {
  $("amcuUserId").value = "";
  $("amcuUserName").value = "";
  if ($("amcuMilkCenter")) $("amcuMilkCenter").value = localStorage.getItem("milk_center_name") || "Milk Centre";
  $("amcuQuantity").value = "";
  if ($("amcuClr")) $("amcuClr").value = "";
  $("amcuFat").value = "";
  $("amcuSnf").value = "";
  if ($("amcuUrea")) $("amcuUrea").value = "Negative";
  if ($("amcuStarch")) $("amcuStarch").value = "Negative";
  if ($("amcuDetergent")) $("amcuDetergent").value = "Negative";
  if ($("amcuWater")) $("amcuWater").value = "0.0";
  if ($("amcuPercent")) $("amcuPercent").value = "0";
  $("amcuRate").value = "0.00";
  $("amcuTotal").value = "0.00";
}

function saveAmcuRecord() {
  const author_id = localStorage.getItem("author_id");
  const date = $("amcuDate").value;
  const user_id = $("amcuUserId").value.trim();
  const shift = $("amcuShift").value;

  const clrElem = $("amcuClr");
  const clr = clrElem ? parseFloat(clrElem.value) : null;

  const quantity = parseFloat($("amcuQuantity").value);
  const fat = parseFloat($("amcuFat").value);
  const snf = parseFloat($("amcuSnf").value);
  const per_litre = parseFloat($("amcuRate").value);
  const total_amount = parseFloat($("amcuTotal").value);
  const milk_type = $("amcuMilkType") ? $("amcuMilkType").value : "Cow";

  const urea = $("amcuUrea") ? $("amcuUrea").value : "Negative";
  const starch = $("amcuStarch") ? $("amcuStarch").value : "Negative";
  const detergent = $("amcuDetergent") ? $("amcuDetergent").value : "Negative";
  const water = $("amcuWater") ? parseFloat($("amcuWater").value) || 0.0 : 0.0;

  if (!author_id || !user_id || !quantity || !date) {
    alert("Please fill Date, User ID, and Quantity.");
    return;
  }

  const payload = {
    author_id,
    date,
    user_id,
    shift,
    milk_type,
    quantity,
    clr: clr || null,
    fat: fat || null,
    snf: snf || null,
    per_litre,
    total_amount,
    adulteration_urea: urea,
    adulteration_starch: starch,
    adulteration_detergent: detergent,
    adulteration_water: water
  };

  fetch(`${API}/amcu_upload`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  })
    .then(res => res.json())
    .then(d => {
      if (d.success) {
        alert(d.message);

        // Fetch and reload the history table from the database
        loadRecentAmcu();

        // Optional: Trigger a print receipt function here
        clearAmcuForm();
      } else {
        alert(d.message || "Failed to save AMCU record.");
      }
    })
    .catch(() => alert("Error saving AMCU record."));
}

function loadRecentAmcu() {
  const authorId = localStorage.getItem("author_id");
  if (!authorId) return;

  fetch(`${API}/get_recent_amcu/${authorId}`)
    .then(res => res.json())
    .then(res => {
      const tbody = $("amcuHistoryTable");
      if (!tbody) return;

      if (res.success && res.data.length > 0) {
        let tNos = 0, tQty = 0, tAmt = 0;
        let tFat = 0, tClr = 0, tSnf = 0;

        tbody.innerHTML = res.data.map((r, i) => {
          tNos++;
          tQty += parseFloat(r.quantity) || 0;
          tAmt += parseFloat(r.total_amount) || 0;
          tFat += parseFloat(r.fat) || 0;
          tClr += parseFloat(r.clr) || 0;
          tSnf += parseFloat(r.snf) || 0;
          
          let details = [];
          if (r.adulteration_urea === "Positive") details.push("Urea");
          if (r.adulteration_starch === "Positive") details.push("Starch");
          if (r.adulteration_detergent === "Positive") details.push("Detergent");
          if ((parseFloat(r.adulteration_water) || 0) > 0) details.push(`Water: ${r.adulteration_water}%`);
          
          let qualBadge = "";
          if (details.length > 0) {
            qualBadge = `<br/><span style="color:#ef4444; font-size:0.75rem; font-weight:600;"><i class="fa-solid fa-triangle-exclamation"></i> Adulterated: ${details.join(", ")}</span>`;
          } else {
            qualBadge = `<br/><span style="color:#10b981; font-size:0.7rem; font-weight:500;"><i class="fa-solid fa-circle-check"></i> Pure</span>`;
          }

          let payColor = "#6b7280";
          let payBg = "#f3f4f6";
          const status = (r.payment_status || "Pending").trim();
          if (status === "Paid") {
            payColor = "#15803d";
            payBg = "#dcfce7";
          } else if (status === "Processing") {
            payColor = "#b45309";
            payBg = "#fef3c7";
          }
          const payBadge = `<br/><span class="badge" style="background:${payBg}; color:${payColor}; font-weight:600; font-size:0.7rem; padding: 2px 6px; border-radius: 4px; display:inline-block; margin-top:4px;">${status.toUpperCase()}</span>`;

          return `
          <tr>
            <td>${i + 1}</td>
            <td>${r.user_id}</td>
            <td>${r.user_name}${qualBadge}</td>
            <td>A</td>
            <td>${r.milk_type || "Cow"}</td>
            <td>${parseFloat(r.quantity).toFixed(2)}</td>
            <td>${r.fat || "-"}</td>
            <td>${r.clr || "-"}</td>
            <td>${r.snf || "-"}</td>
            <td>0</td>
            <td>${parseFloat(r.per_litre).toFixed(2) || "-"}</td>
            <td>${parseFloat(r.total_amount).toFixed(2) || "-"}${payBadge}</td>
            <td>
              <div style="display:flex; gap:6px;">
                <button type="button" class="btn-outline" style="padding: 4px 8px; font-size: 0.75rem; border-color:var(--primary); color:var(--primary);" onclick="openEditMilkModal(${r.id}, '${r.user_id}', '${r.user_name.replace(/'/g, "\\'")}', '${r.milk_type || "Cow"}', ${r.quantity}, ${r.clr || 0}, ${r.fat || 0}, ${r.snf || 0}, ${r.per_litre || 0}, ${r.total_amount || 0}, '${r.adulteration_urea || "Negative"}', '${r.adulteration_starch || "Negative"}', '${r.adulteration_detergent || "Negative"}', ${r.adulteration_water || 0.0}, '${status}', '${(r.payment_utr || "").replace(/'/g, "\\'")}')">
                  <i class="fa-solid fa-pen-to-square"></i> Edit
                </button>
                <button type="button" class="btn-outline" style="padding: 4px 8px; font-size: 0.75rem; border-color:#10b981; color:#10b981;" onclick="downloadReceipt(${r.id})">
                  <i class="fa-solid fa-print"></i> Print
                </button>
              </div>
            </td>
          </tr>
        `}).join("");
        
        // Update footer totals
        const fnos = document.getElementById("footNos"); if(fnos) fnos.innerText = tNos;
        const fqty = document.getElementById("footQty"); if(fqty) fqty.innerText = tQty.toFixed(1);
        const famt = document.getElementById("footAmount"); if(famt) famt.innerText = tAmt.toFixed(2);
        
        const fafat = document.getElementById("footAvgFat"); if(fafat) fafat.innerText = (tNos ? (tFat/tNos) : 0).toFixed(2);
        const faclr = document.getElementById("footAvgClr"); if(faclr) faclr.innerText = (tNos ? (tClr/tNos) : 0).toFixed(2);
        const fasnf = document.getElementById("footAvgSnf"); if(fasnf) fasnf.innerText = (tNos ? (tSnf/tNos) : 0).toFixed(2);

      } else {
        tbody.innerHTML = "<tr><td colspan='13'>No AMCU entries for today.</td></tr>";
      }
    })
    .catch(err => console.error("Failed to load recent AMCU:", err));
}

/* ======================
   FEED DIRECT ENTRY (AUTHOR)
====================== */
function fetchFeedUserName() {
  const uid = $("feedUserId").value.trim();
  if (!uid) {
    $("feedUserName").value = "";
    return;
  }
  const authorId = localStorage.getItem("author_id") || "";
  fetch(`${API}/get_user_profile/${uid}?author_id=${authorId}`)
    .then(res => res.json())
    .then(u => {
      $("feedUserName").value = u.user_name || "Not Found";
    })
    .catch(() => {
      $("feedUserName").value = "Error";
    });
}

function clearFeedForm() {
  $("feedUserId").value = "";
  $("feedUserName").value = "";
  $("feedQuantity").value = "";
  $("feedAmount").value = "";
}

function saveFeedRecord() {
  const author_id = localStorage.getItem("author_id");
  const date = $("feedDate").value;
  const feed_type = $("feedType").value.trim();
  const user_id = $("feedUserId").value.trim();
  const quantity = parseFloat($("feedQuantity").value);
  const amount = parseFloat($("feedAmount").value);

  if (!author_id || !user_id || !quantity || !date || !amount || !feed_type) {
    alert("Please fill all details (Date, User, Type, Quantity, Amount).");
    return;
  }

  const payload = {
    author_id,
    date,
    feed_type,
    user_id,
    quantity,
    amount
  };

  fetch(`${API}/feed_manual_upload`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  })
    .then(res => res.json())
    .then(d => {
      if (d.success) {
        alert(d.message);
        const t = $("feedHistoryTable");
        const r = d.data;
        if (t) {
          const newRow = `
            <tr>
              <td>${r.time}</td>
              <td>${r.user_id}</td>
              <td>${r.user_name}</td>
              <td>${r.feed_type}</td>
              <td>${r.quantity}</td>
              <td>${r.amount}</td>
              <td>
                <button type="button" class="btn-outline" style="padding: 4px 8px; font-size: 0.75rem;" onclick="downloadGstInvoice(${r.id})">
                  <i class="fa-solid fa-file-pdf"></i> GST Invoice
                </button>
              </td>
            </tr>
          `;
          t.insertAdjacentHTML('afterbegin', newRow);
        }

        clearFeedForm();
      } else {
        alert(d.message || "Failed to save Feed record.");
      }
    })
    .catch(() => alert("Error saving Feed record."));
}

/* ======================
   SIDEBAR TOGGLE
====================== */
function toggleSidebar() {
  const sidebar = document.querySelector('.sidebar');
  const overlay = document.querySelector('.sidebar-overlay');

  if (sidebar) sidebar.classList.toggle('open');
  if (overlay) overlay.classList.toggle('open');
}

function closeSidebarOnMobile() {
  // Now unconditionally closes the sidebar, hiding options
  const sidebar = document.querySelector('.sidebar');
  const overlay = document.querySelector('.sidebar-overlay');

  if (sidebar) sidebar.classList.remove('open');
  if (overlay) overlay.classList.remove('open');
}
/* ======================
   AUTHOR DASHBOARD SECTION SWITCH
====================== */
function showSettingsTab(tabId) {
  document.querySelectorAll(".settings-tab").forEach(tab => {
    tab.style.display = "none";
  });
  const el = document.getElementById(tabId);
  if (el) el.style.display = "block";

  if (tabId === "feedSettings") {
    loadFeedTypes();
  }
}

function showSection(id) {
  // hide all sections
  document.querySelectorAll(".section").forEach(sec => {
    sec.style.display = "none";
  });

  // show selected section
  const el = document.getElementById(id);
  if (el) {
    el.style.display = "block";
  }

  // default to profile tab if entering settings
  if (id === "authorSettings") {
    showSettingsTab("profileSettings");
  }

  // close sidebar on mobile if open
  closeSidebarOnMobile();

  // auto-load data
  if (id === "amcu") {
    // Only set date and shift if they're currently empty
    const dInput = $("amcuDate");
    const sInput = $("amcuShift");
    if (dInput && !dInput.value) {
      dInput.value = new Date().toISOString().split("T")[0];
    }
    if (sInput && !sInput.value) {
      const isMorning = new Date().getHours() < 12;
      sInput.value = isMorning ? "AM" : "PM";
    }
    const mcInput = $("amcuMilkCenter");
    if (mcInput) {
      mcInput.value = localStorage.getItem("milk_center_name") || "Milk Centre";
    }
    // Make sure rate chart is loaded for AMCU calculations
    loadRateChart();
    // Load today's history
    loadRecentAmcu();
  }
  if (id === "feed") {
    const fdInput = $("feedDate");
    if (fdInput && !fdInput.value) {
      fdInput.value = new Date().toISOString().split("T")[0];
    }
    loadFeedTypesDropdown();
  }

  if (id === "rate") {
    loadRateChart();
  }

  // reset report tables when switching tabs
  if ($("authorMilkReportContainer")) $("authorMilkReportContainer").style.display = "none";
  if ($("authorFeedReportContainer")) $("authorFeedReportContainer").style.display = "none";
}

/* ======================
   RATE CHART MANUAL ENTRY & FETCH
====================== */
function loadRateChart(milkType = 'Cow') {
  const authorId = localStorage.getItem("author_id");
  if (!authorId) return;

  fetch(`${API}/get_rate_chart/${authorId}?milk_type=${milkType}`)
    .then(res => res.json())
    .then(res => {
      if (res.success && res.data.length > 0) {
        if (milkType === 'Cow') rateChartCacheCow = res.data;
        else rateChartCacheBuffalo = res.data;
      } else {
        if (milkType === 'Cow') rateChartCacheCow = [];
        else rateChartCacheBuffalo = [];
      }

      // Populate UI if loading active tab
      if (milkType === activeRateChartTab) {
        const tbody = document.getElementById("rateChartTbody");
        if (!tbody) return;
        tbody.innerHTML = "";
        const data = (milkType === 'Cow') ? rateChartCacheCow : rateChartCacheBuffalo;
        if (data.length > 0) {
          data.forEach(r => {
            tbody.insertAdjacentHTML('beforeend', createRateRow(r.ts1, r.ts2, r.kgfat, r.rate_inc));
          });
        } else {
          addRateChartRow();
        }
      }
    })
    .catch(err => {
      console.error("Failed to load rate chart:", err);
    });
}

function switchRateChartTab(milkType) {
  activeRateChartTab = milkType;
  
  const btnCow = document.getElementById("btnRateCow");
  const btnBuff = document.getElementById("btnRateBuffalo");
  
  if (milkType === 'Cow') {
    btnCow.style.background = "var(--accent)";
    btnCow.style.color = "var(--dark)";
    btnBuff.style.background = "#e2e8f0";
    btnBuff.style.color = "#475569";
  } else {
    btnBuff.style.background = "var(--accent)";
    btnBuff.style.color = "var(--dark)";
    btnCow.style.background = "#e2e8f0";
    btnCow.style.color = "#475569";
  }
  
  loadRateChart(milkType);
}

function createRateRow(ts1 = "", ts2 = "", kgfat = "", rate_inc = "0") {
  return `
    <tr>
      <td><input type="number" step="0.01" class="rc-ts1" value="${ts1}" style="width: 100%;"></td>
      <td><input type="number" step="0.01" class="rc-ts2" value="${ts2}" style="width: 100%;"></td>
      <td><input type="number" step="0.01" class="rc-kgfat" value="${kgfat}" style="width: 100%;"></td>
      <td><input type="number" step="0.01" class="rc-inc" value="${rate_inc}" style="width: 100%;"></td>
      <td style="text-align: center;">
        <button type="button" onclick="this.closest('tr').remove()" style="background: transparent; color: #ef4444; border: none; font-size: 1.2rem; padding: 0;">✖</button>
      </td>
    </tr>
  `;
}

function addRateChartRow() {
  const tbody = document.getElementById("rateChartTbody");
  if (tbody) {
    tbody.insertAdjacentHTML('beforeend', createRateRow());
  }
}

function saveManualRateChart() {
  const authorId = localStorage.getItem("author_id");
  if (!authorId) {
    alert("Author not logged in.");
    return;
  }

  const rows = document.querySelectorAll("#rateChartTbody tr");
  const chartData = [];

  for (let tr of rows) {
    const ts1 = parseFloat(tr.querySelector(".rc-ts1").value);
    const ts2 = parseFloat(tr.querySelector(".rc-ts2").value);
    const kgfat = parseFloat(tr.querySelector(".rc-kgfat").value);
    const inc = parseFloat(tr.querySelector(".rc-inc").value) || 0;

    if (!isNaN(ts1) && !isNaN(ts2) && !isNaN(kgfat)) {
      chartData.push({ ts1, ts2, kgfat, rate_inc: inc });
    }
  }

  if (chartData.length === 0) {
    alert("Please enter at least one valid row (TS1, TS2, KGFAT must be filled).");
    return;
  }

  fetch(`${API}/save_manual_rate_chart`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      author_id: authorId,
      milk_type: activeRateChartTab,
      chart: chartData
    })
  })
    .then(res => res.json())
    .then(data => {
      alert(data.message);
      if (data.success) {
        loadRateChart(activeRateChartTab); // Refresh cache and UI
      }
    })
    .catch(() => alert("Failed to save Rate Chart."));
}
/* ======================
   AUTHOR DETAILS (USER PROFILE)
====================== */
function loadAuthorDetails() {
  const uid = localStorage.getItem("user_id");
  if (!uid) return;

  fetch(`${API}/get_author_for_user/${uid}?author_id=${localStorage.getItem("author_id") || ""}`)
    .then(res => res.json())
    .then(res => {
      if (!res.success) return;

      const a = res.data;
      document.getElementById("a_name").innerText = a.author_name || "";
      document.getElementById("a_email").innerText = a.email || "";
      document.getElementById("a_phone").innerText = a.phone || "";

      document.getElementById("a_email_link").href =
        a.email ? `mailto:${a.email}` : "#";

      document.getElementById("a_phone_link").href =
        a.phone ? `tel:${a.phone}` : "#";
    })
    .catch(err => console.error("Author details error:", err));
}


/* ======================
   SEND UPDATE REQUEST (USER)
====================== */
function sendUpdateRequest() {
  const field = document.getElementById("updateField").value;
  const value = document.getElementById("newValue").value.trim();
  const uid = localStorage.getItem("user_id");

  if (!value) {
    alert("Enter a new value");
    return;
  }

  fetch(`${API}/request_update`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      user_id: uid,
      author_id: localStorage.getItem("author_id") || "",
      field: field,
      value: value
    })
  })
    .then(res => res.json())
    .then(d => alert(d.message))
    .catch(() => alert("Request failed"));
}
/* ======================
   LOAD UPDATE REQUESTS (AUTHOR)
====================== */
function loadUpdateRequests() {
  const authorId = localStorage.getItem("author_id");
  if (!authorId) {
    console.error("No author_id in localStorage");
    return;
  }

  fetch(`${API}/get_update_requests/${authorId}`)
    .then(res => res.json())
    .then(res => {
      console.log("Update requests:", res);

      const data = res.success ? res.data : [];

      document.getElementById("requestTable").innerHTML = data.length
        ? data.map(r => `
          <tr>
            <td>${r.user_id}</td>
            <td>${r.field_name}</td>
            <td>${r.new_value}</td>
            <td>
              <button onclick="approveRequest(${r.id})">Approve</button>
              <button onclick="rejectRequest(${r.id})">Reject</button>
            </td>
          </tr>
        `).join("")
        : "<tr><td colspan='4'>No requests</td></tr>";
    })
    .catch(err => {
      console.error("Load requests error:", err);
      document.getElementById("requestTable").innerHTML =
        "<tr><td colspan='4'>Error loading requests</td></tr>";
    });
}
/* ======================
   APPROVE / REJECT REQUEST (AUTHOR)
====================== */
function approveRequest(id) {
  fetch(`${API}/approve_request`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ request_id: id })
  })
    .then(res => res.json())
    .then(d => {
      if (!d.success) alert(d.message || "Approve failed");
      loadUpdateRequests(); // refresh table
    })
    .catch(() => alert("Approve failed"));
}

function rejectRequest(id) {
  fetch(`${API}/reject_request`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ request_id: id })
  })
    .then(res => res.json())
    .then(d => {
      if (!d.success) alert(d.message || "Reject failed");
      loadUpdateRequests(); // refresh table
    })
    .catch(() => alert("Reject failed"));
}
function formatDate(d) {
  if (!d) return "";
  return new Date(d).toISOString().split("T")[0];
}
/* ======================
   ADD USER (AUTHOR)
====================== */
function addUser() {
  const author_id = localStorage.getItem("author_id");
  const user_id = document.getElementById("uid").value.trim();
  const name = document.getElementById("uname").value.trim();
  const phone = document.getElementById("userPhone").value.trim();
  const password = document.getElementById("pwd").value;
  const aadhar_no = document.getElementById("userAadhar") ? document.getElementById("userAadhar").value.trim() : "";
  const bank_account_no = document.getElementById("userBankAccount") ? document.getElementById("userBankAccount").value.trim() : "";
  const ifsc_code = document.getElementById("userIfsc") ? document.getElementById("userIfsc").value.trim().toUpperCase() : "";
  const bank_name = document.getElementById("userBankName") ? document.getElementById("userBankName").value.trim() : "";
  const rfid_tag = document.getElementById("userRfid") ? document.getElementById("userRfid").value.trim() : "";

  if (!author_id || !user_id || !name || !phone || !password) {
    alert("Please fill all required fields");
    return;
  }

  fetch(`${API}/add_user`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      author_id, user_id, name, phone, password,
      aadhar_no, bank_account_no, ifsc_code, bank_name, rfid_tag
    })
  })
    .then(res => res.json())
    .then(d => {
      alert(d.message);
      if (d.success) {
        // clear form
        document.getElementById("uid").value = "";
        document.getElementById("uname").value = "";
        document.getElementById("userPhone").value = "";
        document.getElementById("pwd").value = "";
        if (document.getElementById("userAadhar"))      document.getElementById("userAadhar").value = "";
        if (document.getElementById("userBankAccount")) document.getElementById("userBankAccount").value = "";
        if (document.getElementById("userIfsc"))        document.getElementById("userIfsc").value = "";
        if (document.getElementById("userBankName"))    document.getElementById("userBankName").value = "";
        if (document.getElementById("userRfid"))        document.getElementById("userRfid").value = "";

        // reload the users list dynamically
        loadAuthorUsers();
      }
    })
    .catch(() => alert("Add user failed"));
}
/* ======================
   AUTHOR SIGNUP
====================== */
function authorSignup() {
  const author_name = document.getElementById("author_name").value.trim();
  const milk_center_name = document.getElementById("milk_center_name").value.trim();
  const email = document.getElementById("email").value.trim();
  const phone = document.getElementById("phone").value.trim();
  const password = document.getElementById("password").value;

  if (!author_name || !milk_center_name || !email || !phone || !password) {
    alert("Please fill all fields");
    return;
  }

  fetch(`${API}/author_signup`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      author_name: author_name,
      milk_center_name: milk_center_name,
      email: email,
      phone: phone,
      password: password
    })
  })
    .then(res => res.json())
    .then(data => {
      alert(data.message);
      if (data.success) {
        window.location.href = "index.html";
      }
    })
    .catch(() => alert("Author signup failed"));
}


function downloadMilkTemplate() {
  window.location.href = `${API}/download_milk_template`;
}

function downloadFeedTemplate() {
  window.location.href = `${API}/download_feed_template`;
}


function loadMilkReport() {
  const fromDate = document.getElementById("fromDate").value;
  const toDate = document.getElementById("toDate").value;
  const userId = document.getElementById("reportUserId").value.trim();

  if (!fromDate || !toDate) {
    alert("Select From and To dates");
    return;
  }

  // request weekly aggregation
  let url = `${API}/milk_report?from_date=${fromDate}&to_date=${toDate}&group=weekly`;

  if (userId) {
    url += `&user_id=${userId}`;
  }
  const authorId = localStorage.getItem("author_id") || "";
  if (authorId) {
    url += `&author_id=${authorId}`;
  }

  const milkContainer = document.getElementById("authorMilkReportContainer");
  const feedContainer = document.getElementById("authorFeedReportContainer");
  if (milkContainer) milkContainer.style.display = "block";
  if (feedContainer) feedContainer.style.display = "none";

  fetch(url)
    .then(res => res.json())
    .then(res => {
      if (!res.success) {
        alert("No data found");
        return;
      }

      const data = res.data || [];
      const table = document.getElementById("milkReportTable");

      if (!data.length) {
        table.innerHTML = "<tr><td colspan='5'>No records</td></tr>";
        document.getElementById("grandQty").innerText = "0";
        document.getElementById("grandAmt").innerText = "0";
        return;
      }

      table.innerHTML = data.map(r => `
        <tr>
          <td>${r.user_id}</td>
          <td>${r.user_name}</td>
          <td>${r.week_start ? new Date(r.week_start).toDateString() : ''}</td>
          <td>${r.total_quantity}</td>
          <td>${r.total_amount}</td>
        </tr>
      `).join("");

      document.getElementById("grandQty").innerText = res.grand_total_quantity || 0;
      document.getElementById("grandAmt").innerText = res.grand_total_amount || 0;
    })
    .catch(() => alert("Report loading failed"));
}


function loadFeedReport() {
  const fromDate = document.getElementById("fromDate").value;
  const toDate = document.getElementById("toDate").value;
  const userId = document.getElementById("reportUserId").value.trim();

  if (!fromDate || !toDate) {
    alert("Select From and To dates");
    return;
  }

  let url = `${API}/feed_report?from_date=${fromDate}&to_date=${toDate}`;

  if (userId) {
    url += `&user_id=${userId}`;
  }
  const authorId = localStorage.getItem("author_id") || "";
  if (authorId) {
    url += `&author_id=${authorId}`;
  }

  const milkContainer = document.getElementById("authorMilkReportContainer");
  const feedContainer = document.getElementById("authorFeedReportContainer");
  if (milkContainer) milkContainer.style.display = "none";
  if (feedContainer) feedContainer.style.display = "block";

  fetch(url)
    .then(res => res.json())
    .then(res => {
      if (!res.success) {
        alert("No data found");
        return;
      }

      const data = res.data;
      const table = document.getElementById("feedReportTable");

      if (!data.length) {
        table.innerHTML = "<tr><td colspan='5'>No records</td></tr>";
        document.getElementById("feedGrandQty").innerText = "0";
        document.getElementById("feedGrandAmt").innerText = "0";
        return;
      }

      table.innerHTML = data.map(r => `
        <tr>
          <td>${r.user_id}</td>
          <td>${r.user_name}</td>
          <td>${new Date(r.date).toDateString()}</td>
          <td>${r.total_quantity}</td>
          <td>${r.total_amount}</td>
        </tr>
      `).join("");

      document.getElementById("feedGrandQty").innerText =
        res.grand_total_quantity;

      document.getElementById("feedGrandAmt").innerText =
        res.grand_total_amount;
    })
    .catch(() => alert("Report loading failed"));
}


function loadPaymentReport() {
  const fromDate = document.getElementById("payFromDate").value;
  const toDate = document.getElementById("payToDate").value;
  const userId = document.getElementById("payUserId").value.trim();

  if (!fromDate || !toDate || !userId) {
    alert("All fields required");
    return;
  }

  const authorId = localStorage.getItem("author_id") || "";
  fetch(`${API}/payment_report?from_date=${fromDate}&to_date=${toDate}&user_id=${userId}&author_id=${authorId}`)
    .then(res => res.json())
    .then(res => {
      if (!res.success) {
        alert(res.message);
        return;
      }

      document.getElementById("milkTotal").innerText = res.milk_total;
      document.getElementById("feedTotal").innerText = res.feed_total;
      document.getElementById("finalAmount").innerText = res.payment_amount;
    })
    .catch(() => alert("Payment loading failed"));
}

function showUserSection(id) {
  document.querySelectorAll(".section").forEach(sec => {
    sec.classList.remove("active");
  });

  const targetEl = document.getElementById(id);
  if (targetEl) {
    targetEl.classList.add("active");
  }

  closeSidebarOnMobile();

  if (id === "milkSection") loadMilkRecords();
  if (id === "feedSection") loadFeedDetails();
  if (id === "userDisputesSection") loadUserDisputes();
  if (id === "passbookSection" && typeof loadFarmerPassbook === "function") loadFarmerPassbook();
  if (id === "aiInsightsSection" && typeof loadFarmerInsights === "function") loadFarmerInsights();
  if (id === "userRateSection") {
    loadUserRateChart('Cow');
    loadPeerMetrics();
  }

  const uid = localStorage.getItem("user_id");

  if (id === "homeSection") {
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
      });

    // Fetch Assigned Author
    fetch(`${API}/get_author_for_user/${uid}`)
      .then(res => res.json())
      .then(res => {
        if (res.success) {
          const a = res.data;
          $("home_a_name").innerText = safeText(a.author_name);
          $("home_a_email").innerText = safeText(a.email);
          $("home_a_phone").innerText = safeText(a.phone);
          $("home_a_email_link").href = "mailto:" + a.email;
          $("home_a_phone_link").href = "tel:" + a.phone;
        }
      });
  }

  if (id === "userSettings") {
    fetch(`${API}/get_user_profile/${uid}`)
      .then(res => res.json())
      .then(u => {
        if (u.user_id)   $("p_user_id").innerText   = safeText(u.user_id);
        if (u.user_name) $("p_user_name").innerText = safeText(u.user_name);
        if (u.phone)     $("p_phone").innerText      = safeText(u.phone);
        if ($("p_aadhar"))       $("p_aadhar").innerText       = safeText(u.aadhar_no);
        if ($("p_bank_account")) $("p_bank_account").innerText = safeText(u.bank_account_no);
        if ($("p_ifsc"))         $("p_ifsc").innerText         = safeText(u.ifsc_code);
        if ($("p_bank_name"))    $("p_bank_name").innerText    = safeText(u.bank_name);
        if (u.profile_photo) {
          document.getElementById("u_profile_img").src = `${API}/static/uploads/profiles/${u.profile_photo}?v=${new Date().getTime()}`;
        }
      });
    loadAuthorDetails();
  }

  // reset report tables when switching tabs
  if ($("userMilkReportContainer")) $("userMilkReportContainer").style.display = "none";
  if ($("userFeedReportContainer")) $("userFeedReportContainer").style.display = "none";
}

document.addEventListener("DOMContentLoaded", () => {
  showUserSection("milkSection");
});

function loadWeeklyReport() {
  const fromDate = document.getElementById("fromDate").value;
  const toDate = document.getElementById("toDate").value;
  const userId = localStorage.getItem("user_id");

  if (!fromDate || !toDate) {
    alert("Please select both dates");
    return;
  }

  const milkCont = document.getElementById("userMilkReportContainer");
  const feedCont = document.getElementById("userFeedReportContainer");
  if (milkCont) milkCont.style.display = "block";
  if (feedCont) feedCont.style.display = "none";

  fetch(`${API}/weekly_report`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      user_id: userId,
      author_id: localStorage.getItem("author_id") || "",
      from_date: fromDate,
      to_date: toDate
    })
  })
    .then(res => res.json())
    .then(data => {

      const table = document.getElementById("weeklyTable");
      table.innerHTML = "";

      let totalMilk = 0;
      let totalAmount = 0;

      if (!data || data.length === 0) {
        table.innerHTML = `<tr><td colspan="3">No records</td></tr>`;
        document.getElementById("totalMilk").innerText = "0";
        document.getElementById("totalAmount").innerText = "0";
        return;
      }

      data.forEach(r => {
        totalMilk += Number(r.quantity);
        totalAmount += Number(r.total_amount);

        table.innerHTML += `
        <tr>
          <td>${new Date(r.date).toDateString()}</td>
          <td>${r.quantity}</td>
          <td>${r.total_amount}</td>
        </tr>
      `;
      });

      document.getElementById("totalMilk").innerText = totalMilk.toFixed(2);
      document.getElementById("totalAmount").innerText = totalAmount.toFixed(2);
    })
    .catch(() => alert("Error loading report"));
}

function loadWeeklyFeedReport() {

  const fromDate = document.getElementById("fromDate").value;
  const toDate = document.getElementById("toDate").value;
  const userId = localStorage.getItem("user_id");

  if (!fromDate || !toDate) {
    alert("Please select both dates");
    return;
  }

  const milkCont = document.getElementById("userMilkReportContainer");
  const feedCont = document.getElementById("userFeedReportContainer");
  if (milkCont) milkCont.style.display = "none";
  if (feedCont) feedCont.style.display = "block";

  fetch(`${API}/weekly_feed_report`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      user_id: userId,
      author_id: localStorage.getItem("author_id") || "",
      from_date: fromDate,
      to_date: toDate
    })
  })
    .then(res => res.json())
    .then(data => {

      const table = document.getElementById("weeklyFeedTable");
      table.innerHTML = "";

      let totalQty = 0;
      let totalAmt = 0;

      if (!data || data.length === 0) {
        table.innerHTML = `<tr><td colspan="3">No records</td></tr>`;
        document.getElementById("totalFeedQty").innerText = "0";
        document.getElementById("totalFeedAmt").innerText = "0";
        return;
      }

      data.forEach(r => {

        const qty = Number(r.quantity) || 0;
        const amt = Number(r.total_amount) || 0;

        totalQty += qty;
        totalAmt += amt;

        table.innerHTML += `
        <tr>
          <td>${new Date(r.date).toDateString()}</td>
          <td>${qty.toFixed(2)}</td>
          <td>${amt.toFixed(2)}</td>
        </tr>
      `;
      });

      document.getElementById("totalFeedQty").innerText = totalQty.toFixed(2);
      document.getElementById("totalFeedAmt").innerText = totalAmt.toFixed(2);

    })
    .catch(() => alert("Error loading feed report"));
}

/* ======================
   UPLOAD PROFILE PHOTOS
====================== */
function uploadUserPhoto() {
  const fileInput = document.getElementById("userPhotoInput");
  const file = fileInput.files[0];
  const uid = localStorage.getItem("user_id");

  if (!file) {
    alert("Please select a photo first.");
    return;
  }

  if (!uid) return;

  const formData = new FormData();
  formData.append("photo", file);
  formData.append("user_id", uid);

  fetch(`${API}/upload_user_photo`, {
    method: "POST",
    body: formData
  })
    .then(res => res.json())
    .then(data => {
      alert(data.message);
      if (data.success) {
        document.getElementById("u_profile_img").src = `${API}/static/uploads/profiles/${data.filename}?v=${new Date().getTime()}`;
      }
    })
    .catch(() => alert("Photo upload failed"));
}

function uploadAuthorPhoto() {
  const fileInput = document.getElementById("authorPhotoInput");
  const file = fileInput.files[0];
  const aid = localStorage.getItem("author_id");

  if (!file) {
    alert("Please select a photo first.");
    return;
  }

  if (!aid) return;

  const formData = new FormData();
  formData.append("photo", file);
  formData.append("author_id", aid);

  fetch(`${API}/upload_author_photo`, {
    method: "POST",
    body: formData
  })
    .then(res => res.json())
    .then(data => {
      alert(data.message);
      if (data.success) {
      }
    })
    .catch(() => alert("Photo upload failed"));
}

/* ============================================================
   TEMPLATE DOWNLOADS
============================================================ */
function downloadMilkTemplate() {
  window.location.href = `${API}/download_milk_template`;
}

function downloadFeedTemplate() {
  window.location.href = `${API}/download_feed_template`;
}

/* ============================================================
   MILK EXCEL BULK UPLOAD WITH DRY RUN VALIDATION
============================================================ */
function uploadMilkExcel(commit = false) {
  const f = document.getElementById("excelFile").files[0];
  if (!f) return alert("Select Milk Excel file first.");

  const authorId = localStorage.getItem("author_id");
  if (!authorId) return alert("Author not logged in.");

  const fd = new FormData();
  fd.append("file", f);
  fd.append("author_id", authorId);
  fd.append("commit", commit ? "true" : "false");

  const reportBox = document.getElementById("validationReportBox");
  const summaryEl = document.getElementById("validationSummary");
  const tbodyEl = document.getElementById("validationReportTbody");
  const btnCommit = document.getElementById("btnCommitImport");

  fetch(`${API}/upload_excel`, { method: "POST", body: fd })
    .then(res => res.json())
    .then(data => {
      if (commit) {
        alert(data.message);
        if (data.success) {
          reportBox.style.display = "none";
          document.getElementById("excelFile").value = "";
          loadRecentAmcu();
        }
      } else {
        // Show validation report
        tbodyEl.innerHTML = "";
        reportBox.style.display = "block";
        
        if (data.success && data.error_count === 0) {
          summaryEl.innerHTML = `<span style="color:#2f855a;"><i class="fa-solid fa-circle-check"></i> Validation passed successfully! ${data.success_count} records are ready to import.</span>`;
          btnCommit.style.display = "inline-block";
        } else {
          summaryEl.innerHTML = `<span style="color:#c53030;"><i class="fa-solid fa-triangle-exclamation"></i> Found ${data.error_count} errors out of ${data.total_processed} rows. Please fix these in your Excel file and upload again.</span>`;
          btnCommit.style.display = "none";
          
          data.errors.forEach(err => {
            tbodyEl.insertAdjacentHTML("beforeend", `
              <tr style="border-bottom:1px solid #fed7d7;">
                <td style="padding:6px; font-weight:bold;">${err.row}</td>
                <td style="padding:6px; color:#c53030;">${err.column}</td>
                <td style="padding:6px; background:#f7fafc;">${err.value || "-"}</td>
                <td style="padding:6px; color:#4a5568;">${err.reason}</td>
              </tr>
            `);
          });
        }
      }
    })
    .catch(() => alert("Milk bulk upload dry-run failed."));
}

function closeValidationReport() {
  document.getElementById("validationReportBox").style.display = "none";
}

/* ============================================================
   MILK RECORD INLINE EDIT MODAL & AUDIT TRAILS
============================================================ */
function openEditMilkModal(id, user_id, user_name, milk_type, quantity, clr, fat, snf, rate, total_amount, urea = 'Negative', starch = 'Negative', detergent = 'Negative', water = 0.0, payment_status = 'Pending', payment_utr = '') {
  document.getElementById("editRecordId").value = id;
  document.getElementById("editSupplierName").value = `${user_id} - ${user_name}`;
  document.getElementById("editMilkType").value = milk_type;
  document.getElementById("editQuantity").value = quantity;
  document.getElementById("editClr").value = clr || "";
  document.getElementById("editFat").value = fat;
  document.getElementById("editSnf").value = snf;
  
  if (document.getElementById("editUrea")) document.getElementById("editUrea").value = urea;
  if (document.getElementById("editStarch")) document.getElementById("editStarch").value = starch;
  if (document.getElementById("editDetergent")) document.getElementById("editDetergent").value = detergent;
  if (document.getElementById("editWater")) document.getElementById("editWater").value = water;

  if (document.getElementById("editPaymentStatus")) document.getElementById("editPaymentStatus").value = payment_status;
  if (document.getElementById("editPaymentUtr")) document.getElementById("editPaymentUtr").value = payment_utr || "";

  document.getElementById("editRateSpan").innerText = parseFloat(rate).toFixed(2);
  document.getElementById("editTotalSpan").innerText = parseFloat(total_amount).toFixed(2);

  // Load audit trail history for this record
  const auditBox = document.getElementById("editAuditHistoryBox");
  auditBox.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Loading edit history...';

  fetch(`${API}/get_milk_record_audit/${id}`)
    .then(res => res.json())
    .then(res => {
      if (res.success && res.audit.length > 0) {
        auditBox.innerHTML = res.audit.map(log => {
          const dateStr = new Date(log.changed_at).toLocaleString();
          return `
            <div style="border-bottom:1px solid var(--border); padding:6px 0;">
              <strong>${log.changed_by}</strong> edited <strong>${log.field_name}</strong> from <code>${log.old_value}</code> to <code>${log.new_value}</code>
              <br/><span style="font-size:0.7rem; color:var(--muted);">${dateStr}</span>
            </div>
          `;
        }).join("");
      } else {
        auditBox.innerHTML = '<div style="padding:4px; color:var(--muted);">No edit history (initial record version).</div>';
      }
    })
    .catch(() => {
      auditBox.innerHTML = '<span style="color:#e53e3e;">Failed to load audit history.</span>';
    });

  document.getElementById("editMilkModal").style.display = "flex";
}

function closeEditMilkModal() {
  document.getElementById("editMilkModal").style.display = "none";
}

function calculateEditPrice() {
  const qty = parseFloat(document.getElementById("editQuantity").value) || 0;
  const fat = parseFloat(document.getElementById("editFat").value) || 0;
  const clr = parseFloat(document.getElementById("editClr").value) || 0;
  let snf = parseFloat(document.getElementById("editSnf").value) || 0;

  if (clr > 0 && fat > 0) {
    snf = (clr / 4) + (0.2 * fat) + 0.36;
    snf = Math.round(snf * 10) / 10;
    document.getElementById("editSnf").value = snf;
  }

  let rate = 0;
  const milkType = document.getElementById("editMilkType").value;
  const rateChartCache = (milkType === "Buffalo") ? rateChartCacheBuffalo : rateChartCacheCow;

  if (fat > 0 && snf > 0) {
    let ts = fat + snf;
    ts = Math.round(ts * 100) / 100;

    if (rateChartCache.length > 0) {
      let matchingRow = null;
      for (const row of rateChartCache) {
        const t1 = parseFloat(row.ts1);
        const t2 = parseFloat(row.ts2);
        if (ts >= t1 && ts <= t2) {
          matchingRow = row;
          break;
        }
      }

      if (matchingRow) {
        let baseRate = (ts * parseFloat(matchingRow.kgfat)) / 100;
        rate = baseRate + (parseFloat(matchingRow.rate_inc) || 0);
      }
    } else {
      rate = (fat * 1.5) + (snf * 0.5);
    }
  }

  const total = qty * rate;
  document.getElementById("editRateSpan").innerText = rate.toFixed(2);
  document.getElementById("editTotalSpan").innerText = total.toFixed(2);
}

function submitMilkEdit(event) {
  event.preventDefault();
  const id = document.getElementById("editRecordId").value;
  const milkType = document.getElementById("editMilkType").value;
  const quantity = parseFloat(document.getElementById("editQuantity").value);
  const clr = parseFloat(document.getElementById("editClr").value) || 0.0;
  const fat = parseFloat(document.getElementById("editFat").value);
  const snf = parseFloat(document.getElementById("editSnf").value);
  const per_litre = parseFloat(document.getElementById("editRateSpan").innerText);
  const total_amount = parseFloat(document.getElementById("editTotalSpan").innerText);

  const urea = document.getElementById("editUrea") ? document.getElementById("editUrea").value : "Negative";
  const starch = document.getElementById("editStarch") ? document.getElementById("editStarch").value : "Negative";
  const detergent = document.getElementById("editDetergent") ? document.getElementById("editDetergent").value : "Negative";
  const water = document.getElementById("editWater") ? parseFloat(document.getElementById("editWater").value) || 0.0 : 0.0;
  const payment_status = document.getElementById("editPaymentStatus") ? document.getElementById("editPaymentStatus").value : "Pending";
  const payment_utr = document.getElementById("editPaymentUtr") ? document.getElementById("editPaymentUtr").value.trim() : "";

  const payload = {
    record_id: id,
    changed_by: localStorage.getItem("author_name") || "Admin",
    milk_type: milkType,
    quantity,
    clr,
    fat,
    snf,
    per_litre,
    total_amount,
    adulteration_urea: urea,
    adulteration_starch: starch,
    adulteration_detergent: detergent,
    adulteration_water: water,
    payment_status: payment_status,
    payment_utr: payment_utr
  };

  fetch(`${API}/edit_milk_record`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  })
    .then(res => res.json())
    .then(data => {
      alert(data.message);
      if (data.success) {
        closeEditMilkModal();
        loadRecentAmcu();
      }
    })
    .catch(() => alert("Failed to save changes."));
}

/* ============================================================
   DISPUTES RESOLUTION (ADMIN)
============================================================ */
function loadAdminDisputes() {
  const authorId = localStorage.getItem("author_id");
  if (!authorId) return;

  const tbody = document.getElementById("disputesTbody");
  if (!tbody) return;
  tbody.innerHTML = '<tr><td colspan="7" style="text-align:center;"><i class="fa-solid fa-spinner fa-spin"></i> Loading disputes...</td></tr>';

  fetch(`${API}/get_disputes?author_id=${authorId}`)
    .then(res => res.json())
    .then(res => {
      if (res.success && res.data.length > 0) {
        tbody.innerHTML = res.data.map(d => {
          const recDateStr = new Date(d.record_date).toLocaleDateString();
          const dispDateStr = new Date(d.created_at).toLocaleDateString();
          const actionHTML = d.status === 'open' ? `
            <div style="display:flex; gap:6px;">
              <input type="text" id="res_note_${d.id}" placeholder="Resolution note" style="height:32px; font-size:0.8rem; border-radius:4px; padding:0 6px;">
              <button type="button" style="height:32px; padding:0 10px; font-size:0.78rem; background:var(--secondary); border:none;" onclick="resolveDispute(${d.id})">Resolve</button>
            </div>
          ` : `<span style="color:var(--muted); font-size:0.8rem;">Resolved: ${d.resolution_note || "-"}</span>`;
          
          return `
            <tr style="border-bottom:1px solid var(--border);">
              <td>${dispDateStr}</td>
              <td style="font-weight:bold;">${d.user_id}</td>
              <td>${d.user_name}</td>
              <td style="font-size:0.8rem; line-height:1.3;">
                Dt: ${recDateStr} | Shf: ${d.record_shift}
                <br/>Qty: ${parseFloat(d.record_qty).toFixed(1)} L | Amt: ₹${parseFloat(d.record_amt).toFixed(2)}
              </td>
              <td><span style="font-style:italic;">"${d.query_text}"</span></td>
              <td>
                <span class="badge" style="background:${d.status === 'open' ? '#feebc8; color:#c05621' : '#c6f6d5; color:#22543d'}; font-size:0.75rem;">
                  ${d.status.toUpperCase()}
                </span>
              </td>
              <td>${actionHTML}</td>
            </tr>
          `;
        }).join("");
      } else {
        tbody.innerHTML = '<tr><td colspan="7" style="text-align:center; color:var(--muted);">No disputes reported.</td></tr>';
      }
    })
    .catch(() => {
      tbody.innerHTML = '<tr><td colspan="7" style="text-align:center; color:var(--danger);">Failed to load disputes.</td></tr>';
    });
}

function resolveDispute(disputeId) {
  const noteEl = document.getElementById(`res_note_${disputeId}`);
  const resolution_note = noteEl ? noteEl.value.trim() : "";
  if (!resolution_note) return alert("Please enter a resolution note.");

  fetch(`${API}/resolve_dispute`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ dispute_id: disputeId, resolution_note })
  })
    .then(res => res.json())
    .then(data => {
      alert(data.message);
      if (data.success) {
        loadAdminDisputes();
      }
    })
    .catch(() => alert("Failed to resolve dispute."));
}

/* ============================================================
   USER (FARMER) DISPUTES & AUDIT LOGS HELPERS
============================================================ */
function openAuditTrailModal(recordId) {
  const auditBox = document.getElementById("userAuditHistoryBox");
  if (!auditBox) return;
  auditBox.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Loading history...';

  fetch(`${API}/get_milk_record_audit/${recordId}`)
    .then(res => res.json())
    .then(res => {
      if (res.success && res.audit.length > 0) {
        auditBox.innerHTML = res.audit.map(log => {
          const dateStr = new Date(log.changed_at).toLocaleString();
          return `
            <div style="border-bottom:1px solid var(--border); padding:8px 0; line-height:1.4;">
              <strong>${log.changed_by}</strong> changed field <strong>${log.field_name}</strong>
              <br/>Old: <span style="text-decoration:line-through; color:#ef4444;">${log.old_value}</span> &rarr; New: <span style="color:#10b981; font-weight:bold;">${log.new_value}</span>
              <br/><span style="font-size:0.7rem; color:var(--muted);">${dateStr}</span>
            </div>
          `;
        }).join("");
      } else {
        auditBox.innerHTML = '<div style="padding:10px 0; text-align:center; color:var(--muted);">No changes have been made to this record.</div>';
      }
    })
    .catch(() => {
      auditBox.innerHTML = '<span style="color:#ef4444;">Failed to load audit history.</span>';
    });

  document.getElementById("auditTrailModal").style.display = "flex";
}

function closeAuditTrailModal() {
  document.getElementById("auditTrailModal").style.display = "none";
}

function openRaiseDisputeModal(recordId) {
  document.getElementById("disputeRecordId").value = recordId;
  document.getElementById("disputeQueryText").value = "";
  document.getElementById("raiseDisputeModal").style.display = "flex";
}

function closeRaiseDisputeModal() {
  document.getElementById("raiseDisputeModal").style.display = "none";
}

function submitDispute(event) {
  event.preventDefault();
  const recordId = document.getElementById("disputeRecordId").value;
  const queryText = document.getElementById("disputeQueryText").value.trim();
  const userId = localStorage.getItem("user_id");
  const authorId = localStorage.getItem("author_id") || "A";

  if (!queryText) return alert("Please specify the complaint details.");

  fetch(`${API}/create_dispute`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      record_id: recordId,
      user_id: userId,
      author_id: authorId,
      query_text: queryText
    })
  })
    .then(res => res.json())
    .then(data => {
      alert(data.message);
      if (data.success) {
        closeRaiseDisputeModal();
        loadUserDisputes();
      }
    })
    .catch(() => alert("Failed to submit dispute."));
}

function loadUserDisputes() {
  const userId = localStorage.getItem("user_id");
  if (!userId) return;

  const tbody = document.getElementById("userDisputesTbody");
  if (!tbody) return;
  tbody.innerHTML = '<tr><td colspan="6" style="text-align:center;"><i class="fa-solid fa-spinner fa-spin"></i> Loading your disputes...</td></tr>';

  fetch(`${API}/get_disputes?user_id=${userId}`)
    .then(res => res.json())
    .then(res => {
      if (res.success && res.data.length > 0) {
        tbody.innerHTML = res.data.map(d => {
          const recDateStr = new Date(d.record_date).toLocaleDateString();
          const dispDateStr = new Date(d.created_at).toLocaleDateString();
          
          return `
            <tr style="border-bottom:1px solid var(--border);">
              <td>${dispDateStr}</td>
              <td>Dt: ${recDateStr} | Shf: ${d.record_shift}</td>
              <td>Qty: ${parseFloat(d.record_qty).toFixed(1)} L | Amt: ₹${parseFloat(d.record_amt).toFixed(2)}</td>
              <td><span style="font-style:italic;">"${d.query_text}"</span></td>
              <td>
                <span class="badge" style="background:${d.status === 'open' ? '#feebc8; color:#c05621' : '#c6f6d5; color:#22543d'}; font-size:0.75rem;">
                  ${d.status.toUpperCase()}
                </span>
              </td>
              <td>
                ${d.status === 'resolved' ? `
                  <div style="font-size:0.82rem; color:var(--dark);">
                    <strong>Resolved Dt:</strong> ${new Date(d.resolved_at).toLocaleDateString()}
                    <br/><strong>Note:</strong> ${d.resolution_note || "-"}
                  </div>
                ` : '<span style="color:var(--muted); font-size:0.8rem;">Pending review by administrator</span>'}
              </td>
            </tr>
          `;
        }).join("");
      } else {
        tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; color:var(--muted);">You have not raised any disputes.</td></tr>';
      }
    })
    .catch(() => {
      tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; color:var(--danger);">Failed to load disputes list.</td></tr>';
    });
}

/* ============================================================
   RECEIPTS & SMS SETTINGS
============================================================ */
function downloadReceipt(recordId) {
  window.location.href = `${API}/download_receipt/${recordId}`;
}

function toggleAuthorSmsAlerts() {
  const authorId = localStorage.getItem("author_id");
  if (!authorId) return;

  const checkbox = document.getElementById("settingsSmsToggle");
  const sms_enabled = checkbox ? checkbox.checked : false;

  fetch(`${API}/update_sms_settings`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ author_id: authorId, sms_enabled })
  })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        console.log("SMS Settings updated successfully:", data.message);
      } else {
        alert("Failed to update SMS settings: " + data.message);
        // revert checkbox state
        if (checkbox) checkbox.checked = !sms_enabled;
      }
    })
    .catch(() => {
      alert("Failed to connect to backend to save SMS settings.");
      if (checkbox) checkbox.checked = !sms_enabled;
    });
}


/* ============================================================
   GST INVOICE & ACCOUNTING EXPORT HANDLERS
============================================================ */
function downloadGstInvoice(recordId) {
  window.location.href = `${API}/generate_gst_invoice/${recordId}`;
}

function exportAccountingData(format) {
  const fromDate = document.getElementById("exportFromDate").value;
  const toDate = document.getElementById("exportToDate").value;
  const authorId = localStorage.getItem("author_id");

  if (!fromDate || !toDate) {
    alert("Please select both From and To dates.");
    return;
  }
  if (!authorId) {
    alert("Author not logged in.");
    return;
  }

  window.location.href = `${API}/export_accounting?author_id=${authorId}&format=${format}&from_date=${fromDate}&to_date=${toDate}`;
}

/* ============================================================
   QR ID CARD PRINTING
============================================================ */
function printQrCard(userId, userName) {
  const centerName = localStorage.getItem("milk_center_name") || "Milk Centre";
  const win = window.open("", "Print Card", "width=400,height=500");
  if (!win) return;

  const doc = win.document;
  doc.open();
  doc.write("<!DOCTYPE html><html><head><title>Farmer ID Card</title></head><body></body></html>");
  doc.close();

  const style = doc.createElement("style");
  style.textContent = [
    "body { font-family: 'Poppins', sans-serif; text-align: center; padding: 20px; background: #f4f6f9; }",
    ".card { background: white; border-radius: 12px; box-shadow: 0 4px 10px rgba(0,0,0,0.1); border: 2px solid #3b82f6; padding: 20px; display: inline-block; width: 280px; }",
    ".header { font-size: 1.1rem; font-weight: bold; color: #1e3a8a; margin-bottom: 5px; }",
    ".subheader { font-size: 0.75rem; color: #64748b; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 15px; }",
    ".qr-box { border: 1px dashed #94a3b8; padding: 18px 10px; border-radius: 8px; margin: 0 auto 15px auto; width: 150px; background: #f8fafc; font-family: monospace; font-size: 1rem; font-weight: 700; color: #0f172a; }",
    ".name { font-size: 1.2rem; font-weight: bold; color: #1e293b; margin-top: 5px; }",
    ".id { font-size: 0.9rem; color: #2563eb; font-weight: 600; margin-top: 2px; }",
    ".footer { font-size: 0.65rem; color: #94a3b8; margin-top: 20px; border-top: 1px solid #f1f5f9; padding-top: 10px; }",
    "@media print { body { background: white; padding: 0; } .card { box-shadow: none; border: 1px solid #ccc; } }"
  ].join("\n");
  doc.head.appendChild(style);

  const card = doc.createElement("div");
  card.className = "card";

  const header = doc.createElement("div");
  header.className = "header";
  header.textContent = String(centerName || "Milk Centre");

  const subheader = doc.createElement("div");
  subheader.className = "subheader";
  subheader.textContent = "Farmer Identity Card";

  // Local identifier badge (avoids leaking farmer ID to third-party QR APIs)
  const qrBox = doc.createElement("div");
  qrBox.className = "qr-box";
  qrBox.textContent = String(userId || "");

  const nameEl = doc.createElement("div");
  nameEl.className = "name";
  nameEl.textContent = String(userName || "");

  const idEl = doc.createElement("div");
  idEl.className = "id";
  idEl.textContent = "Farmer ID: " + String(userId || "");

  const footer = doc.createElement("div");
  footer.className = "footer";
  footer.textContent = "Present at collection counter to load profile.";

  card.appendChild(header);
  card.appendChild(subheader);
  card.appendChild(qrBox);
  card.appendChild(nameEl);
  card.appendChild(idEl);
  card.appendChild(footer);
  doc.body.appendChild(card);

  win.focus();
  win.print();
}

/* ============================================================
   USER PROFILE EDIT MODAL
============================================================ */
function openEditUserModal(userId, name, phone, password, aadhar, bankAcc, ifsc, bankName, rfid) {
  document.getElementById("editUserIdField").value = userId;
  document.getElementById("editUserNameField").value = name;
  document.getElementById("editUserPhoneField").value = phone;
  document.getElementById("editUserPasswordField").value = password;
  document.getElementById("editUserRfidField").value = rfid;
  document.getElementById("editUserAadharField").value = aadhar;
  document.getElementById("editUserBankAccField").value = bankAcc;
  document.getElementById("editUserIfscField").value = ifsc;
  document.getElementById("editUserBankNameField").value = bankName;

  document.getElementById("editUserModal").style.display = "flex";
}

function closeEditUserModal() {
  document.getElementById("editUserModal").style.display = "none";
}

function submitUserEdit(e) {
  e.preventDefault();
  const author_id = localStorage.getItem("author_id");
  const user_id = document.getElementById("editUserIdField").value;
  const name = document.getElementById("editUserNameField").value.trim();
  const phone = document.getElementById("editUserPhoneField").value.trim();
  const password = document.getElementById("editUserPasswordField").value;
  const rfid_tag = document.getElementById("editUserRfidField").value.trim();
  const aadhar_no = document.getElementById("editUserAadharField").value.trim();
  const bank_account_no = document.getElementById("editUserBankAccField").value.trim();
  const ifsc_code = document.getElementById("editUserIfscField").value.trim().toUpperCase();
  const bank_name = document.getElementById("editUserBankNameField").value.trim();

  if (!author_id || !user_id || !name || !phone || !password) {
    alert("Please fill all required fields");
    return;
  }

  fetch(`${API}/update_user`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      author_id, user_id, name, phone, password,
      aadhar_no, bank_account_no, ifsc_code, bank_name, rfid_tag
    })
  })
    .then(res => res.json())
    .then(data => {
      alert(data.message);
      if (data.success) {
        closeEditUserModal();
        loadAuthorUsers();
      }
    })
    .catch(() => alert("Failed to update user profile."));
}

/* ============================================================
   QR CAMERA SCANNING USING HTML5-QRCODE
============================================================ */
let html5QrScanner = null;

function startQrScan() {
  document.getElementById("qrScanModal").style.display = "flex";
  html5QrScanner = new Html5Qrcode("reader");
  html5QrScanner.start(
    { facingMode: "environment" },
    {
      fps: 10,
      qrbox: { width: 250, height: 250 }
    },
    (decodedText) => {
      // Success callback: Decoded text is expected to be Farmer's user_id
      const memberInput = document.getElementById("amcuUserId") || document.getElementById("feedUserId");
      if (memberInput) {
        memberInput.value = decodedText;
        // Trigger blur/lookup event
        memberInput.dispatchEvent(new Event('blur'));
      }
      closeQrScanModal();
    },
    (errorMessage) => {
      // Silently ignore scanning errors (keeps searching)
    }
  ).catch(err => {
    console.error("Camera access error:", err);
    alert("Could not access camera for scanning: " + err);
    closeQrScanModal();
  });
}

function closeQrScanModal() {
  document.getElementById("qrScanModal").style.display = "none";
  if (html5QrScanner) {
    html5QrScanner.stop().then(() => {
      html5QrScanner = null;
    }).catch(err => console.error("Error stopping scanner:", err));
  }
}

/* ============================================================
   RFID SCANNER SIMULATION
============================================================ */
function simulateRfidScan() {
  const rfid = prompt("Place/Enter RFID Can Tag ID (e.g. RFID9823):");
  if (!rfid) return;

  const authorId = localStorage.getItem("author_id");
  if (!authorId) return alert("Author not logged in.");

  fetch(`${API}/get_user_by_rfid?rfid_tag=${encodeURIComponent(rfid)}&author_id=${authorId}`)
    .then(res => res.json())
    .then(data => {
      if (data.success && data.user) {
        const u = data.user;
        const memberInput = document.getElementById("amcuUserId");
        if (memberInput) {
          memberInput.value = u.user_id;
          // Trigger name lookup
          fetchAmcuUserName();
          alert(`RFID Can Tag Auto-Identified Supplier:\n${u.user_name} (${u.user_id})`);
        }
      } else {
        alert("RFID tag not mapped or user not found.");
      }
    })
    .catch(() => alert("RFID lookup failed."));
}


/* ============================================================
   FEED CONFIGURATION & AUTO-USER ID LOGIC
============================================================ */
function fetchNextUserId() {
  const authorId = localStorage.getItem("author_id");
  if (!authorId) return;

  fetch(`${API}/get_next_user_id/${authorId}`)
    .then(res => res.json())
    .then(data => {
      if (data.success && data.next_user_id) {
        const uidInput = document.getElementById("uid");
        if (uidInput) {
          uidInput.value = data.next_user_id;
        }
      }
    })
    .catch(err => console.error("Error fetching next user ID:", err));
}

function loadFeedTypes() {
  const authorId = localStorage.getItem("author_id");
  if (!authorId) return;

  fetch(`${API}/get_feed_types/${authorId}`)
    .then(res => res.json())
    .then(data => {
      const tbody = document.getElementById("feedTypesConfigTable");
      if (!tbody) return;

      if (data.success && data.feed_types && data.feed_types.length > 0) {
        tbody.innerHTML = data.feed_types.map(f => `
          <tr>
            <td>${escapeHtml(f.feed_name)}</td>
            <td>${escapeHtml(f.feed_type)}</td>
            <td>
              <button type="button" class="btn-outline" style="padding: 4px 8px; font-size: 0.75rem; border-color:#ef4444; color:#ef4444;" onclick="deleteFeedType(${f.id})">
                <i class="fa-solid fa-trash-can"></i> Delete
              </button>
            </td>
          </tr>
        `).join("");
      } else {
        tbody.innerHTML = '<tr><td colspan="3" style="text-align:center; color:var(--muted);">No feed configurations found.</td></tr>';
      }
    })
    .catch(err => console.error("Error loading feed types:", err));
}

function addFeedTypeConfig() {
  const authorId = localStorage.getItem("author_id");
  const feedNameInput = document.getElementById("newFeedName");
  const feedTypeInput = document.getElementById("newFeedType");

  if (!authorId || !feedNameInput || !feedTypeInput) return;

  const feed_name = feedNameInput.value.trim();
  const feed_type = feedTypeInput.value.trim();

  if (!feed_name || !feed_type) {
    alert("Please fill in both Feed Name and Feed Type");
    return;
  }

  fetch(`${API}/add_feed_type`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ author_id: authorId, feed_name, feed_type })
  })
    .then(res => res.json())
    .then(data => {
      alert(data.message);
      if (data.success) {
        feedNameInput.value = "";
        feedTypeInput.value = "";
        loadFeedTypes();
      }
    })
    .catch(err => alert("Failed to add feed type."));
}

function deleteFeedType(id) {
  const authorId = localStorage.getItem("author_id");
  if (!authorId) return;

  if (!confirm("Are you sure you want to delete this feed type?")) return;

  fetch(`${API}/delete_feed_type/${id}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ author_id: authorId })
  })
    .then(res => res.json())
    .then(data => {
      alert(data.message);
      if (data.success) {
        loadFeedTypes();
      }
    })
    .catch(err => alert("Failed to delete feed type."));
}

function loadFeedTypesDropdown() {
  const authorId = localStorage.getItem("author_id");
  if (!authorId) return;

  fetch(`${API}/get_feed_types/${authorId}`)
    .then(res => res.json())
    .then(data => {
      const select = document.getElementById("feedType");
      if (!select) return;

      select.innerHTML = '<option value="">Select Feed Option</option>';
      if (data.success && data.feed_types) {
        data.feed_types.forEach(f => {
          const optText = `${f.feed_name} (${f.feed_type})`;
          select.insertAdjacentHTML('beforeend', `<option value="${escapeHtml(optText)}">${escapeHtml(optText)}</option>`);
        });
      }
    })
    .catch(err => console.error("Error loading feed types dropdown:", err));
}

function toggleAmcuFieldEditability() {
  const qtyChk = document.getElementById("chkQtyAuto");
  const fatChk = document.getElementById("chkFat");
  const snfChk = document.getElementById("chkSnf");
  const pctChk = document.getElementById("chkPercent");
  const rateChk = document.getElementById("chkRate");
  const amtChk = document.getElementById("chkAmount");

  const qtyInput = document.getElementById("amcuQuantity");
  const fatInput = document.getElementById("amcuFat");
  const snfInput = document.getElementById("amcuSnf");
  const pctInput = document.getElementById("amcuPercent");
  const rateInput = document.getElementById("amcuRate");
  const amtInput = document.getElementById("amcuTotal");

  if (qtyInput && qtyChk) qtyInput.disabled = !qtyChk.checked;
  if (fatInput && fatChk) fatInput.disabled = !fatChk.checked;
  if (snfInput && snfChk) snfInput.disabled = !snfChk.checked;
  if (pctInput && pctChk) pctInput.disabled = !pctChk.checked;
  if (rateInput && rateChk) rateInput.disabled = !rateChk.checked;
  if (amtInput && amtChk) amtInput.disabled = !amtChk.checked;
}

// Window Hotkeys for AMCU dashboard
window.addEventListener("keydown", (e) => {
  if (window.location.href.includes("author.html")) {
    let targetCheckboxId = "";
    switch (e.key) {
      case "F2": targetCheckboxId = "chkQtyAuto"; break;
      case "F3": targetCheckboxId = "chkFat"; break;
      case "F4": targetCheckboxId = "chkSnf"; break;
      case "F5": targetCheckboxId = "chkPercent"; break;
      case "F6": targetCheckboxId = "chkRate"; break;
      case "F7": targetCheckboxId = "chkSlip"; break;
      case "F8": targetCheckboxId = "chkAmount"; break;
    }
    if (targetCheckboxId) {
      e.preventDefault();
      const chk = document.getElementById(targetCheckboxId);
      if (chk) {
        chk.checked = !chk.checked;
        chk.dispatchEvent(new Event('change'));
      }
    }
  }
});

function openAmcuSettings() {
  const modal = document.getElementById("amcuSettingsModal");
  if (modal) modal.style.display = "flex";
}

function closeAmcuSettings() {
  const modal = document.getElementById("amcuSettingsModal");
  if (modal) modal.style.display = "none";
}

function switchFeedMode(mode) {
  const excelCard = document.getElementById("feedExcelCard");
  const directCard = document.getElementById("feedDirectCard");
  const btnDirect = document.getElementById("btnFeedDirect");
  const btnExcel = document.getElementById("btnFeedExcel");

  if (mode === 'excel') {
    if (excelCard) excelCard.style.display = "block";
    if (directCard) directCard.style.display = "none";
    if (btnDirect) {
      btnDirect.style.background = "#e8eef9";
      btnDirect.style.color = "#4b5563";
      btnDirect.style.fontWeight = "500";
      btnDirect.style.boxShadow = "none";
    }
    if (btnExcel) {
      btnExcel.style.background = "var(--accent)";
      btnExcel.style.color = "#1f2937";
      btnExcel.style.fontWeight = "600";
      btnExcel.style.boxShadow = "0 4px 12px rgba(255, 193, 7, 0.2)";
    }
  } else {
    if (excelCard) excelCard.style.display = "none";
    if (directCard) directCard.style.display = "block";
    if (btnDirect) {
      btnDirect.style.background = "var(--accent)";
      btnDirect.style.color = "#1f2937";
      btnDirect.style.fontWeight = "600";
      btnDirect.style.boxShadow = "0 4px 12px rgba(255, 193, 7, 0.2)";
    }
    if (btnExcel) {
      btnExcel.style.background = "#e8eef9";
      btnExcel.style.color = "#4b5563";
      btnExcel.style.fontWeight = "500";
      btnExcel.style.boxShadow = "none";
    }
  }
}

function drawQualityTrendChart(records) {
  const svg = document.getElementById("trendSvg");
  if (!svg) return;

  // Filter records to get latest 10 (sorted old to new for left-to-right plotting)
  let data = [...records].slice(0, 10).reverse();
  
  if (data.length === 0) {
    svg.innerHTML = `<text x="300" y="110" text-anchor="middle" fill="#6b7280" font-size="14">No data available for trend analysis.</text>`;
    return;
  }

  // Find min/max values or use standard ranges
  // FAT ranges from 2.0 to 12.0
  // SNF ranges from 5.0 to 12.0
  const yMin = 2.0;
  const yMax = 12.0;
  const width = 600;
  const height = 220;
  const paddingLeft = 40;
  const paddingRight = 20;
  const paddingTop = 20;
  const paddingBottom = 30;

  const chartWidth = width - paddingLeft - paddingRight;
  const chartHeight = height - paddingTop - paddingBottom;

  // X Coordinate mapper
  function getX(index) {
    if (data.length <= 1) return paddingLeft + chartWidth / 2;
    return paddingLeft + (index / (data.length - 1)) * chartWidth;
  }

  // Y Coordinate mapper
  function getY(value) {
    const val = Math.max(yMin, Math.min(yMax, parseFloat(value) || 0.0));
    return paddingTop + chartHeight - ((val - yMin) / (yMax - yMin)) * chartHeight;
  }

  let html = "";

  // 1. Draw Grid Lines (Horizontal y-axis lines)
  const gridSteps = 5;
  for (let i = 0; i <= gridSteps; i++) {
    const yVal = yMin + (i / gridSteps) * (yMax - yMin);
    const yCo = getY(yVal);
    html += `<line x1="${paddingLeft}" y1="${yCo}" x2="${width - paddingRight}" y2="${yCo}" stroke="#e2e8f0" stroke-width="1" />`;
    html += `<text x="${paddingLeft - 8}" y="${yCo + 4}" text-anchor="end" fill="#94a3b8" font-size="10">${yVal.toFixed(1)}%</text>`;
  }

  // 2. Build paths for FAT and SNF
  let fatPoints = [];
  let snfPoints = [];
  data.forEach((r, idx) => {
    const x = getX(idx);
    const yFat = getY(r.fat || 0.0);
    const ySnf = getY(r.snf || 0.0);
    fatPoints.push(`${x},${yFat}`);
    snfPoints.push(`${x},${ySnf}`);
  });

  // Draw Line Paths
  html += `<path d="M ${fatPoints.join(" L ")}" fill="none" stroke="#2563eb" stroke-width="2.5" stroke-linecap="round" />`;
  html += `<path d="M ${snfPoints.join(" L ")}" fill="none" stroke="#16a34a" stroke-width="2.5" stroke-linecap="round" />`;

  // 3. Draw Data dots & labels
  data.forEach((r, idx) => {
    const x = getX(idx);
    const fatVal = parseFloat(r.fat) || 0.0;
    const snfVal = parseFloat(r.snf) || 0.0;
    const yFat = getY(fatVal);
    const ySnf = getY(snfVal);

    // Fat dots
    html += `<circle cx="${x}" cy="${yFat}" r="4" fill="#2563eb" stroke="white" stroke-width="1" />`;
    // SNF dots
    html += `<circle cx="${x}" cy="${ySnf}" r="4" fill="#16a34a" stroke="white" stroke-width="1" />`;

    // Date Label on X axis (skip some labels if too dense)
    if (data.length < 6 || idx % 2 === 0) {
      const dateStr = formatDate(r.date).substring(5); // MM-DD
      html += `<text x="${x}" y="${height - 8}" text-anchor="middle" fill="#94a3b8" font-size="9">${dateStr} (${r.shift})</text>`;
    }
  });

  svg.innerHTML = html;
}

function handleUpdateFieldChange() {
  const f = document.getElementById("updateField").value;
  const inputVal = document.getElementById("newValue");
  const selectReason = document.getElementById("reissueReasonSelect");
  
  if (f === "card_reissue") {
    inputVal.style.display = "none";
    selectReason.style.display = "inline-block";
  } else {
    inputVal.style.display = "inline-block";
    selectReason.style.display = "none";
    
    // adjust placeholders
    if (f === "cash_advance") inputVal.placeholder = "Amount in Rs.";
    else if (f === "feed_advance") inputVal.placeholder = "Number of bags";
    else inputVal.placeholder = "Enter new value";
  }
}

function sendSelfServiceRequest() {
  const field = document.getElementById("updateField").value;
  const inputVal = document.getElementById("newValue");
  const selectReason = document.getElementById("reissueReasonSelect");
  
  let value = "";
  if (field === "card_reissue") {
    value = selectReason.value;
  } else {
    value = inputVal.value.trim();
  }
  
  if (!value) {
    alert("Please provide the requested value or amount.");
    return;
  }
  
  const uid = localStorage.getItem("user_id");
  const aid = localStorage.getItem("author_id") || "";
  
  fetch(`${API}/request_update`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      user_id: uid,
      author_id: aid,
      field: field,
      value: value
    })
  })
    .then(res => res.json())
    .then(data => {
      alert(data.message || "Request sent successfully!");
      if (data.success) {
        inputVal.value = "";
      }
    })
    .catch(() => alert("Request failed to submit."));
}

function loadUserRateChart(milkType = 'Cow') {
  // Update toggle button states
  const btnCow = document.getElementById("btnRateCow");
  const btnBuff = document.getElementById("btnRateBuffalo");
  if (btnCow && btnBuff) {
    if (milkType === 'Cow') {
      btnCow.style.background = "var(--accent)";
      btnCow.style.color = "#1f2937";
      btnCow.style.borderColor = "var(--accent)";
      btnCow.style.fontWeight = "600";
      btnBuff.style.background = "transparent";
      btnBuff.style.color = "var(--primary)";
      btnBuff.style.borderColor = "var(--primary)";
      btnBuff.style.fontWeight = "500";
    } else {
      btnBuff.style.background = "var(--accent)";
      btnBuff.style.color = "#1f2937";
      btnBuff.style.borderColor = "var(--accent)";
      btnBuff.style.fontWeight = "600";
      btnCow.style.background = "transparent";
      btnCow.style.color = "var(--primary)";
      btnCow.style.borderColor = "var(--primary)";
      btnCow.style.fontWeight = "500";
    }
  }

  const aid = localStorage.getItem("author_id");
  if (!aid) return;

  const tbody = document.getElementById("userRateTableBody");
  if (!tbody) return;
  tbody.innerHTML = '<tr><td colspan="4" style="text-align:center;"><i class="fa-solid fa-spinner fa-spin"></i> Loading...</td></tr>';

  fetch(`${API}/get_rate_chart/${aid}?milk_type=${milkType}`)
    .then(res => res.json())
    .then(res => {
      if (res.success && res.data && res.data.length > 0) {
        tbody.innerHTML = res.data.map(r => `
          <tr>
            <td>${parseFloat(r.ts1).toFixed(2)} %</td>
            <td>${parseFloat(r.ts2).toFixed(2)} %</td>
            <td>₹ ${parseFloat(r.kgfat).toFixed(2)}</td>
            <td>₹ ${parseFloat(r.rate_inc).toFixed(2)}</td>
          </tr>
        `).join("");
      } else {
        tbody.innerHTML = '<tr><td colspan="4" style="text-align:center; color:var(--muted);">No rate slab configured.</td></tr>';
      }
    })
    .catch(() => {
      tbody.innerHTML = '<tr><td colspan="4" style="text-align:center; color:var(--danger);">Error loading rate chart.</td></tr>';
    });
}

function loadPeerMetrics() {
  const uid = localStorage.getItem("user_id");
  const aid = localStorage.getItem("author_id");
  if (!uid || !aid) return;

  // 1. Fetch center averages
  fetch(`${API}/get_center_averages/${aid}`)
    .then(res => res.json())
    .then(data => {
      if (data.success && data.averages) {
        const cowPeer = data.averages["Cow"] || {fat: 0.0, snf: 0.0};
        const buffPeer = data.averages["Buffalo"] || {fat: 0.0, snf: 0.0};
        
        // Load center averages into subtitle labels
        const pFat = document.getElementById("peerAvgFatVal");
        const pSnf = document.getElementById("peerAvgSnfVal");
        if (pFat) pFat.innerText = `Center Avg: Cow ${cowPeer.fat.toFixed(2)}% | Buff ${buffPeer.fat.toFixed(2)}%`;
        if (pSnf) pSnf.innerText = `Center Avg: Cow ${cowPeer.snf.toFixed(2)}% | Buff ${buffPeer.snf.toFixed(2)}%`;
      }
    });

  // 2. Compute user average from cache or database
  fetch(`${API}/get_milk_records/${uid}?author_id=${aid}`)
    .then(res => res.json())
    .then(res => {
      if (res.success && res.data && res.data.length > 0) {
        // filter records from current month
        const now = new Date();
        const thisMonthRecords = res.data.filter(r => {
          const d = new Date(r.date);
          return d.getMonth() === now.getMonth() && d.getFullYear() === now.getFullYear();
        });

        if (thisMonthRecords.length > 0) {
          let sumFat = 0, sumSnf = 0;
          thisMonthRecords.forEach(r => {
            sumFat += parseFloat(r.fat) || 0.0;
            sumSnf += parseFloat(r.snf) || 0.0;
          });
          const avgFat = sumFat / thisMonthRecords.length;
          const avgSnf = sumSnf / thisMonthRecords.length;
          
          const myFat = document.getElementById("myAvgFatVal");
          const mySnf = document.getElementById("myAvgSnfVal");
          if (myFat) myFat.innerText = `${avgFat.toFixed(2)}%`;
          if (mySnf) mySnf.innerText = `${avgSnf.toFixed(2)}%`;
        }
      }
    });
}



