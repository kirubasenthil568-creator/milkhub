// ==========================================
// API CONFIGURATION (LOCAL & PRODUCTION)
// ==========================================
// 1. Explicit override via window.MILK_HUB_API_URL if set
// 2. Local development: defaults to backend on http://127.0.0.1:5000
// 3. Unified full-stack deployment: uses current window.location.origin
// 4. Decoupled frontend hosting: set window.MILK_HUB_API_URL in your hosting HTML/config
const PRODUCTION_FALLBACK_URL = window.location.origin;
const isFile = window.location.protocol === "file:" || !window.location.hostname;
const isLocal = isFile || window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1";
const isStaticHost = window.location.hostname.endsWith(".github.io") || 
                     window.location.hostname.endsWith(".vercel.app") || 
                     window.location.hostname.endsWith(".netlify.app");

const API = window.MILK_HUB_API_URL
  ? window.MILK_HUB_API_URL
  : (isLocal
      ? (window.location.port === "5000" ? window.location.origin : "http://127.0.0.1:5000")
      : (isStaticHost ? PRODUCTION_FALLBACK_URL : window.location.origin));

// Global fetch interceptor: handles Session Expiration (401) and Rate Limiting (429)
const _originalFetch = window.fetch;
window.fetch = async function(...args) {
  if (typeof args[1] === "object" && args[1] !== null) {
    if (!args[1].credentials) {
      args[1].credentials = "include";
    }
  } else if (!args[1]) {
    args[1] = { credentials: "include" };
  }

  const response = await _originalFetch(...args);

  if (response.status === 401) {
    const urlStr = (args[0] || "").toString();
    const isAuthRoute = urlStr.includes("/login") || urlStr.includes("/user_login") || urlStr.includes("/author_login");
    const isIndexPage = window.location.pathname.endsWith("index.html") || window.location.pathname === "/" || window.location.pathname === "";

    if (!isAuthRoute && !isIndexPage) {
      localStorage.clear();
      sessionStorage.clear();
      alert("Session expired, please log in again.");
      window.location.href = "index.html";
    }
  } else if (response.status === 429) {
    try {
      const clone = response.clone();
      const errData = await clone.json();
      const retryAfter = response.headers.get("Retry-After");
      const msg = errData.error || "Too many attempts. Try again later.";
      alert(retryAfter ? `${msg} (Please retry in ${retryAfter}s)` : msg);
    } catch (e) {
      alert("Too many attempts. Try again later.");
    }
  }

  return response;
};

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
  fetch(`${API}/logout`, { method: "POST", credentials: "include" })
    .catch(() => {})
    .finally(() => {
      localStorage.clear();
      sessionStorage.clear();
      window.location.replace("index.html");
    });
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
  const q = $("milkSearch").value.toLowerCase().trim();
  renderMilk(
    milkCache.filter(r =>
      formatDate(r.date).toLowerCase().includes(q) ||
      safeText(r.date).toLowerCase().includes(q) ||
      safeText(r.shift).toLowerCase().includes(q)
    )
  );
}

function searchFeed() {
  const q = $("feedSearch").value.toLowerCase().trim();
  renderFeed(
    feedCache.filter(r =>
      formatDate(r.date).toLowerCase().includes(q) ||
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
        ? data.map(u => {
          const animCount = Number(u.animal_count || 0);
          const animBadge = `
            <button type="button" class="btn-outline" style="padding:3px 9px; font-size:0.75rem; border-radius:12px; font-weight:600; background:#f0fdf4; color:#15803d; border-color:#bbf7d0; cursor:pointer; display:inline-flex; align-items:center; gap:5px;" onclick="viewMemberAnimals('${u.user_id}')" title="Click to view animal profiles for Member ${u.user_id}">
              <i class="fa-solid fa-cow"></i> ${animCount} ${animCount === 1 ? 'Animal' : 'Animals'}
            </button>
          `;
          return `
          <tr>
            <td>
              <span style="font-weight:700; color:#1e40af; cursor:pointer;" onclick="viewMemberAnimals('${u.user_id}')" title="View animal profiles for Member ${u.user_id}">${safeText(u.user_id)}</span>
            </td>
            <td>
              <span style="display:inline-flex; align-items:center; justify-content:center; width:40px; height:40px; border-radius:4px; vertical-align:middle; border:1px dashed var(--border); font-family:monospace; font-size:0.65rem; font-weight:700; color:#1e40af;" title="Member ID">${safeText(u.user_id)}</span>
            </td>
            <td>${safeText(u.login_id)}</td>
            <td>
              <span style="font-weight:600; cursor:pointer;" onclick="viewMemberAnimals('${u.user_id}')" title="View animal profiles for ${escapeHtml(u.user_name)}">${safeText(u.user_name)}</span>
            </td>
            <td>${animBadge}</td>
            <td>${safeText(u.phone)}</td>
            <td>${safeText(u.aadhar_no || "—")}</td>
            <td>${safeText(u.bank_account_no || "—")}</td>
            <td>${safeText(u.ifsc_code || "—")}</td>
            <td>${safeText(u.bank_name || "—")}</td>
            <td>${safeText(u.rfid_tag || "—")}</td>
            <td>
              <div style="display:flex; gap:6px; flex-wrap:wrap;">
                <button type="button" class="btn-outline" style="padding:4px 8px; font-size:0.75rem;" onclick="openEditUserModal('${u.user_id}', '${escapeHtml(u.user_name)}', '${u.phone}', '${u.aadhar_no || ''}', '${u.bank_account_no || ''}', '${u.ifsc_code || ''}', '${u.bank_name || ''}', '${u.rfid_tag || ''}')">
                  <i class="fa-solid fa-pen"></i> Edit
                </button>
                <button type="button" class="btn-outline" style="padding:4px 8px; font-size:0.75rem; border-color:#d97706; color:#d97706;" onclick="adminResetFarmerPassword('${u.user_id}')" title="Reset password">
                  <i class="fa-solid fa-key"></i> Reset Pwd
                </button>
                <button type="button" class="btn-outline" style="padding:4px 8px; font-size:0.75rem; border-color:#8b5cf6; color:#8b5cf6;" onclick="printQrCard('${u.user_id}', '${escapeHtml(u.user_name)}')">
                  <i class="fa-solid fa-qrcode"></i> Card
                </button>
                <button type="button" class="btn-outline" style="padding:4px 8px; font-size:0.75rem; border-color:#059669; color:#059669;" onclick="viewMemberAnimals('${u.user_id}')" title="View animal profiles">
                  <i class="fa-solid fa-cow"></i> Animals
                </button>
              </div>
            </td>
          </tr>
        `;
        }).join("")
        : "<tr><td colspan='13'>No users found</td></tr>";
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

  // Trigger live validation (async, non-blocking)
  if (fat > 0 || qty > 0) validateAmcuEntry().catch(() => {});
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
  const alertsRow = document.getElementById("amcuValidationRow");
  const alertsBox = document.getElementById("amcuValidationAlerts");
  if (alertsRow) alertsRow.style.display = "none";
  if (alertsBox) alertsBox.innerHTML = "";
}


async function saveAmcuRecord() {
  // Run soft validation to show inline alerts without blocking saving
  if (typeof validateAmcuEntry === "function") {
    validateAmcuEntry().catch(() => {});
  }

  const author_id = localStorage.getItem("author_id");
  const date = $("amcuDate").value;
  const user_id = $("amcuUserId").value.trim();
  const shift = $("amcuShift").value;

  const clrElem = $("amcuClr");
  const clr = clrElem && clrElem.value !== "" ? parseFloat(clrElem.value) : null;

  const quantity = parseFloat($("amcuQuantity").value);
  const fat = $("amcuFat") && $("amcuFat").value !== "" ? parseFloat($("amcuFat").value) : null;
  const snf = $("amcuSnf") && $("amcuSnf").value !== "" ? parseFloat($("amcuSnf").value) : null;
  const per_litre = parseFloat($("amcuRate").value) || 0.0;
  const total_amount = parseFloat($("amcuTotal").value) || 0.0;
  const milk_type = $("amcuMilkType") ? $("amcuMilkType").value : "Cow";

  const urea = $("amcuUrea") ? $("amcuUrea").value : "Negative";
  const starch = $("amcuStarch") ? $("amcuStarch").value : "Negative";
  const detergent = $("amcuDetergent") ? $("amcuDetergent").value : "Negative";
  const water = $("amcuWater") ? parseFloat($("amcuWater").value) || 0.0 : 0.0;

  if (!author_id || !user_id || isNaN(quantity) || quantity <= 0 || !date) {
    alert("Please fill Date, User ID, and a valid Quantity (> 0).");
    return;
  }

  const payload = {
    author_id,
    date,
    user_id,
    shift,
    milk_type,
    quantity,
    clr: clr !== null && !isNaN(clr) ? clr : null,
    fat: fat !== null && !isNaN(fat) ? fat : null,
    snf: snf !== null && !isNaN(snf) ? snf : null,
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
        if (d.record_id || d.id) {
          window.lastAmcuRecordId = d.record_id || d.id;
        }
        alert(d.message);

        // Fetch and reload the history table from the database
        loadRecentAmcu();

        const chkSlip = document.getElementById("chkSlip");
        if (chkSlip && chkSlip.checked && (d.record_id || d.id)) {
          downloadReceipt(d.record_id || d.id);
        }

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
        window.lastAmcuRecordId = res.data[0].id;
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
        clearFeedForm();
        if (typeof loadRecentFeed === "function") loadRecentFeed();
      } else {
        alert(d.message || "Failed to save Feed record.");
      }
    })
    .catch(() => alert("Error saving Feed record."));
}

function loadRecentFeed() {
  const authorId = localStorage.getItem("author_id");
  if (!authorId) return;

  const tbody = document.getElementById("feedHistoryTable");
  if (!tbody) return;

  fetch(`${API}/get_recent_feed/${encodeURIComponent(authorId)}`, { credentials: "include" })
    .then(res => res.json())
    .then(res => {
      if (!tbody) return;
      if (res.success && Array.isArray(res.data) && res.data.length > 0) {
        tbody.innerHTML = res.data.map(r => {
          const qty = r.quantity !== undefined && r.quantity !== null ? Number(r.quantity).toFixed(2) : "0.00";
          const amt = r.amount !== undefined && r.amount !== null ? Number(r.amount).toFixed(2) : "0.00";
          const orderBadge = r.is_order
            ? `<span class="badge" style="background:#dcfce7; color:#166534; font-size:0.7rem; font-weight:700; padding:2px 6px; border-radius:4px; margin-left:6px;"><i class="fa-solid fa-circle-check"></i> Approved Order #${r.request_id || ''}</span>`
            : `<span class="badge" style="background:#f1f5f9; color:#475569; font-size:0.7rem; font-weight:600; padding:2px 6px; border-radius:4px; margin-left:6px;">Direct Entry</span>`;
          return `
            <tr>
              <td>${escapeHtml(r.time || "--")}</td>
              <td><strong>${escapeHtml(r.user_id || "--")}</strong></td>
              <td>${escapeHtml(r.user_name || "--")}</td>
              <td><strong>${escapeHtml(r.feed_type || "--")}</strong>${orderBadge}</td>
              <td><strong>${qty}</strong> Bags</td>
              <td><strong style="color:#0f766e;">₹${amt}</strong></td>
              <td>
                <button type="button" class="btn-outline" style="padding: 4px 8px; font-size: 0.75rem;" onclick="downloadGstInvoice(${r.id})">
                  <i class="fa-solid fa-file-pdf"></i> GST Invoice
                </button>
              </td>
            </tr>
          `;
        }).join("");
      } else {
        tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding:16px; color:#94a3b8;">No recent feed sales or approved orders recorded.</td></tr>`;
      }
    })
    .catch(err => {
      console.error("Error loading recent feed entries:", err);
      if (tbody) {
        tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding:16px; color:#ef4444;">Error loading recent feed records.</td></tr>`;
      }
    });
}
window.loadRecentFeed = loadRecentFeed;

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

  // Manage active tab button styling
  const tabBtnMap = {
    "profileSettings": "tabBtnProfile",
    "feedSettings": "tabBtnFeed",
    "hardwareSettings": "tabBtnHardware"
  };
  document.querySelectorAll(".settings-nav-tab").forEach(btn => {
    btn.classList.remove("active-settings-tab");
  });
  if (tabBtnMap[tabId]) {
    const activeBtn = document.getElementById(tabBtnMap[tabId]);
    if (activeBtn) activeBtn.classList.add("active-settings-tab");
  }

  if (tabId === "feedSettings") {
    loadFeedTypes();
  }
  if (tabId === "profileSettings") {
    loadCenterSettings();
  }
  if (tabId === "hardwareSettings") {
    loadHardwareSettingsTab();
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

  // Manage hardware polling when entering/leaving AMCU
  if (id === "amcu") {
    if (typeof startAmcuHardwarePolling === "function") {
      startAmcuHardwarePolling();
    }
  }

  // default to profile tab if entering settings without a specified tab
  if (id === "authorSettings") {
    if (!window.activeSettingsTabRequested) {
      showSettingsTab("profileSettings");
    }
    window.activeSettingsTabRequested = null;
  }

  if (id === "authorUsersSection" || id === "authorProfilesSection") {
    loadNavAuthorUsers();
    fetchNextNavUserId();
    if (typeof populateAuthorAnimalMemberFilter === "function") {
      populateAuthorAnimalMemberFilter();
    }
    if (typeof fetchAuthorCattleCount === "function") {
      fetchAuthorCattleCount();
    }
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
    if (typeof checkPendingFeedOrdersBadge === "function") {
      checkPendingFeedOrdersBadge();
    }
    if (typeof loadRecentFeed === "function") {
      loadRecentFeed();
    }
  }

  if (id === "rate" || id === "rateTrendsSection") {
    loadRateChart();
    loadAuthorRateTrends();
  }

  if (id === "authorAiInsightsSection") {
    loadAuthorAiInsights();
  }

  if (id === "authorPassbookSection") {
    initAuthorPassbook();
  }

  if (id === "payment") {
    if (typeof loadMemberSearch === "function") {
      loadMemberSearch();
    }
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
  const termsEl = document.getElementById("terms_accepted");
  const marketingEl = document.getElementById("marketing_consent");
  const terms_accepted = termsEl ? termsEl.checked : false;
  const marketing_consent = marketingEl ? marketingEl.checked : false;

  if (!author_name || !milk_center_name || !email || !phone || !password) {
    alert("Please fill all fields");
    return;
  }

  if (!terms_accepted) {
    alert("Please agree to the Terms & Conditions and acknowledge the Privacy Policy to continue.");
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
      password: password,
      terms_accepted: terms_accepted,
      terms_version: "1.0",
      privacy_version: "1.0",
      marketing_consent: marketing_consent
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
  const fromEl = document.getElementById("payFromDate");
  const toEl = document.getElementById("payToDate");
  const userEl = document.getElementById("payUserId");

  const fromDate = fromEl ? fromEl.value : "";
  const toDate = toEl ? toEl.value : "";
  const userId = userEl ? userEl.value.trim() : "";

  showSection("authorPassbookSection");
  initAuthorPassbook();
  if (typeof switchPortalTab === "function") {
    switchPortalTab("settlement");
  }

  if (fromDate) {
    const pbFrom = document.getElementById("authorPassbookFromDate");
    if (pbFrom) pbFrom.value = fromDate;
  }
  if (toDate) {
    const pbTo = document.getElementById("authorPassbookToDate");
    if (pbTo) pbTo.value = toDate;
  }
  if (userId) {
    const pbUser = document.getElementById("authorPassbookSupplierSelect");
    if (pbUser) pbUser.value = userId;
  }
  loadAuthorPassbook();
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

  const uid = localStorage.getItem("user_id");
  if (!uid) return;

  if (id === "milkSection") loadMilkRecords();
  if (id === "feedSection") {
    loadFeedDetails();
    if (typeof loadFarmerFeedTypes === "function") loadFarmerFeedTypes();
    if (typeof loadFarmerFeedOrders === "function") loadFarmerFeedOrders();
  }
  if (id === "userDisputesSection") loadUserDisputes();
  if (id === "passbookSection") {
    if (typeof switchPassbookSubTab === "function") {
      switchPassbookSubTab("passbook");
    } else {
      loadFarmerPassbook();
    }
  }
  if (id === "aiInsightsSection") loadFarmerInsights();
  if (id === "userAnimalsSection") {
    loadFarmerAnimals();
  }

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

    // Fetch and render Today's Milk Records
    fetch(`${API}/get_milk_records/${uid}?author_id=${authorId}`)
      .then(res => res.json())
      .then(res => {
        const data = (res.success && Array.isArray(res.data)) ? res.data : [];
        const localDate = new Date();
        const year = localDate.getFullYear();
        const month = String(localDate.getMonth() + 1).padStart(2, '0');
        const day = String(localDate.getDate()).padStart(2, '0');
        const todayStr = `${year}-${month}-${day}`;
        
        const todayData = data.filter(r => formatDate(r.date) === todayStr);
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
                <td>${safeText(r.per_litre ?? r.price_per_litre)}</td>
                <td>${safeText(r.total_amount)}</td>
              </tr>
            `).join("");
          }
        }
      })
      .catch(() => {
        const t = $("todayMilkTable");
        if (t) t.innerHTML = "<tr><td colspan='7'>No records for today.</td></tr>";
      });

    // Fetch and render Today's Feed Purchases
    fetch(`${API}/get_feed_details/${uid}?author_id=${authorId}`)
      .then(res => res.json())
      .then(res => {
        const data = res.success ? res.data : [];
        const localDate = new Date();
        const year = localDate.getFullYear();
        const month = String(localDate.getMonth() + 1).padStart(2, '0');
        const day = String(localDate.getDate()).padStart(2, '0');
        const todayStr = `${year}-${month}-${day}`;

        const todayData = data.filter(r => formatDate(r.date) === todayStr);
        const t = $("todayFeedTable");
        if (t) {
          if (!todayData.length) {
            t.innerHTML = "<tr><td colspan='3'>No purchases today.</td></tr>";
          } else {
            t.innerHTML = todayData.map(r => `
              <tr>
                <td>${safeText(r.feed_type)}</td>
                <td>${safeText(r.quantity)}</td>
                <td>${safeText(r.amount)}</td>
              </tr>
            `).join("");
          }
        }
      })
      .catch(() => {
        const t = $("todayFeedTable");
        if (t) t.innerHTML = "<tr><td colspan='3'>No purchases today.</td></tr>";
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
  if (!document.getElementById("homeSection") && document.getElementById("milkSection") && localStorage.getItem("user_id")) {
    showUserSection("milkSection");
  }
});

function loadWeeklyReport() {
  const fromDate = document.getElementById("fromDate").value;
  const toDate = document.getElementById("toDate").value;
  const userId = localStorage.getItem("user_id");

  if (!fromDate || !toDate) {
    alert("Please select both dates");
    return;
  }
  if (fromDate > toDate) {
    alert("From date cannot be later than To date.");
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
  if (fromDate > toDate) {
    alert("From date cannot be later than To date.");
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
   CENTRAL DISPUTE INBOX (ADMINISTRATOR)
============================================================ */
let adminDisputesCache = [];
let currentAdminDisputeFilter = "all";

function loadAdminDisputes() {
  const authorId = localStorage.getItem("author_id");
  if (!authorId) return;

  const tbody = document.getElementById("disputesTbody");
  if (!tbody) return;
  tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px;"><i class="fa-solid fa-spinner fa-spin"></i> Loading dispute inbox...</td></tr>';

  fetch(`${API}/get_disputes?author_id=${authorId}`)
    .then(res => res.json())
    .then(res => {
      if (res.success && Array.isArray(res.data)) {
        adminDisputesCache = res.data;
        updateAdminDisputeKPIs();
        renderAdminDisputes();
      } else {
        adminDisputesCache = [];
        updateAdminDisputeKPIs();
        tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; color:var(--muted); padding:20px;">No disputes on record.</td></tr>';
      }
    })
    .catch(() => {
      tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; color:var(--danger); padding:20px;">Failed to load disputes inbox.</td></tr>';
    });
}

function updateAdminDisputeKPIs() {
  const total = adminDisputesCache.length;
  const openCount = adminDisputesCache.filter(d => (d.status || "").toLowerCase() === "open").length;
  const resolvedCount = adminDisputesCache.filter(d => (d.status || "").toLowerCase() === "resolved").length;

  const totalEl = document.getElementById("adminDisputeTotalCount");
  const openEl = document.getElementById("adminDisputeOpenCount");
  const resolvedEl = document.getElementById("adminDisputeResolvedCount");
  const badgeOpen = document.getElementById("badgeFilterOpen");
  const badgeResolved = document.getElementById("badgeFilterResolved");

  if (totalEl) totalEl.innerText = total;
  if (openEl) openEl.innerText = openCount;
  if (resolvedEl) resolvedEl.innerText = resolvedCount;
  if (badgeOpen) badgeOpen.innerText = openCount;
  if (badgeResolved) badgeResolved.innerText = resolvedCount;
}

function filterAdminDisputes(filter) {
  currentAdminDisputeFilter = filter;
  const btnAll = document.getElementById("btnFilterAllDisputes");
  const btnOpen = document.getElementById("btnFilterOpenDisputes");
  const btnResolved = document.getElementById("btnFilterResolvedDisputes");

  if (btnAll) btnAll.className = filter === "all" ? "btn-primary" : "btn-outline";
  if (btnOpen) btnOpen.className = filter === "open" ? "btn-primary" : "btn-outline";
  if (btnResolved) btnResolved.className = filter === "resolved" ? "btn-primary" : "btn-outline";

  renderAdminDisputes();
}

function applyAdminDisputeSearch() {
  renderAdminDisputes();
}

function renderAdminDisputes() {
  const tbody = document.getElementById("disputesTbody");
  if (!tbody) return;

  const searchInput = document.getElementById("adminDisputeSearch");
  const query = searchInput ? searchInput.value.trim().toLowerCase() : "";

  let list = adminDisputesCache.filter(d => {
    const status = (d.status || "open").toLowerCase();
    if (currentAdminDisputeFilter !== "all" && status !== currentAdminDisputeFilter) {
      return false;
    }
    if (query) {
      const uId = String(d.user_id || "").toLowerCase();
      const uName = String(d.user_name || "").toLowerCase();
      const qText = String(d.query_text || "").toLowerCase();
      const resNote = String(d.resolution_note || "").toLowerCase();
      return uId.includes(query) || uName.includes(query) || qText.includes(query) || resNote.includes(query);
    }
    return true;
  });

  if (list.length === 0) {
    tbody.innerHTML = `<tr><td colspan="6" style="text-align:center; color:var(--muted); padding:24px;">No disputes found matching filter criteria.</td></tr>`;
    return;
  }

  tbody.innerHTML = list.map(d => {
    const recDateStr = d.record_date ? new Date(d.record_date).toLocaleDateString() : "-";
    const dispDateStr = d.created_at ? new Date(d.created_at).toLocaleDateString() : "-";
    const isOpen = (d.status || "").toLowerCase() === "open";
    
    const actionHTML = isOpen ? `
      <div style="display:flex; flex-direction:column; gap:6px;">
        <button type="button" class="btn-primary" style="background:#3182ce; border:none; padding:5px 10px; font-size:0.78rem;" onclick="openAdminResolveModal(${d.id})">
          <i class="fa-solid fa-stethoscope"></i> Investigate & Resolve
        </button>
      </div>
    ` : `
      <div style="font-size:0.8rem; color:#276749; background:#f0fff4; border:1px solid #c6f6d5; padding:6px 10px; border-radius:6px; line-height:1.4;">
        <strong><i class="fa-solid fa-circle-check"></i> Resolution Note:</strong>
        <div>${d.resolution_note || "Resolved"}</div>
        <div style="font-size:0.72rem; color:#718096; margin-top:3px;">Resolved: ${d.resolved_at ? new Date(d.resolved_at).toLocaleDateString() : "-"}</div>
      </div>
    `;

    return `
      <tr style="border-bottom:1px solid var(--border);">
        <td style="font-size:0.85rem; font-weight:600; color:#4a5568;">
          <i class="fa-regular fa-clock" style="color:#718096;"></i> ${dispDateStr}
        </td>
        <td>
          <div style="font-weight:bold; color:var(--dark);">${d.user_name || "Supplier"}</div>
          <div style="font-size:0.75rem; color:#718096; font-family:monospace;">ID: ${d.user_id}</div>
        </td>
        <td style="font-size:0.82rem; line-height:1.4;">
          <div style="font-weight:600; color:#2b6cb0;">${recDateStr} (${d.record_shift || "-"})</div>
          <div>Qty: <strong>${parseFloat(d.record_qty || 0).toFixed(1)} L</strong> | Amt: <strong>₹${parseFloat(d.record_amt || 0).toFixed(2)}</strong></div>
          <button type="button" class="btn-outline" style="font-size:0.72rem; padding:2px 6px; margin-top:3px;" onclick="openAuditTrailModal(${d.record_id})">
            <i class="fa-solid fa-clock-rotate-left"></i> View Edit Audit
          </button>
        </td>
        <td style="max-width:280px; font-size:0.82rem; color:#2d3748;">
          <div style="background:#fffaf0; border-left:3px solid #dd6b20; padding:6px 8px; border-radius:4px; font-style:italic;">
            "${d.query_text}"
          </div>
        </td>
        <td>
          <span class="badge" style="background:${isOpen ? '#feebc8' : '#c6f6d5'}; color:${isOpen ? '#c05621' : '#22543d'}; font-weight:600; font-size:0.75rem; padding:4px 8px; border-radius:4px;">
            ${isOpen ? 'PENDING REVIEW' : 'RESOLVED'}
          </span>
        </td>
        <td style="min-width:180px;">${actionHTML}</td>
      </tr>
    `;
  }).join("");
}

function openAdminResolveModal(disputeId) {
  const dispute = adminDisputesCache.find(d => d.id === disputeId);
  if (!dispute) return;

  const modal = document.getElementById("adminResolveDisputeModal");
  const detailsBox = document.getElementById("resolveModalDetails");
  const idInput = document.getElementById("resolveModalDisputeId");
  const noteTextarea = document.getElementById("adminResolveModalNote");

  if (!modal || !detailsBox) return;

  idInput.value = dispute.id;
  noteTextarea.value = "";

  const recDateStr = dispute.record_date ? new Date(dispute.record_date).toLocaleDateString() : "-";
  detailsBox.innerHTML = `
    <div><strong>Farmer:</strong> ${dispute.user_name} (${dispute.user_id})</div>
    <div><strong>Disputed Entry:</strong> Date: ${recDateStr} | Shift: ${dispute.record_shift} | Qty: ${parseFloat(dispute.record_qty || 0).toFixed(1)}L | Amt: ₹${parseFloat(dispute.record_amt || 0).toFixed(2)}</div>
    <div style="margin-top:6px; color:#c53030; background:#fff5f5; padding:6px; border-radius:4px;">
      <strong>Farmer Complaint:</strong> "${dispute.query_text}"
    </div>
  `;

  modal.style.display = "flex";
}

function closeAdminResolveModal() {
  const modal = document.getElementById("adminResolveDisputeModal");
  if (modal) modal.style.display = "none";
}

function applyResolutionPreset(text) {
  const noteTextarea = document.getElementById("adminResolveModalNote");
  if (noteTextarea) {
    noteTextarea.value = text;
    noteTextarea.focus();
  }
}

function submitAdminResolution() {
  const idInput = document.getElementById("resolveModalDisputeId");
  const noteTextarea = document.getElementById("adminResolveModalNote");
  const disputeId = idInput ? idInput.value : null;
  const resolution_note = noteTextarea ? noteTextarea.value.trim() : "";

  if (!disputeId) return alert("Invalid dispute ID.");
  if (!resolution_note) return alert("Please enter an official resolution note explaining how the dispute was addressed.");

  fetch(`${API}/resolve_dispute`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ dispute_id: disputeId, resolution_note })
  })
    .then(res => res.json())
    .then(data => {
      alert(data.message || "Dispute resolved successfully.");
      if (data.success) {
        closeAdminResolveModal();
        loadAdminDisputes();
      }
    })
    .catch(() => alert("Failed to resolve dispute."));
}

/* ============================================================
   USER (FARMER) DISPUTES & DIRECT RAISING HELPERS
============================================================ */
let userDisputesCache = [];
let currentUserDisputeFilter = "all";

function loadUserDisputes() {
  const userId = localStorage.getItem("user_id");
  if (!userId) return;

  const tbody = document.getElementById("userDisputesTbody");
  if (!tbody) return;
  tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:18px;"><i class="fa-solid fa-spinner fa-spin"></i> Loading your disputes...</td></tr>';

  fetch(`${API}/api/farmer/disputes`, { credentials: "include" })
    .then(res => res.json())
    .then(res => {
      if (res.success && Array.isArray(res.data)) {
        userDisputesCache = res.data;
        updateUserDisputeCounts();
        renderUserDisputes();
      } else {
        userDisputesCache = [];
        updateUserDisputeCounts();
        tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; color:var(--muted); padding:18px;">You have not raised any disputes yet.</td></tr>';
      }
    })
    .catch(() => {
      tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; color:var(--danger); padding:18px;">Failed to load disputes list.</td></tr>';
    });
}

function updateUserDisputeCounts() {
  const total = userDisputesCache.length;
  const openCount = userDisputesCache.filter(d => (d.status || "").toLowerCase() === "open").length;
  const resolvedCount = userDisputesCache.filter(d => (d.status || "").toLowerCase() === "resolved").length;

  const countAll = document.getElementById("userCountAll");
  const countOpen = document.getElementById("userCountOpen");
  const countResolved = document.getElementById("userCountResolved");

  if (countAll) countAll.innerText = total;
  if (countOpen) countOpen.innerText = openCount;
  if (countResolved) countResolved.innerText = resolvedCount;
}

function filterUserDisputes(filter) {
  currentUserDisputeFilter = filter;
  const btnAll = document.getElementById("btnUserFilterAll");
  const btnOpen = document.getElementById("btnUserFilterOpen");
  const btnResolved = document.getElementById("btnUserFilterResolved");

  if (btnAll) btnAll.className = filter === "all" ? "btn-primary" : "btn-outline";
  if (btnOpen) btnOpen.className = filter === "open" ? "btn-primary" : "btn-outline";
  if (btnResolved) btnResolved.className = filter === "resolved" ? "btn-primary" : "btn-outline";

  renderUserDisputes();
}

function renderUserDisputes() {
  const tbody = document.getElementById("userDisputesTbody");
  if (!tbody) return;

  const list = userDisputesCache.filter(d => {
    const status = (d.status || "open").toLowerCase();
    if (currentUserDisputeFilter !== "all" && status !== currentUserDisputeFilter) {
      return false;
    }
    return true;
  });

  if (list.length === 0) {
    tbody.innerHTML = `<tr><td colspan="6" style="text-align:center; color:var(--muted); padding:20px;">No dispute records under this filter.</td></tr>`;
    return;
  }

  tbody.innerHTML = list.map(d => {
    const recDateStr = d.record_date ? new Date(d.record_date).toLocaleDateString() : "-";
    const dispDateStr = d.created_at ? new Date(d.created_at).toLocaleDateString() : "-";
    const isResolved = (d.status || "").toLowerCase() === "resolved";

    return `
      <tr style="border-bottom:1px solid var(--border);">
        <td style="font-weight:600; color:#4a5568;"><i class="fa-regular fa-calendar"></i> ${dispDateStr}</td>
        <td>
          <div style="font-weight:600; color:#2b6cb0;">${recDateStr} (${d.record_shift || "-"})</div>
        </td>
        <td>
          <strong>${parseFloat(d.record_qty || 0).toFixed(1)} L</strong>
          <span style="color:#718096; font-size:0.8rem;"> | ₹${parseFloat(d.record_amt || 0).toFixed(2)}</span>
        </td>
        <td style="max-width:280px; font-size:0.82rem; line-height:1.4;">
          <div style="background:#fffaf0; border-left:3px solid #dd6b20; padding:6px 8px; border-radius:4px; font-style:italic;">
            "${d.query_text}"
          </div>
        </td>
        <td>
          <span class="badge" style="background:${isResolved ? '#c6f6d5' : '#feebc8'}; color:${isResolved ? '#22543d' : '#c05621'}; font-weight:600; font-size:0.75rem; padding:4px 8px; border-radius:4px;">
            ${isResolved ? 'RESOLVED' : 'PENDING REVIEW'}
          </span>
        </td>
        <td>
          ${isResolved ? `
            <div style="font-size:0.82rem; color:#22543d; background:#f0fff4; border:1px solid #c6f6d5; padding:6px 10px; border-radius:6px; line-height:1.4;">
              <strong><i class="fa-solid fa-circle-check"></i> Resolution Note:</strong>
              <div>${d.resolution_note || "-"}</div>
              <div style="font-size:0.7rem; color:#718096; margin-top:2px;">
                Verified: ${d.resolved_at ? new Date(d.resolved_at).toLocaleDateString() : "-"}
              </div>
            </div>
          ` : '<span style="color:var(--muted); font-size:0.8rem;"><i class="fa-solid fa-hourglass-half"></i> Under review by Dairy Admin</span>'}
        </td>
      </tr>
    `;
  }).join("");
}

function openFarmerDirectDisputeModal() {
  const selectCont = document.getElementById("disputeRecordSelectContainer");
  const staticBox = document.getElementById("disputeRecordStaticInfo");
  const selectEl = document.getElementById("disputeRecordIdSelect");
  const hiddenId = document.getElementById("disputeRecordId");
  const queryText = document.getElementById("disputeQueryText");

  if (selectCont) selectCont.style.display = "block";
  if (staticBox) staticBox.style.display = "none";
  if (hiddenId) hiddenId.value = "";
  if (queryText) queryText.value = "";

  if (selectEl) {
    selectEl.innerHTML = '<option value="">-- Loading recent milk deliveries... --</option>';
    
    // Check milkCache first or fetch
    if (Array.isArray(milkCache) && milkCache.length > 0) {
      populateDisputeSelectOptions(milkCache);
    } else {
      const uid = localStorage.getItem("user_id");
      const aid = localStorage.getItem("author_id") || "";
      fetch(`${API}/get_milk_records/${uid}?author_id=${aid}`)
        .then(res => res.json())
        .then(res => {
          const records = (res.success && Array.isArray(res.data)) ? res.data : [];
          populateDisputeSelectOptions(records);
        })
        .catch(() => {
          selectEl.innerHTML = '<option value="">-- Failed to load deliveries. Try again. --</option>';
        });
    }
  }

  const modal = document.getElementById("raiseDisputeModal");
  if (modal) modal.style.display = "flex";
}

function populateDisputeSelectOptions(records) {
  const selectEl = document.getElementById("disputeRecordIdSelect");
  if (!selectEl) return;

  if (!records || records.length === 0) {
    selectEl.innerHTML = '<option value="">-- No milk records found to dispute --</option>';
    return;
  }

  // Sort descending by date
  const sorted = [...records].slice(0, 30);
  selectEl.innerHTML = '<option value="">-- Select a milk entry to dispute --</option>' + sorted.map(r => {
    const dStr = r.date ? new Date(r.date).toLocaleDateString() : "-";
    const qty = parseFloat(r.quantity || 0).toFixed(1);
    const fat = parseFloat(r.fat || 0).toFixed(1);
    const amt = parseFloat(r.total_amount || 0).toFixed(2);
    return `<option value="${r.id}" data-date="${dStr}" data-shift="${r.shift}" data-qty="${qty}" data-amt="${amt}">
      ${dStr} (${r.shift}) - ${qty}L | FAT: ${fat}% | ₹${amt}
    </option>`;
  }).join("");
}

function onDisputeRecordSelectChange() {
  const selectEl = document.getElementById("disputeRecordIdSelect");
  const hiddenId = document.getElementById("disputeRecordId");
  if (selectEl && hiddenId) {
    hiddenId.value = selectEl.value;
  }
}

function openRaiseDisputeModal(recordId) {
  const selectCont = document.getElementById("disputeRecordSelectContainer");
  const staticBox = document.getElementById("disputeRecordStaticInfo");
  const hiddenId = document.getElementById("disputeRecordId");
  const queryText = document.getElementById("disputeQueryText");

  if (hiddenId) hiddenId.value = recordId;
  if (queryText) queryText.value = "";

  // Show static info box instead of dropdown if recordId is provided directly
  if (selectCont) selectCont.style.display = "none";
  if (staticBox) {
    staticBox.style.display = "block";
    const found = Array.isArray(milkCache) ? milkCache.find(r => r.id === recordId) : null;
    if (found) {
      const dStr = found.date ? new Date(found.date).toLocaleDateString() : "-";
      staticBox.innerHTML = `<strong>Selected Entry:</strong> ${safeText(dStr)} (${safeText(found.shift)}) - ${parseFloat(found.quantity || 0).toFixed(1)}L | FAT: ${safeText(found.fat)}% | ₹${parseFloat(found.total_amount || 0).toFixed(2)}`;
    } else {
      staticBox.innerHTML = `<strong>Record ID:</strong> #${safeText(recordId)}`;
    }
  }

  const modal = document.getElementById("raiseDisputeModal");
  if (modal) modal.style.display = "flex";
}

function closeRaiseDisputeModal() {
  const modal = document.getElementById("raiseDisputeModal");
  if (modal) modal.style.display = "none";
}

function submitDispute(event) {
  event.preventDefault();
  const hiddenId = document.getElementById("disputeRecordId");
  const selectEl = document.getElementById("disputeRecordIdSelect");
  const recordId = (hiddenId && hiddenId.value) || (selectEl && selectEl.value);
  const queryText = document.getElementById("disputeQueryText").value.trim();
  const userId = localStorage.getItem("user_id");
  const authorId = localStorage.getItem("author_id") || "";

  if (!recordId) return alert("Please select the milk entry you wish to dispute.");
  if (!queryText) return alert("Please specify the discrepancy details.");

  fetch(`${API}/api/farmer/create_dispute`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({
      record_id: recordId,
      user_id: userId,
      author_id: authorId,
      query_text: queryText
    })
  })
    .then(async res => {
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        alert(data.error || data.message || `Request failed with status ${res.status}`);
        return;
      }
      alert(data.message || data.error || "Dispute submitted.");
      if (data.success) {
        closeRaiseDisputeModal();
        loadUserDisputes();
      }
    })
    .catch((err) => {
      console.error("Submit dispute error:", err);
      alert("Failed to submit dispute. Check network connection.");
    });
}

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

  const modal = document.getElementById("auditTrailModal");
  if (modal) modal.style.display = "flex";
}

function closeAuditTrailModal() {
  const modal = document.getElementById("auditTrailModal");
  if (modal) modal.style.display = "none";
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
function openEditUserModal(userId, name, phone, aadhar, bankAcc, ifsc, bankName, rfid) {
  let realAadhar = aadhar;
  let realBankAcc = bankAcc;
  let realIfsc = ifsc;
  let realBankName = bankName;
  let realRfid = rfid;

  // Handle legacy calls with password as 4th parameter
  if (arguments.length >= 9) {
    realAadhar = arguments[4];
    realBankAcc = arguments[5];
    realIfsc = arguments[6];
    realBankName = arguments[7];
    realRfid = arguments[8];
  }

  document.getElementById("editUserIdField").value = userId || "";
  document.getElementById("editUserNameField").value = name || "";
  document.getElementById("editUserPhoneField").value = phone || "";
  document.getElementById("editUserRfidField").value = realRfid || "";
  document.getElementById("editUserAadharField").value = realAadhar || "";
  document.getElementById("editUserBankAccField").value = realBankAcc || "";
  document.getElementById("editUserIfscField").value = realIfsc || "";
  document.getElementById("editUserBankNameField").value = realBankName || "";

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
  const rfid_tag = document.getElementById("editUserRfidField").value.trim();
  let aadhar_no = document.getElementById("editUserAadharField").value.trim();
  let bank_account_no = document.getElementById("editUserBankAccField").value.trim();
  const ifsc_code = document.getElementById("editUserIfscField").value.trim().toUpperCase();
  const bank_name = document.getElementById("editUserBankNameField").value.trim();

  if (!author_id || !user_id || !name || !phone) {
    alert("Please fill all required fields (Name, Phone)");
    return;
  }

  // Prevent masked values from overwriting real database data
  if (aadhar_no.includes("•")) {
    aadhar_no = "";
  } else if (aadhar_no && !/^\d{12}$/.test(aadhar_no)) {
    alert("Aadhaar must be exactly 12 digits");
    return;
  }

  if (bank_account_no.includes("•")) {
    bank_account_no = "";
  } else if (bank_account_no && !/^\d{9,18}$/.test(bank_account_no)) {
    alert("Bank account number must be between 9 and 18 digits");
    return;
  }

  if (ifsc_code && !/^[A-Z]{4}0[A-Z0-9]{6}$/.test(ifsc_code)) {
    alert("Invalid IFSC code format (e.g. SBIN0001234)");
    return;
  }

  fetch(`${API}/update_user`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      author_id, user_id, name, phone,
      aadhar_no, bank_account_no, ifsc_code, bank_name, rfid_tag
    })
  })
    .then(res => res.json())
    .then(data => {
      alert(data.message || (data.success ? "Profile updated" : "Update failed"));
      if (data.success) {
        closeEditUserModal();
        if (typeof loadAuthorUsers === "function") loadAuthorUsers();
        if (typeof fetchNavAuthorUsers === "function") fetchNavAuthorUsers();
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
        tbody.innerHTML = data.feed_types.map(f => {
          const stock = f.stock_quantity !== undefined && f.stock_quantity !== null ? Number(f.stock_quantity) : 0;
          const price = f.unit_price !== undefined && f.unit_price !== null ? Number(f.unit_price) : 0.0;
          return `
          <tr>
            <td><strong>${escapeHtml(f.feed_name)}</strong></td>
            <td>${escapeHtml(f.feed_type)}</td>
            <td>
              <strong style="color:#0f766e; font-size:0.95rem;">₹${price.toFixed(2)}</strong>
            </td>
            <td>
              <span class="badge" style="background:${stock > 10 ? '#dcfce7' : stock > 0 ? '#fef3c7' : '#fee2e2'}; color:${stock > 10 ? '#166534' : stock > 0 ? '#92400e' : '#991b1b'}; padding:4px 8px; border-radius:6px; font-weight:700;">
                ${stock.toFixed(0)} Bags
              </span>
            </td>
            <td>
              <div style="display:inline-flex; gap:6px; align-items:center; flex-wrap:wrap;">
                <input type="number" id="feedStockInput_${f.id}" value="${stock.toFixed(0)}" min="0" step="1" title="Stock Bags" placeholder="Stock" style="width:75px; padding:4px 6px; font-size:0.82rem; border:1px solid #cbd5e1; border-radius:4px;" />
                <input type="number" id="feedPriceInput_${f.id}" value="${price.toFixed(2)}" min="0" step="0.01" title="Price per bag (₹)" placeholder="₹ Price" style="width:85px; padding:4px 6px; font-size:0.82rem; border:1px solid #cbd5e1; border-radius:4px;" />
                <button type="button" class="btn-primary" style="padding:4px 8px; font-size:0.75rem;" onclick="updateFeedStockQuick(${f.id})" title="Save updated stock and price">
                  <i class="fa-solid fa-check"></i> Save
                </button>
              </div>
            </td>
            <td>
              <button type="button" class="btn-outline" style="padding: 4px 8px; font-size: 0.75rem; border-color:#ef4444; color:#ef4444;" onclick="deleteFeedType(${f.id})">
                <i class="fa-solid fa-trash-can"></i> Delete
              </button>
            </td>
          </tr>
        `;
        }).join("");
      } else {
        tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; color:var(--muted);">No feed configurations found.</td></tr>';
      }
    })
    .catch(err => console.error("Error loading feed types:", err));
}

function updateFeedStockQuick(feedId) {
  const authorId = localStorage.getItem("author_id");
  if (!authorId) return;

  const stockInput = document.getElementById(`feedStockInput_${feedId}`);
  const priceInput = document.getElementById(`feedPriceInput_${feedId}`);
  if (!stockInput) return;

  const stockVal = parseFloat(stockInput.value);
  const priceVal = priceInput ? parseFloat(priceInput.value) : 0.0;
  if (isNaN(stockVal) || stockVal < 0) {
    alert("Please enter a valid stock quantity (0 or greater).");
    return;
  }
  if (isNaN(priceVal) || priceVal < 0) {
    alert("Please enter a valid price per bag (0 or greater).");
    return;
  }

  fetch(`${API}/update_feed_stock`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      author_id: authorId,
      feed_id: feedId,
      stock_quantity: stockVal,
      unit_price: priceVal
    })
  })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        alert(data.message || "Feed inventory updated successfully");
        loadFeedTypes();
        if (typeof loadFeedTypesDropdown === "function") loadFeedTypesDropdown();
      } else {
        alert(data.message || "Failed to update feed inventory");
      }
    })
    .catch(err => alert("Error updating stock"));
}

function addFeedTypeConfig() {
  const authorId = localStorage.getItem("author_id");
  const feedNameInput = document.getElementById("newFeedName");
  const feedTypeInput = document.getElementById("newFeedType");
  const feedPriceInput = document.getElementById("newFeedPrice");
  const feedStockInput = document.getElementById("newFeedStock");

  if (!authorId || !feedNameInput || !feedTypeInput) return;

  const feed_name = feedNameInput.value.trim();
  const feed_type = feedTypeInput.value.trim();
  const unit_price = feedPriceInput ? (parseFloat(feedPriceInput.value) || 0.0) : 0.0;
  const stock_quantity = feedStockInput ? (parseFloat(feedStockInput.value) || 0) : 100;

  if (!feed_name || !feed_type) {
    alert("Please fill in both Feed Name and Feed Category/Type");
    return;
  }

  fetch(`${API}/add_feed_type`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      author_id: authorId,
      feed_name,
      feed_type,
      stock_quantity,
      unit_price
    })
  })
    .then(res => res.json())
    .then(data => {
      alert(data.message);
      if (data.success) {
        feedNameInput.value = "";
        feedTypeInput.value = "";
        if (feedPriceInput) feedPriceInput.value = "";
        if (feedStockInput) feedStockInput.value = "";
        loadFeedTypes();
        if (typeof loadFeedTypesDropdown === "function") loadFeedTypesDropdown();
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
        if (typeof loadFeedTypesDropdown === "function") loadFeedTypesDropdown();
      }
    })
    .catch(err => alert("Failed to delete feed type."));
}

let cachedAuthorFeedTypes = [];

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
        cachedAuthorFeedTypes = data.feed_types;
        data.feed_types.forEach(f => {
          const optText = `${f.feed_name} (${f.feed_type})`;
          const stock = Number(f.stock_quantity || 0);
          const price = Number(f.unit_price || 0);
          const priceText = price > 0 ? ` - ₹${price.toFixed(2)}/bag` : "";
          const stockLabel = ` [Stock: ${stock.toFixed(0)} bags${priceText}]`;
          select.insertAdjacentHTML(
            'beforeend',
            `<option value="${escapeHtml(optText)}" data-price="${price}" data-stock="${stock}">${escapeHtml(optText + stockLabel)}</option>`
          );
        });
      }
    })
    .catch(err => console.error("Error loading feed types dropdown:", err));
}

function onAuthorFeedTypeChange() {
  const select = document.getElementById("feedType");
  const qtyInput = document.getElementById("feedQuantity");
  const amtInput = document.getElementById("feedAmount");
  if (!select) return;

  const opt = select.options[select.selectedIndex];
  if (!opt || !opt.value) return;

  const unitPrice = parseFloat(opt.getAttribute("data-price") || "0");
  const qty = qtyInput && qtyInput.value ? parseFloat(qtyInput.value) : 1;
  if (amtInput && unitPrice > 0) {
    amtInput.value = (qty * unitPrice).toFixed(2);
  }
}

function onAuthorFeedQtyChange() {
  const select = document.getElementById("feedType");
  const qtyInput = document.getElementById("feedQuantity");
  const amtInput = document.getElementById("feedAmount");
  if (!select || !qtyInput || !amtInput) return;

  const opt = select.options[select.selectedIndex];
  if (!opt || !opt.value) return;

  const unitPrice = parseFloat(opt.getAttribute("data-price") || "0");
  const qty = parseFloat(qtyInput.value || "0");
  if (unitPrice > 0) {
    amtInput.value = (qty * unitPrice).toFixed(2);
  }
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
      case "F9":
        e.preventDefault();
        printLastReceipt();
        return;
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

function printLastReceipt() {
  const authorId = localStorage.getItem("author_id");
  if (window.lastAmcuRecordId) {
    downloadReceipt(window.lastAmcuRecordId);
    return;
  }
  if (authorId) {
    fetch(`${API}/get_recent_amcu/${encodeURIComponent(authorId)}`)
      .then(res => res.json())
      .then(res => {
        if (res.success && res.data && res.data.length > 0) {
          window.lastAmcuRecordId = res.data[0].id;
          downloadReceipt(res.data[0].id);
        } else {
          alert("No milk collection receipt found for today. Record an entry first.");
        }
      })
      .catch(() => alert("No milk collection receipt found to print."));
  } else {
    alert("Please log in as an administrator first.");
  }
}
window.printLastReceipt = printLastReceipt;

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
  const ordersCard = document.getElementById("feedOrdersCard");
  const btnDirect = document.getElementById("btnFeedDirect");
  const btnOrders = document.getElementById("btnFeedOrders");
  const btnExcel = document.getElementById("btnFeedExcel");

  const setInactive = (btn) => {
    if (btn) {
      btn.style.background = "#e8eef9";
      btn.style.color = "#4b5563";
      btn.style.fontWeight = "500";
      btn.style.boxShadow = "none";
    }
  };
  const setActive = (btn) => {
    if (btn) {
      btn.style.background = "var(--accent)";
      btn.style.color = "#1f2937";
      btn.style.fontWeight = "600";
      btn.style.boxShadow = "0 4px 12px rgba(255, 193, 7, 0.2)";
    }
  };

  if (mode === 'orders') {
    if (ordersCard) ordersCard.style.display = "block";
    if (excelCard) excelCard.style.display = "none";
    if (directCard) directCard.style.display = "none";
    setActive(btnOrders);
    setInactive(btnDirect);
    setInactive(btnExcel);
    loadAdminFeedOrders();
  } else if (mode === 'excel') {
    if (ordersCard) ordersCard.style.display = "none";
    if (excelCard) excelCard.style.display = "block";
    if (directCard) directCard.style.display = "none";
    setActive(btnExcel);
    setInactive(btnDirect);
    setInactive(btnOrders);
  } else {
    if (ordersCard) ordersCard.style.display = "none";
    if (excelCard) excelCard.style.display = "none";
    if (directCard) directCard.style.display = "block";
    setActive(btnDirect);
    setInactive(btnExcel);
    setInactive(btnOrders);
    if (typeof loadRecentFeed === "function") loadRecentFeed();
  }
}

function switchPaymentMode(mode) {
  showSection("authorPassbookSection");
  initAuthorPassbook();
  if (mode === "report") {
    switchPortalTab("settlement");
  } else {
    switchPortalTab("ledger");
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

  fetch(`${API}/api/farmer/rate_chart?milk_type=${encodeURIComponent(milkType)}`, { credentials: "include" })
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

  // 1. Fetch farmer-scoped center benchmark averages
  fetch(`${API}/api/farmer/peer_averages`, { credentials: "include" })
    .then(res => res.json())
    .then(data => {
      if (data.success && data.benchmark) {
        const cowPeer = data.benchmark["Cow"] || { center_fat: 0.0, center_snf: 0.0 };
        const buffPeer = data.benchmark["Buffalo"] || { center_fat: 0.0, center_snf: 0.0 };
        
        // Load center averages into subtitle labels
        const pFat = document.getElementById("peerAvgFatVal");
        const pSnf = document.getElementById("peerAvgSnfVal");
        if (pFat) pFat.innerText = `Center Avg: Cow ${Number(cowPeer.center_fat || 0).toFixed(2)}% | Buff ${Number(buffPeer.center_fat || 0).toFixed(2)}%`;
        if (pSnf) pSnf.innerText = `Center Avg: Cow ${Number(cowPeer.center_snf || 0).toFixed(2)}% | Buff ${Number(buffPeer.center_snf || 0).toFixed(2)}%`;
      }
    })
    .catch(() => {});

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
        drawQualityTrendChart(res.data);
      }
    });
}



/* ============================================================
   VALIDATION ALERTS — soft warnings for AMCU entry
============================================================ */
async function validateAmcuEntry() {
  const fat = parseFloat(document.getElementById("amcuFat")?.value);
  const clr = parseFloat(document.getElementById("amcuClr")?.value);
  const snf = parseFloat(document.getElementById("amcuSnf")?.value);
  const qty = parseFloat(document.getElementById("amcuQuantity")?.value);
  const milkType = document.getElementById("amcuMilkType")?.value || "Cow";

  const alertsBox = document.getElementById("amcuValidationAlerts");
  const alertsRow = document.getElementById("amcuValidationRow");
  if (!alertsBox || !alertsRow) return true;

  const authorId = localStorage.getItem("author_id");
  const userId = document.getElementById("amcuUserId")?.value?.trim();
  const date = document.getElementById("amcuDate")?.value;
  const shift = document.getElementById("amcuShift")?.value;

  const payload = {
    author_id: authorId,
    user_id: userId,
    date: date,
    shift: shift,
    milk_type: milkType
  };
  if (!isNaN(fat)) payload.fat = fat;
  if (!isNaN(clr)) payload.clr = clr;
  if (!isNaN(snf)) payload.snf = snf;
  if (!isNaN(qty)) payload.quantity = qty;

  try {
    const res = await fetch(`${API}/validate_milk_entry`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    const data = await res.json();

    if (data.warnings && data.warnings.length > 0) {
      alertsRow.style.display = "";
      alertsBox.innerHTML = data.warnings.map(w => {
        const bg = w.severity === "error" ? "#fef2f2" : "#fffbeb";
        const border = w.severity === "error" ? "#fca5a5" : "#fcd34d";
        const icon = w.severity === "error" ? "⛔" : "⚠️";
        const color = w.severity === "error" ? "#991b1b" : "#92400e";
        return `<div style="background:${bg};border:1px solid ${border};border-radius:6px;padding:6px 10px;margin-bottom:4px;color:${color};">${icon} ${w.message}</div>`;
      }).join("");
      return !data.has_errors;  // block only on errors
    } else {
      alertsRow.style.display = "none";
      alertsBox.innerHTML = "";
      return true;
    }
  } catch (e) {
    return true;  // Don't block on network error
  }
}


/* ============================================================
   SERVER-SIDE RATE CALCULATION (with INC incentive)
============================================================ */
async function fetchServerRate(fat, snf, milkType, quantity) {
  const authorId = localStorage.getItem("author_id");
  if (!authorId) return null;

  try {
    const res = await fetch(`${API}/calculate_rate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ author_id: authorId, fat, snf, milk_type: milkType, quantity })
    });
    return await res.json();
  } catch (e) {
    console.warn("Server rate calc failed:", e);
    return null;
  }
}


/* ============================================================
   DAILY REGISTER
============================================================ */
let _regRecordsCache = [];

function loadDailyRegister() {
  const authorId = localStorage.getItem("author_id");
  const dateEl = document.getElementById("regDate");
  const shift = document.getElementById("regShift")?.value || "";
  const milkType = document.getElementById("regMilkType")?.value || "";
  const body = document.getElementById("regTableBody");
  const foot = document.getElementById("regTableFoot");
  const summaryEl = document.getElementById("regShiftSummary");
  const grandEl = document.getElementById("regGrandTotal");

  if (!dateEl || !authorId) return;

  // Default to today
  if (!dateEl.value) {
    const today = new Date();
    dateEl.value = today.toISOString().split("T")[0];
  }
  const date = dateEl.value;

  if (body) body.innerHTML = `<tr><td colspan="15" style="text-align:center;padding:20px;color:#64748b;">Loading...</td></tr>`;

  const params = new URLSearchParams({ author_id: authorId, date });
  if (shift) params.append("shift", shift);
  if (milkType) params.append("milk_type", milkType);

  fetch(`${API}/daily_register?${params}`)
    .then(r => r.json())
    .then(data => {
      if (!data.success) {
        if (body) body.innerHTML = `<tr><td colspan="15" style="text-align:center;padding:20px;color:#ef4444;">${safeText(data.message || "Error loading register")}</td></tr>`;
        return;
      }

      _regRecordsCache = data.records || [];
      renderRegisterTable(_regRecordsCache);

      // Shift summary cards
      if (summaryEl) {
        summaryEl.innerHTML = (data.shift_summaries || []).map(s => `
          <div style="background:#fff;border:1px solid #e2e8f0;border-radius:12px;padding:14px 18px;min-width:200px;flex:1;">
            <div style="font-weight:700;color:#1e3a8a;font-size:14px;margin-bottom:8px;">
              <i class="fa-solid fa-${s.shift === 'AM' ? 'sun' : 'moon'}"></i> ${s.shift === 'AM' ? 'Morning' : 'Evening'} Shift
            </div>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:4px;font-size:13px;color:#475569;">
              <span>Members: <strong>${s.member_count}</strong></span>
              <span>Qty: <strong>${s.total_qty} L</strong></span>
              <span>Avg FAT: <strong>${s.avg_fat}%</strong></span>
              <span>Avg SNF: <strong>${s.avg_snf}%</strong></span>
            </div>
            <div style="margin-top:8px;font-size:15px;font-weight:700;color:#059669;">₹${s.total_amount.toFixed(2)}</div>
          </div>
        `).join("");
      }

      // Grand total bar
      if (grandEl && data.grand_total) {
        const g = data.grand_total;
        grandEl.style.display = "";
        grandEl.innerHTML = `
          <div style="display:flex;gap:24px;flex-wrap:wrap;align-items:center;">
            <span><i class="fa-solid fa-users"></i> <strong>${g.member_count}</strong> Members</span>
            <span><i class="fa-solid fa-droplet"></i> Total Qty: <strong>${g.total_qty} L</strong></span>
            <span>Avg FAT: <strong>${g.avg_fat}%</strong></span>
            <span>Avg SNF: <strong>${g.avg_snf}%</strong></span>
            <span style="font-size:17px;font-weight:800;color:#fbbf24;">₹${g.total_amount.toFixed(2)}</span>
          </div>`;
      }
    })
    .catch(err => {
      if (body) body.innerHTML = `<tr><td colspan="15" style="text-align:center;padding:20px;color:#ef4444;">Failed to load register</td></tr>`;
    });
}

function renderRegisterTable(records) {
  const body = document.getElementById("regTableBody");
  if (!body) return;
  if (!records || records.length === 0) {
    body.innerHTML = `<tr><td colspan="15" style="text-align:center;padding:30px;color:#64748b;">No entries found for this date.</td></tr>`;
    return;
  }

  const statusBadge = s => {
    const colors = { Paid: "#059669", Pending: "#f59e0b", Processing: "#3b82f6" };
    const c = colors[s] || "#94a3b8";
    return `<span style="background:${c}20;color:${c};padding:2px 8px;border-radius:20px;font-size:11px;font-weight:600;">${s || "Pending"}</span>`;
  };

  body.innerHTML = records.map((r, i) => `
    <tr style="background:${i % 2 === 0 ? '#fff' : '#f8fafc'};">
      <td>${safeText(r.user_id)}</td>
      <td>${safeText(r.user_name)}</td>
      <td><span style="color:#8b5cf6;font-size:12px;">${safeText(r.collection_agent || "Direct")}</span></td>
      <td><span style="font-weight:600;color:${r.shift === 'AM' ? '#f59e0b' : '#8b5cf6'};">${safeText(r.shift)}</span></td>
      <td><span style="color:${r.milk_type === 'Cow' ? '#0ea5e9' : '#d97706'};font-weight:600;">${safeText(r.milk_type)}</span></td>
      <td style="text-align:right;">${parseFloat(r.quantity || 0).toFixed(2)}</td>
      <td style="text-align:right;">${parseFloat(r.fat || 0).toFixed(1)}</td>
      <td style="text-align:right;">${parseFloat(r.snf || 0).toFixed(2)}</td>
      <td style="text-align:right;">${r.clr !== null && r.clr !== undefined ? parseFloat(r.clr).toFixed(1) : "—"}</td>
      <td style="text-align:right;">${r.ts_value !== null && r.ts_value !== undefined ? parseFloat(r.ts_value).toFixed(3) : "—"}</td>
      <td style="text-align:right;">₹${parseFloat(r.per_litre || 0).toFixed(2)}</td>
      <td style="text-align:right;color:#059669;">${parseFloat(r.incentive_applied || 0) > 0 ? '+₹' + parseFloat(r.incentive_applied).toFixed(2) : "—"}</td>
      <td style="text-align:right;font-weight:700;color:#1e3a8a;">₹${parseFloat(r.total_amount || 0).toFixed(2)}</td>
      <td>${statusBadge(r.payment_status)}</td>
      <td>
        <a href="${API}/download_receipt/${r.user_id}/${r.id}" target="_blank"
          style="font-size:11px;color:#3b82f6;text-decoration:none;">
          <i class="fa-solid fa-receipt"></i>
        </a>
      </td>
    </tr>
  `).join("");
}

function filterRegisterTable() {
  const q = (document.getElementById("regSearch")?.value || "").toLowerCase();
  const filtered = q
    ? _regRecordsCache.filter(r =>
        (r.user_name || "").toLowerCase().includes(q) ||
        (r.user_id || "").toLowerCase().includes(q) ||
        (r.collection_agent || "").toLowerCase().includes(q)
      )
    : _regRecordsCache;
  renderRegisterTable(filtered);
}

function exportRegister(fmt) {
  const authorId = localStorage.getItem("author_id");
  const date = document.getElementById("regDate")?.value;
  const shift = document.getElementById("regShift")?.value || "";
  if (!authorId || !date) return alert("Please select a date first.");

  const params = new URLSearchParams({ author_id: authorId, date, format: fmt });
  if (shift) params.append("shift", shift);

  window.open(`${API}/export_register?${params}`, "_blank");
}


/* ============================================================
   MEMBER LEDGER
============================================================ */
let _selectedLedgerUserId = null;
let _memberSearchDebounce = null;

function loadMemberSearch() {
  // Pre-populate today as default date range (this month)
  const today = new Date();
  const firstOfMonth = new Date(today.getFullYear(), today.getMonth(), 1);
  const fromEl = document.getElementById("ledgerFromDate");
  const toEl = document.getElementById("ledgerToDate");
  if (fromEl && !fromEl.value) fromEl.value = firstOfMonth.toISOString().split("T")[0];
  if (toEl && !toEl.value) toEl.value = today.toISOString().split("T")[0];
}

function debounceSearchMembers() {
  clearTimeout(_memberSearchDebounce);
  _memberSearchDebounce = setTimeout(searchMembersForLedger, 300);
}

function searchMembersForLedger() {
  const authorId = localStorage.getItem("author_id");
  const q = document.getElementById("ledgerMemberSearch")?.value?.trim() || "";
  const dropdown = document.getElementById("memberDropdown");
  if (!authorId || !dropdown) return;

  if (q.length < 2) {
    dropdown.style.display = "none";
    return;
  }

  fetch(`${API}/search_members/${authorId}?q=${encodeURIComponent(q)}&limit=15`)
    .then(r => r.json())
    .then(data => {
      if (!data.success || !data.members.length) {
        dropdown.style.display = "none";
        return;
      }

      dropdown.innerHTML = data.members.map(m => `
        <div onclick="selectLedgerMember('${m.user_id}', '${escapeHtml(m.user_name)}')"
          style="padding:10px 14px;cursor:pointer;border-bottom:1px solid #f1f5f9;
            display:flex;align-items:center;gap:10px;transition:background 0.15s;"
          onmouseover="this.style.background='#f0f9ff'" onmouseout="this.style.background=''">
          <div style="width:32px;height:32px;border-radius:50%;background:#1e3a8a;color:#fff;
            display:flex;align-items:center;justify-content:center;font-weight:700;font-size:12px;">
            ${m.user_name ? m.user_name[0].toUpperCase() : "?"}
          </div>
          <div>
            <div style="font-weight:600;font-size:13px;color:#1e293b;">${safeText(m.user_name)}</div>
            <div style="font-size:11px;color:#64748b;">#${safeText(m.user_id)} &bull; ${safeText(m.phone || "")}
              ${m.collection_agent ? ` &bull; <span style="color:#8b5cf6;">${safeText(m.collection_agent)}</span>` : ""}
            </div>
          </div>
        </div>
      `).join("");
      dropdown.style.display = "block";
    })
    .catch(() => { dropdown.style.display = "none"; });
}

function selectLedgerMember(userId, userName) {
  _selectedLedgerUserId = userId;
  const searchEl = document.getElementById("ledgerMemberSearch");
  const dropdown = document.getElementById("memberDropdown");
  if (searchEl) searchEl.value = `${userName} (#${userId})`;
  if (dropdown) dropdown.style.display = "none";
}

function loadMemberLedger() {
  const authorId = localStorage.getItem("author_id");
  const userId = _selectedLedgerUserId;
  const fromDate = document.getElementById("ledgerFromDate")?.value || "";
  const toDate = document.getElementById("ledgerToDate")?.value || "";
  const tbody = document.getElementById("ledgerTableBody");
  const memberCard = document.getElementById("ledgerMemberCard");
  const summaryBar = document.getElementById("ledgerSummaryBar");

  if (!authorId || !userId) {
    alert("Please search and select a member first.");
    return;
  }

  if (tbody) tbody.innerHTML = `<tr><td colspan="13" style="text-align:center;padding:20px;color:#64748b;">Loading...</td></tr>`;

  const params = new URLSearchParams({ author_id: authorId });
  if (fromDate) params.append("from_date", fromDate);
  if (toDate) params.append("to_date", toDate);

  fetch(`${API}/member_ledger/${userId}?${params}`)
    .then(r => r.json())
    .then(data => {
      if (!data.success) {
        if (tbody) tbody.innerHTML = `<tr><td colspan="13" style="text-align:center;color:#ef4444;">${safeText(data.message)}</td></tr>`;
        return;
      }

      const m = data.member;
      // Member summary card
      if (memberCard) {
        memberCard.style.display = "";
        memberCard.innerHTML = `
          <div style="display:flex;flex-wrap:wrap;gap:16px;align-items:center;">
            <div style="width:48px;height:48px;border-radius:50%;background:#1e3a8a;color:#fff;
              display:flex;align-items:center;justify-content:center;font-size:20px;font-weight:700;">
              ${m.user_name ? m.user_name[0].toUpperCase() : "?"}
            </div>
            <div>
              <div style="font-weight:700;font-size:16px;color:#1e293b;">${safeText(m.user_name)}</div>
              <div style="font-size:12px;color:#64748b;">ID: ${safeText(m.user_id)} &bull; ${safeText(m.phone || "No phone")}
                ${m.collection_agent ? `&bull; Agent: <strong style="color:#8b5cf6;">${safeText(m.collection_agent)}</strong>` : ""}
              </div>
              <div style="font-size:12px;color:#64748b;margin-top:2px;">
                ${m.bank_name ? `Bank: ${safeText(m.bank_name)} (${safeText(m.bank_account_no || "")})` : "No bank details"}
              </div>
            </div>
          </div>
        `;
      }

      // Ledger rows
      if (tbody) {
        if (!data.ledger.length) {
          tbody.innerHTML = `<tr><td colspan="13" style="text-align:center;padding:30px;color:#64748b;">No records found.</td></tr>`;
        } else {
          tbody.innerHTML = data.ledger.map((e, i) => {
            const rowBg = e.type === "Feed" ? "#fef9f0" : (i % 2 === 0 ? "#fff" : "#f8fafc");
            const balColor = e.running_balance >= 0 ? "#059669" : "#ef4444";
            const statusBg = { Paid: "#059669", Pending: "#f59e0b", Processing: "#3b82f6" };
            const sc = statusBg[e.payment_status] || "#94a3b8";
            return `
              <tr style="background:${rowBg};">
                <td>${safeText(e.date)}</td>
                <td>${safeText(e.shift)}</td>
                <td>
                  <span style="padding:2px 8px;border-radius:12px;font-size:11px;font-weight:600;
                    background:${e.type === 'Feed' ? '#fef3c7' : '#dbeafe'};
                    color:${e.type === 'Feed' ? '#92400e' : '#1e40af'};">
                    ${safeText(e.type)}
                  </span>
                </td>
                <td>${safeText(e.milk_type)}</td>
                <td style="text-align:right;">${e.qty > 0 ? parseFloat(e.qty).toFixed(2) : "—"}</td>
                <td style="text-align:right;">${e.fat !== null ? parseFloat(e.fat).toFixed(1) : "—"}</td>
                <td style="text-align:right;">${e.snf !== null ? parseFloat(e.snf).toFixed(2) : "—"}</td>
                <td style="text-align:right;">${e.per_litre > 0 ? '₹' + parseFloat(e.per_litre).toFixed(2) : "—"}</td>
                <td style="text-align:right;color:#059669;font-weight:600;">${e.credit > 0 ? '+₹' + parseFloat(e.credit).toFixed(2) : "—"}</td>
                <td style="text-align:right;color:#ef4444;font-weight:600;">${e.debit > 0 ? '-₹' + parseFloat(e.debit).toFixed(2) : "—"}</td>
                <td style="text-align:right;font-weight:700;color:${balColor};">₹${parseFloat(e.running_balance).toFixed(2)}</td>
                <td>
                  ${e.payment_status && e.payment_status !== '-'
                    ? `<span style="background:${sc}20;color:${sc};padding:2px 8px;border-radius:20px;font-size:11px;font-weight:600;">${e.payment_status}</span>`
                    : "—"}
                </td>
                <td>
                  ${e.record_id
                    ? `<a href="${API}/download_receipt/${m.user_id}/${e.record_id}" target="_blank" style="font-size:11px;color:#3b82f6;text-decoration:none;"><i class="fa-solid fa-receipt"></i></a>`
                    : "—"}
                </td>
              </tr>`;
          }).join("");
        }
      }

      // Summary bar
      if (summaryBar && data.summary) {
        const s = data.summary;
        summaryBar.style.display = "";
        summaryBar.innerHTML = `
          <div style="display:flex;gap:16px;flex-wrap:wrap;padding:14px 18px;
            background:linear-gradient(135deg,#1e3a8a,#3b82f6);color:#fff;border-radius:12px;align-items:center;">
            <span><i class="fa-solid fa-circle-plus"></i> Total Credit: <strong>₹${parseFloat(s.total_credit).toFixed(2)}</strong></span>
            <span><i class="fa-solid fa-circle-minus"></i> Total Debit: <strong>₹${parseFloat(s.total_debit).toFixed(2)}</strong></span>
            <span style="font-size:16px;font-weight:800;color:#fbbf24;">
              <i class="fa-solid fa-wallet"></i> Net Payable: ₹${parseFloat(s.net_payable).toFixed(2)}
            </span>
          </div>`;
      }
    })
    .catch(err => {
      if (tbody) tbody.innerHTML = `<tr><td colspan="13" style="text-align:center;color:#ef4444;">Failed to load ledger</td></tr>`;
    });
}


/* ============================================================
   AGENT ROLLUP
============================================================ */
function loadAgentRollup() {
  const authorId = localStorage.getItem("author_id");
  const fromEl = document.getElementById("rollupFromDate");
  const toEl = document.getElementById("rollupToDate");
  const shift = document.getElementById("rollupShift")?.value || "";
  const tbody = document.getElementById("rollupTableBody");

  if (!authorId || !tbody) return;

  // Default dates: current month
  if (fromEl && !fromEl.value) {
    const today = new Date();
    fromEl.value = new Date(today.getFullYear(), today.getMonth(), 1).toISOString().split("T")[0];
  }
  if (toEl && !toEl.value) {
    toEl.value = new Date().toISOString().split("T")[0];
  }

  const fromDate = fromEl?.value;
  const toDate = toEl?.value;
  if (!fromDate || !toDate) return;

  tbody.innerHTML = `<tr><td colspan="8" style="text-align:center;padding:20px;color:#64748b;">Loading...</td></tr>`;

  const params = new URLSearchParams({ author_id: authorId, from_date: fromDate, to_date: toDate });
  if (shift) params.append("shift", shift);

  fetch(`${API}/agent_rollup?${params}`)
    .then(r => r.json())
    .then(data => {
      if (!data.success) {
        tbody.innerHTML = `<tr><td colspan="8" style="text-align:center;color:#ef4444;">${safeText(data.message || "Error")}</td></tr>`;
        return;
      }
      if (!data.data.length) {
        tbody.innerHTML = `<tr><td colspan="8" style="text-align:center;padding:30px;color:#64748b;">No data found for the selected range.</td></tr>`;
        return;
      }

      tbody.innerHTML = data.data.map((r, i) => `
        <tr style="background:${i % 2 === 0 ? '#fff' : '#f8fafc'};">
          <td style="font-weight:600;color:#8b5cf6;">
            <i class="fa-solid fa-sitemap" style="margin-right:6px;"></i>${safeText(r.agent_name)}
          </td>
          <td style="text-align:center;">${r.member_count}</td>
          <td style="text-align:center;">${r.entry_count}</td>
          <td>
            <span style="color:${r.milk_type === 'Cow' ? '#0ea5e9' : '#d97706'};font-weight:600;">${safeText(r.milk_type)}</span>
          </td>
          <td style="text-align:right;">${parseFloat(r.total_qty).toFixed(2)} L</td>
          <td style="text-align:right;">${parseFloat(r.avg_fat).toFixed(2)}%</td>
          <td style="text-align:right;">${parseFloat(r.avg_snf).toFixed(2)}%</td>
          <td style="text-align:right;font-weight:700;color:#1e3a8a;">₹${parseFloat(r.total_amount).toFixed(2)}</td>
        </tr>
      `).join("");
    })
    .catch(() => {
      tbody.innerHTML = `<tr><td colspan="8" style="text-align:center;color:#ef4444;">Failed to load rollup data</td></tr>`;
    });
}


/* ============================================================
   AGENT FIELD IN EDIT USER MODAL
   — populate and save collection_agent via /update_user_agent
============================================================ */
// Patch openEditUserModal to also accept & populate agent field
const _origOpenEditUser = typeof openEditUserModal === "function" ? openEditUserModal : null;

function openEditUserModalWithAgent(userId, name, phone, password, aadhar, bankAcc, ifsc, bankName, rfid, agent) {
  // Call original
  if (_origOpenEditUser) _origOpenEditUser(userId, name, phone, password, aadhar, bankAcc, ifsc, bankName, rfid);
  const agentField = document.getElementById("editUserAgentField");
  if (agentField) agentField.value = agent || "";
}

// Override submitUserEdit to also send agent update
const _origSubmitUserEdit = typeof submitUserEdit === "function" ? submitUserEdit : null;

async function submitUserEdit(e) {
  if (_origSubmitUserEdit) _origSubmitUserEdit.call(this, e);
  // Also update agent separately
  const authorId = localStorage.getItem("author_id");
  const userId = document.getElementById("editUserIdField")?.value;
  const agent = document.getElementById("editUserAgentField")?.value?.trim() || "";
  if (authorId && userId) {
    try {
      await fetch(`${API}/update_user_agent`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ author_id: authorId, user_id: userId, collection_agent: agent })
      });
    } catch (e) { /* silent */ }
  }
}

// Close member dropdown on outside click
document.addEventListener("click", (e) => {
  const dropdown = document.getElementById("memberDropdown");
  const searchBox = document.getElementById("ledgerMemberSearch");
  if (dropdown && !dropdown.contains(e.target) && e.target !== searchBox) {
    dropdown.style.display = "none";
  }
});

// ==========================================
// FARMER AI INSIGHTS
// ==========================================
function loadFarmerInsights() {
  const loading = document.getElementById("aiInsightsLoading");
  const content = document.getElementById("aiInsightsContent");
  
  if (loading) loading.style.display = "block";
  if (content) content.style.display = "none";

  fetch(`${API}/api/farmer/insights`, { credentials: "include" })
    .then(res => res.json())
    .then(data => {
      if (loading) loading.style.display = "none";
      if (content) content.style.display = "block";
      
      if (data.success) {
        document.getElementById("aiAvgFat").innerText = (data.stats.avg_fat || 0).toFixed(2) + "%";
        document.getElementById("aiAvgQty").innerText = (data.stats.avg_qty || 0).toFixed(2) + " L";
        document.getElementById("aiEarnings").innerText = "₹" + (data.stats.total_earnings_30d || 0).toFixed(2);
        
        document.getElementById("aiAdvisoryText").innerText = data.ai_advisory || "No advisory available at this time.";
        document.getElementById("aiInsightText").innerText = data.ai_insight || "No earnings insight available at this time.";
      } else {
        document.getElementById("aiAdvisoryText").innerText = "Could not load insights.";
        document.getElementById("aiInsightText").innerText = "Error: " + (data.error || data.message || "Unknown");
      }
      loadSlabGap();
    })
    .catch(err => {
      console.error(err);
      if (loading) loading.style.display = "none";
      if (content) content.style.display = "block";
      document.getElementById("aiAdvisoryText").innerText = "Network error loading insights.";
      document.getElementById("aiInsightText").innerText = "Network error.";
      loadSlabGap();
    });
}

// ==========================================
// SLAB-GAP INDICATOR
// ==========================================
function loadSlabGap(milkType = "Cow") {
  const headlineEl = document.getElementById("slabGapHeadline");
  const descEl = document.getElementById("slabGapDescription");
  if (!headlineEl) return;

  const uid = localStorage.getItem("user_id") || "";
  const aid = localStorage.getItem("author_id") || "";

  fetch(`${API}/api/farmer/slab-gap?milk_type=${encodeURIComponent(milkType)}&user_id=${encodeURIComponent(uid)}&author_id=${encodeURIComponent(aid)}`, {
    credentials: "include"
  })
    .then(res => res.json())
    .then(res => {
      if (!res.success) {
        headlineEl.innerText = "No rate chart data";
        if (descEl) descEl.innerText = res.error || "Rate chart or delivery records are not yet configured for this center.";
        return;
      }

      const cr = (res.current_rate || 0).toFixed(2);
      const curFat = (res.avg_fat || 0).toFixed(2);
      const curSnf = (res.avg_snf || 0).toFixed(2);
      const dailyL = (res.avg_daily_litres || 0).toFixed(1);

      const elCur = document.getElementById("sgCurrentRate");
      const elFat = document.getElementById("sgAvgFat");
      const elSnf = document.getElementById("sgAvgSnf");
      const elL = document.getElementById("sgDailyLitres");
      if (elCur) elCur.innerText = cr;
      if (elFat) elFat.innerText = curFat;
      if (elSnf) elSnf.innerText = curSnf;
      if (elL) elL.innerText = dailyL;

      const estGain = (res.est_monthly_gain || 0).toFixed(2);
      const snfGap = res.snf_gap;
      const fatGap = res.fat_gap;

      if (res.is_continuous) {
        // Continuous pricing formula (kg-fat * fat)
        const stepGain = (res.step_01_fat_gain || (res.current_rate ? res.current_rate * 0.025 : 0.8)).toFixed(2);
        headlineEl.innerHTML = `Each <span style="color:#10b981;">+0.1% FAT</span> &rarr; <span style="color:#10b981;">+₹${stepGain}/L</span> <span style="font-size:0.9rem; font-weight:500; color:var(--dark);">(≈ ₹${estGain}/month)</span>`;
        if (descEl) {
          descEl.innerText = `Estimate: Your center follows continuous FAT pricing. Every +0.1% increase in milk solids yields ~₹${stepGain}/L extra for your daily ${dailyL} L intake.`;
        }
      } else if (snfGap && snfGap.need) {
        // Slabs with discrete SNF jump
        const need = snfGap.need.toFixed(1);
        const gain = snfGap.gain_per_litre.toFixed(2);
        headlineEl.innerHTML = `<span style="color:#10b981;">+${need} SNF</span> &rarr; <span style="color:#10b981;">+₹${gain}/L</span> <span style="font-size:0.9rem; font-weight:500; color:var(--dark);">(≈ ₹${estGain}/month)</span>`;
        if (descEl) {
          descEl.innerText = `Estimate: Raising your SNF from ${curSnf}% to ${(parseFloat(curSnf) + parseFloat(need)).toFixed(2)}% crosses into the next payment slab, adding ~₹${estGain} to your monthly payout.`;
        }
      } else if (fatGap && fatGap.need) {
        // Slabs with discrete FAT jump
        const need = fatGap.need.toFixed(1);
        const gain = fatGap.gain_per_litre.toFixed(2);
        headlineEl.innerHTML = `<span style="color:#10b981;">+${need}% FAT</span> &rarr; <span style="color:#10b981;">+₹${gain}/L</span> <span style="font-size:0.9rem; font-weight:500; color:var(--dark);">(≈ ₹${estGain}/month)</span>`;
        if (descEl) {
          descEl.innerText = `Estimate: Improving your herd nutrition by +${need}% FAT advances your rate into the next slab, generating an extra ~₹${gain}/L (≈ ₹${estGain}/month).`;
        }
      } else {
        headlineEl.innerHTML = `<span style="color:#10b981;">Optimal Tier Achieved</span> (₹${cr}/L)`;
        if (descEl) {
          descEl.innerText = `Estimate: Your deliveries are already performing in the highest active incentive bracket for ${res.milk_type} milk.`;
        }
      }
    })
    .catch(err => {
      console.warn("Could not load slab gap:", err);
      if (headlineEl) headlineEl.innerText = "Slab gap indicator unavailable";
    });
}

// ==========================================
// DIGITAL PASSBOOK & STATEMENT
// ==========================================
let currentPassbookFrom = "";
let currentPassbookTo = "";

function initPassbookMonthPicker() {
  const fromEl = document.getElementById("passbookFromDate");
  const toEl = document.getElementById("passbookToDate");
  const now = new Date();
  const yyyy = now.getFullYear();
  const mm = String(now.getMonth() + 1).padStart(2, "0");
  const dd = String(now.getDate()).padStart(2, "0");

  if (fromEl && !fromEl.value) {
    fromEl.value = `${yyyy}-${mm}-01`;
  }
  if (toEl && !toEl.value) {
    toEl.value = `${yyyy}-${mm}-${dd}`;
  }

  // Fallback for legacy picker
  const picker = document.getElementById("passbookMonthPicker");
  if (picker && !picker.value) {
    picker.value = `${yyyy}-${mm}`;
  }
}

function onPassbookMonthChange() {
  loadFarmerPassbook();
}

function getPassbookDateRange() {
  initPassbookMonthPicker();
  const fromEl = document.getElementById("passbookFromDate");
  const toEl = document.getElementById("passbookToDate");

  if (fromEl && toEl && fromEl.value && toEl.value) {
    return {
      from: fromEl.value,
      to: toEl.value
    };
  }

  const picker = document.getElementById("passbookMonthPicker");
  if (picker && picker.value) {
    const [yyyy, mm] = picker.value.split("-").map(Number);
    const lastDay = new Date(yyyy, mm, 0).getDate();
    return {
      from: `${yyyy}-${String(mm).padStart(2, "0")}-01`,
      to: `${yyyy}-${String(mm).padStart(2, "0")}-${String(lastDay).padStart(2, "0")}`
    };
  }

  const now = new Date();
  const yyyy = now.getFullYear();
  const mm = String(now.getMonth() + 1).padStart(2, "0");
  const dd = String(now.getDate()).padStart(2, "0");
  return {
    from: `${yyyy}-${mm}-01`,
    to: `${yyyy}-${mm}-${dd}`
  };
}

let _passbookReqSeq = 0;
let _activePassbookSubTab = "passbook";
let _latestPayoutId = null;

function formatINR(val) {
  const num = Number(val);
  const safe = isNaN(num) ? 0 : num;
  const formatted = Math.abs(safe).toLocaleString("en-IN", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  });
  return (safe < 0 ? "-₹" : "₹") + formatted;
}

function formatDateDMY(raw) {
  if (!raw) return "—";
  const s = String(raw).trim();
  const isoMatch = s.match(/^(\d{4})-(\d{2})-(\d{2})/);
  if (isoMatch) return `${isoMatch[3]}-${isoMatch[2]}-${isoMatch[1]}`;
  const dmyMatch = s.match(/^(\d{2})-(\d{2})-(\d{4})/);
  if (dmyMatch) return `${dmyMatch[1]}-${dmyMatch[2]}-${dmyMatch[3]}`;
  return s;
}

function maskBankLast4(acct) {
  if (!acct || acct === "Not Provided" || acct === "--") return acct || "--";
  const cleaned = String(acct).trim();
  if (cleaned.startsWith("••••")) return cleaned;
  const alnum = cleaned.replace(/[^a-zA-Z0-9]/g, "");
  if (!alnum) return "--";
  return "••••" + (alnum.length > 4 ? alnum.slice(-4) : alnum);
}

function switchPassbookSubTab(tabName) {
  _activePassbookSubTab = tabName || "passbook";
  const tabMap = {
    passbook: { btn: "pbTabBtnPassbook", panel: "pbSubTabPassbook" },
    payments: { btn: "pbTabBtnPayments", panel: "pbSubTabPayments" },
    advance: { btn: "pbTabBtnAdvance", panel: "pbSubTabAdvance" },
    advanceHistory: { btn: "pbTabBtnAdvHistory", panel: "pbSubTabAdvanceHistory" }
  };

  Object.keys(tabMap).forEach(key => {
    const cfg = tabMap[key];
    const btn = document.getElementById(cfg.btn);
    const panel = document.getElementById(cfg.panel);
    const isActive = key === _activePassbookSubTab;
    if (btn) {
      btn.classList.toggle("active", isActive);
      btn.setAttribute("aria-selected", isActive ? "true" : "false");
    }
    if (panel) {
      panel.classList.toggle("pb-is-hidden", !isActive);
    }
  });

  if (_activePassbookSubTab === "passbook") {
    loadFarmerPassbook();
  } else if (_activePassbookSubTab === "payments") {
    loadFarmerPayments();
  } else if (_activePassbookSubTab === "advance") {
    loadFarmerAdvanceEligibility();
  } else if (_activePassbookSubTab === "advanceHistory") {
    loadFarmerCashAdvances();
  }
}
window.switchPassbookSubTab = switchPassbookSubTab;

function refreshActivePassbookTab() {
  switchPassbookSubTab(_activePassbookSubTab);
}
window.refreshActivePassbookTab = refreshActivePassbookTab;

function downloadLatestPayoutReceipt() {
  if (!_latestPayoutId) return;
  downloadFarmerPayoutReceipt(_latestPayoutId);
}
window.downloadLatestPayoutReceipt = downloadLatestPayoutReceipt;

function downloadFarmerPayoutReceipt(payoutId) {
  if (!payoutId) return;
  const uid = localStorage.getItem("user_id") || "";
  const aid = localStorage.getItem("author_id") || "";
  const url = `${API}/api/farmer/payments/${encodeURIComponent(payoutId)}/receipt?user_id=${encodeURIComponent(uid)}&author_id=${encodeURIComponent(aid)}`;
  fetch(url, { credentials: "include" })
    .then(res => {
      if (!res.ok) throw new Error("Could not download payout receipt");
      return res.blob();
    })
    .then(blob => {
      const objUrl = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = objUrl;
      a.download = `Payout_Receipt_${payoutId}.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(objUrl);
    })
    .catch(() => {
      const errBanner = document.getElementById("pbPassbookErrorBanner");
      if (errBanner) {
        errBanner.textContent = "Failed to download payout receipt. Please try again.";
        errBanner.classList.remove("pb-is-hidden");
      }
    });
}
window.downloadFarmerPayoutReceipt = downloadFarmerPayoutReceipt;

function loadFarmerPassbook() {
  const reqId = ++_passbookReqSeq;
  const range = getPassbookDateRange();
  const tbody = document.getElementById("passbookTableBody");
  const errBanner = document.getElementById("pbPassbookErrorBanner");
  const latestBody = document.getElementById("pbLatestPaymentBody");
  const latestReceiptBtn = document.getElementById("pbLatestReceiptBtn");

  if (errBanner) errBanner.classList.add("pb-is-hidden");

  if (range.from && range.to && range.from > range.to) {
    if (errBanner) {
      errBanner.textContent = "Invalid date range: From date cannot be later than To date.";
      errBanner.classList.remove("pb-is-hidden");
    }
    if (tbody) {
      tbody.innerHTML = `<tr><td colspan="5" style="text-align:center; padding:24px; color:#dc2626;"><i class="fa-solid fa-triangle-exclamation"></i> Invalid date range: From date cannot be later than To date.</td></tr>`;
    }
    return;
  }

  currentPassbookFrom = range.from;
  currentPassbookTo = range.to;

  if (tbody) {
    tbody.innerHTML = `<tr><td colspan="5" style="text-align:center; padding:30px; color:#64748b;"><i class="fa-solid fa-spinner fa-spin"></i> Loading passbook entries...</td></tr>`;
  }
  if (latestBody) {
    latestBody.innerHTML = `<div class="pb-state-text"><i class="fa-solid fa-spinner fa-spin"></i> Loading latest payment...</div>`;
  }
  if (latestReceiptBtn) latestReceiptBtn.classList.add("pb-is-hidden");

  fetch(`${API}/api/farmer/passbook?from=${encodeURIComponent(range.from)}&to=${encodeURIComponent(range.to)}`, {
    credentials: "include"
  })
    .then(res => res.json())
    .then(data => {
      if (reqId !== _passbookReqSeq) return;
      if (!data.success) {
        const msg = data.error || "Unauthorized";
        if (errBanner) {
          errBanner.textContent = `Error loading passbook: ${msg}`;
          errBanner.classList.remove("pb-is-hidden");
        }
        if (tbody) {
          tbody.innerHTML = `<tr><td colspan="5" style="text-align:center; padding:30px; color:#ef4444;"><i class="fa-solid fa-triangle-exclamation"></i> Error loading passbook: ${safeText(msg)}</td></tr>`;
        }
        if (latestBody) {
          latestBody.innerHTML = `<div class="pb-state-text pb-text-red">Could not load latest payment.</div>`;
        }
        return;
      }

      // Update KPI widgets with -₹1,075.00 formatting
      const openEl = document.getElementById("pbOpeningBal");
      const credEl = document.getElementById("pbTotalCredits");
      const debEl = document.getElementById("pbTotalDebits");
      const closeEl = document.getElementById("pbClosingBal");
      const closeCard = document.getElementById("pbClosingCard");
      const closeLabel = document.getElementById("pbClosingLabel");

      const openingVal = Number(data.opening_balance || 0);
      const milkCredVal = Number(data.milk_total !== undefined ? data.milk_total : (data.total_credit || 0));
      const debitVal = Number(data.total_debit || 0);
      const closingVal = Number(data.closing_balance || 0);

      if (openEl) openEl.innerText = formatINR(openingVal);
      if (credEl) credEl.innerText = formatINR(milkCredVal);
      if (debEl) debEl.innerText = formatINR(debitVal);
      if (closeEl) closeEl.innerText = formatINR(closingVal);

      if (closingVal < 0) {
        if (closeLabel) {
          closeLabel.innerText = "Amount You Owe";
          closeLabel.classList.add("pb-kpi-label-owe");
        }
        if (closeCard) closeCard.classList.add("pb-kpi-card-owe");
        if (closeEl) closeEl.classList.add("pb-kpi-val-owe");
      } else {
        if (closeLabel) {
          closeLabel.innerText = "Closing Balance";
          closeLabel.classList.remove("pb-kpi-label-owe");
        }
        if (closeCard) closeCard.classList.remove("pb-kpi-card-owe");
        if (closeEl) closeEl.classList.remove("pb-kpi-val-owe");
      }

      // Update Bank Details (masked last 4 digits only)
      const bank = data.bank_details || {};
      const elBankName = document.getElementById("pbBankName");
      const elAccNo = document.getElementById("pbAccountNo");
      const elIfsc = document.getElementById("pbIfscCode");
      if (elBankName) elBankName.innerText = bank.bank_name || "Not Configured";
      if (elAccNo) elAccNo.innerText = maskBankLast4(bank.account_no);
      if (elIfsc) elIfsc.innerText = bank.ifsc || "--";

      // Update Latest Payment card
      const lp = data.last_received_payment;
      const sched = data.payment_schedule || {};
      _latestPayoutId = (lp && lp.payout_id) ? lp.payout_id : null;

      if (latestBody) {
        if (lp && Number(lp.amount) > 0) {
          const litresStr = (lp.milk_litres !== null && lp.milk_litres !== undefined) ? `${Number(lp.milk_litres).toFixed(2)} L` : "—";
          const milkAmtStr = (lp.milk_amount !== null && lp.milk_amount !== undefined) ? formatINR(lp.milk_amount) : "—";
          const dedStr = (lp.deductions !== null && lp.deductions !== undefined) ? formatINR(lp.deductions) : "—";
          const cycleStr = lp.billing_cycle ? safeText(lp.billing_cycle) : "—";
          const acctLast4 = maskBankLast4(lp.bank_last4 || bank.account_no);
          const utrStr = (lp.utr && lp.utr !== "-") ? safeText(lp.utr) : "—";

          latestBody.innerHTML = `
            <div class="pb-latest-amount">${formatINR(lp.amount)}</div>
            <div class="pb-latest-grid">
              <div><span class="pb-latest-label">Paid Date</span><span class="pb-latest-val">${safeText(formatDateDMY(lp.date))}</span></div>
              <div><span class="pb-latest-label">Billing Cycle</span><span class="pb-latest-val">${cycleStr}</span></div>
              <div><span class="pb-latest-label">Milk Litres</span><span class="pb-latest-val">${litresStr}</span></div>
              <div><span class="pb-latest-label">Milk Amount</span><span class="pb-latest-val pb-text-green">${milkAmtStr}</span></div>
              <div><span class="pb-latest-label">Deductions</span><span class="pb-latest-val pb-text-red">${dedStr}</span></div>
              <div><span class="pb-latest-label">Bank Account</span><span class="pb-latest-val pb-font-mono">${safeText(acctLast4)}</span></div>
              <div style="grid-column: 1 / -1;"><span class="pb-latest-label">UTR / Reference</span><span class="pb-latest-val pb-font-mono">${utrStr}</span></div>
            </div>
          `;
          if (latestReceiptBtn) {
            if (_latestPayoutId) {
              latestReceiptBtn.classList.remove("pb-is-hidden");
            } else {
              latestReceiptBtn.classList.add("pb-is-hidden");
            }
          }
        } else {
          const nextDateStr = sched.next_payout_date_iso
            ? formatDateDMY(sched.next_payout_date_iso)
            : (sched.next_payout_date ? formatDateDMY(sched.next_payout_date) : "—");
          latestBody.innerHTML = `
            <div class="pb-no-payment-box">
              <div class="pb-no-payment-title">No payment yet</div>
              <div>Next payout date: <strong>${safeText(nextDateStr)}</strong></div>
            </div>
          `;
          if (latestReceiptBtn) latestReceiptBtn.classList.add("pb-is-hidden");
        }
      }

      renderFarmerPassbookRows(data.rows || []);
    })
    .catch(err => {
      console.error("Passbook fetch error:", err);
      if (errBanner) {
        errBanner.textContent = "Network error loading passbook. Please try again.";
        errBanner.classList.remove("pb-is-hidden");
      }
      if (tbody) {
        tbody.innerHTML = `<tr><td colspan="5" style="text-align:center; padding:30px; color:#ef4444;"><i class="fa-solid fa-triangle-exclamation"></i> Network error loading passbook.</td></tr>`;
      }
      if (latestBody) {
        latestBody.innerHTML = `<div class="pb-state-text pb-text-red">Network error loading latest payment.</div>`;
      }
    });
}

function loadFarmerPayments() {
  const tbody = document.getElementById("farmerPaymentsTableBody");
  const errBanner = document.getElementById("pbPaymentsErrorBanner");
  if (!tbody) return;
  if (errBanner) errBanner.classList.add("pb-is-hidden");

  tbody.innerHTML = `<tr><td colspan="7" class="pb-loading-cell"><i class="fa-solid fa-spinner fa-spin"></i> Loading payment history...</td></tr>`;

  const uid = localStorage.getItem("user_id") || "";
  const aid = localStorage.getItem("author_id") || "";
  fetch(`${API}/api/farmer/payments?user_id=${encodeURIComponent(uid)}&author_id=${encodeURIComponent(aid)}`, {
    credentials: "include"
  })
    .then(res => res.json())
    .then(res => {
      if (!res.success || !Array.isArray(res.data)) {
        const msg = res.error || "Could not load payment history.";
        if (errBanner) {
          errBanner.textContent = msg;
          errBanner.classList.remove("pb-is-hidden");
        }
        tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding:20px; color:#ef4444;">${safeText(msg)}</td></tr>`;
        return;
      }

      if (res.data.length === 0) {
        tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding:24px; color:#64748b;">No payments recorded yet.</td></tr>`;
        return;
      }

      tbody.innerHTML = res.data.map(p => {
        const milkAmt = (p.milk_amount !== null && p.milk_amount !== undefined) ? formatINR(p.milk_amount) : "—";
        const dedAmt = (p.deductions !== null && p.deductions !== undefined) ? formatINR(p.deductions) : "—";
        const netPaid = formatINR(p.net_paid || 0);
        const statusText = (p.status || "Paid").toUpperCase();
        const badgeCls = statusText === "PAID" ? "pb-badge-paid" : (statusText === "PENDING" ? "pb-badge-pending" : "pb-badge-neutral");

        return `
          <tr>
            <td style="white-space:nowrap;">${safeText(formatDateDMY(p.paid_date))}</td>
            <td style="white-space:nowrap;">${safeText(p.billing_cycle || "—")}</td>
            <td class="pb-num pb-text-green">${milkAmt}</td>
            <td class="pb-num pb-text-red">${dedAmt}</td>
            <td class="pb-num"><strong>${netPaid}</strong></td>
            <td class="pb-font-mono">${safeText(p.utr || "—")}</td>
            <td><span class="pb-status-badge ${badgeCls}">${safeText(p.status || "Paid")}</span></td>
          </tr>
        `;
      }).join("");
    })
    .catch(() => {
      if (errBanner) {
        errBanner.textContent = "Network error loading payment history.";
        errBanner.classList.remove("pb-is-hidden");
      }
      tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding:20px; color:#ef4444;">Network error loading payment history.</td></tr>`;
    });
}
window.loadFarmerPayments = loadFarmerPayments;

function renderFarmerPassbookRows(rows) {
  const tbody = document.getElementById("passbookTableBody");
  if (!tbody) return;

  if (!rows || rows.length === 0) {
    tbody.innerHTML = `<tr><td colspan="5" style="text-align:center; padding:30px; color:#64748b;">No transactions found for this period.</td></tr>`;
    return;
  }

  let html = "";
  rows.forEach(r => {
    const isOpening = r.type === "OPENING";
    const isCredit = Number(r.credit) > 0;
    const isDebit = Number(r.debit) > 0;

    let rowBg = "";
    if (isOpening) rowBg = "background:#f8fafc; font-weight:600;";
    else if (r.type === "PAYOUT") rowBg = "background:#fefce8;";

    let typeBadge = "";
    if (r.type === "MILK") {
      typeBadge = `<span style="display:inline-block; padding:2px 8px; border-radius:12px; font-size:0.75rem; font-weight:600; background:#dcfce7; color:#15803d; margin-right:6px;"><i class="fa-solid fa-droplet"></i> MILK</span>`;
    } else if (r.type === "FEED") {
      typeBadge = `<span style="display:inline-block; padding:2px 8px; border-radius:12px; font-size:0.75rem; font-weight:600; background:#fee2e2; color:#b91c1c; margin-right:6px;"><i class="fa-solid fa-wheat-awn"></i> FEED</span>`;
    } else if (r.type === "ADVANCE") {
      typeBadge = `<span style="display:inline-block; padding:2px 8px; border-radius:12px; font-size:0.75rem; font-weight:600; background:#fef3c7; color:#92400e; margin-right:6px;"><i class="fa-solid fa-hand-holding-dollar"></i> ADVANCE</span>`;
    } else if (r.type === "PAYOUT") {
      typeBadge = `<span style="display:inline-block; padding:2px 8px; border-radius:12px; font-size:0.75rem; font-weight:600; background:#fef08a; color:#854d0e; margin-right:6px;"><i class="fa-solid fa-building-columns"></i> SETTLED</span>`;
    } else if (isOpening) {
      typeBadge = `<span style="display:inline-block; padding:2px 8px; border-radius:12px; font-size:0.75rem; font-weight:600; background:#e2e8f0; color:#334155; margin-right:6px;"><i class="fa-solid fa-scale-balanced"></i> OPENING</span>`;
    }

    const creditStr = isCredit ? `<span style="color:#15803d; font-weight:600;">${formatINR(r.credit)}</span>` : `<span style="color:#94a3b8;">-</span>`;
    const debitStr = isDebit ? `<span style="color:#b91c1c; font-weight:600;">${formatINR(r.debit)}</span>` : `<span style="color:#94a3b8;">-</span>`;
    const balVal = Number(r.balance || 0);
    const balColor = balVal >= 0 ? "#1d4ed8" : "#dc2626";

    html += `
      <tr style="${rowBg} border-bottom:1px solid #f1f5f9;">
        <td style="padding:10px 14px; white-space:nowrap; color:#475569;">${safeText(formatDateDMY(r.date))}</td>
        <td style="padding:10px 14px; color:#1e293b;">${typeBadge}${safeText(r.description)}</td>
        <td style="padding:10px 14px; text-align:right; white-space:nowrap;">${creditStr}</td>
        <td style="padding:10px 14px; text-align:right; white-space:nowrap;">${debitStr}</td>
        <td style="padding:10px 14px; text-align:right; white-space:nowrap; font-weight:700; color:${balColor};">${formatINR(balVal)}</td>
      </tr>
    `;
  });

  tbody.innerHTML = html;
}

function downloadPassbookPDF() {
  const range = getPassbookDateRange();
  const pdfUrl = `${API}/api/farmer/passbook/pdf?from=${encodeURIComponent(range.from)}&to=${encodeURIComponent(range.to)}`;
  
  // Use fetch with credentials to trigger download
  fetch(pdfUrl, { credentials: "include" })
    .then(res => {
      if (!res.ok) throw new Error("Could not generate PDF");
      return res.blob();
    })
    .then(blob => {
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `Passbook_${range.from}_to_${range.to}.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
    })
    .catch(err => {
      console.error(err);
      alert("Failed to download Passbook statement. Please ensure you are logged in.");
    });
}

function downloadMonthlyStatementPDF() {
  const range = getPassbookDateRange();
  let month = range.from ? range.from.substring(0, 7) : "";
  if (!month) {
    const now = new Date();
    month = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}`;
  }

  const aid = localStorage.getItem("author_id") || "";
  const uid = localStorage.getItem("user_id") || "";
  const statementUrl = `${API}/api/farmer/statement?month=${encodeURIComponent(month)}&from=${encodeURIComponent(range.from)}&to=${encodeURIComponent(range.to)}&author_id=${encodeURIComponent(aid)}&user_id=${encodeURIComponent(uid)}`;

  fetch(statementUrl, { credentials: "include" })
    .then(res => {
      if (!res.ok) throw new Error("Could not generate statement PDF");
      return res.blob();
    })
    .then(blob => {
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `Statement_${uid}_${range.from}_to_${range.to}.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
    })
    .catch(err => {
      console.error(err);
      alert("Failed to download statement PDF. Please ensure records exist for this period.");
    });
}

function openCertificateModal() {
  const modal = document.getElementById("certificateModal");
  if (!modal) return;
  const now = new Date();
  const toStr = now.toISOString().split("T")[0];
  const fromD = new Date();
  fromD.setDate(now.getDate() - 90);
  const fromStr = fromD.toISOString().split("T")[0];

  const inFrom = document.getElementById("certFromDate");
  const inTo = document.getElementById("certToDate");
  if (inFrom && !inFrom.value) inFrom.value = fromStr;
  if (inTo && !inTo.value) inTo.value = toStr;

  const resBox = document.getElementById("certResultBox");
  if (resBox) resBox.style.display = "none";
  modal.style.display = "flex";
}

function closeCertificateModal() {
  const modal = document.getElementById("certificateModal");
  if (modal) modal.style.display = "none";
}

function submitGenerateCertificate() {
  const inFrom = document.getElementById("certFromDate")?.value;
  const inTo = document.getElementById("certToDate")?.value;
  const aid = localStorage.getItem("author_id") || "";
  const uid = localStorage.getItem("user_id") || "";
  const btn = document.getElementById("btnIssueCert");

  if (!inFrom || !inTo) {
    alert("Please select both start and end date for the supply certificate.");
    return;
  }

  if (btn) {
    btn.disabled = true;
    btn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Issuing...`;
  }

  fetch(`${API}/api/farmer/certificates`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({
      period_from: inFrom,
      period_to: inTo,
      author_id: aid,
      user_id: uid
    })
  })
    .then(res => res.json())
    .then(data => {
      if (btn) {
        btn.disabled = false;
        btn.innerHTML = `<i class="fa-solid fa-check"></i> Issue & Download`;
      }
      if (!data.success) {
        alert(data.error || "Failed to generate supply certificate.");
        return;
      }

      const resBox = document.getElementById("certResultBox");
      const codeEl = document.getElementById("certResultCode");
      const dlLink = document.getElementById("certDownloadLink");

      if (resBox && codeEl && dlLink) {
        codeEl.innerText = `Code: ${data.cert_code} (${data.total_litres} L • ₹${data.total_earnings})`;
        dlLink.href = `${API}${data.pdf_url}`;
        resBox.style.display = "block";
      }

      // Automatically trigger download of generated certificate PDF
      window.open(`${API}${data.pdf_url}`, "_blank");
    })
    .catch(err => {
      console.error(err);
      if (btn) {
        btn.disabled = false;
        btn.innerHTML = `<i class="fa-solid fa-check"></i> Issue & Download`;
      }
      alert("Error contacting certificate issuance service.");
    });
}


// ==========================================
// AUTHOR: RATE CHART & TRENDS
// ==========================================
function loadAuthorRateTrends() {
  const aid = localStorage.getItem("author_id");
  if (!aid) return;

  // 1. Fetch center averages
  fetch(`${API}/get_center_averages/${aid}`)
    .then(res => res.json())
    .then(data => {
      if (data.success && data.averages) {
        const cow = data.averages["Cow"] || { fat: 0.0, snf: 0.0 };
        const buff = data.averages["Buffalo"] || { fat: 0.0, snf: 0.0 };
        const fEl = document.getElementById("authorAvgFatVal");
        const sEl = document.getElementById("authorAvgSnfVal");
        const fSub = document.getElementById("authorFatSubtitle");
        const sSub = document.getElementById("authorSnfSubtitle");

        if (fEl) fEl.innerText = `${cow.fat.toFixed(2)}%`;
        if (sEl) sEl.innerText = `${cow.snf.toFixed(2)}%`;
        if (fSub) fSub.innerText = `Cow: ${cow.fat.toFixed(2)}% | Buffalo: ${buff.fat.toFixed(2)}%`;
        if (sSub) sSub.innerText = `Cow: ${cow.snf.toFixed(2)}% | Buffalo: ${buff.snf.toFixed(2)}%`;
      }
    })
    .catch(err => console.error("Error loading center averages:", err));

  // 2. Fetch recent center milk records for trend chart
  fetch(`${API}/get_milk_records?author_id=${aid}`)
    .then(res => res.json())
    .then(res => {
      const records = (res.success && Array.isArray(res.data)) ? res.data : (Array.isArray(res) ? res : []);
      drawAuthorQualityTrendChart(records);
    })
    .catch(() => drawAuthorQualityTrendChart([]));

  // 3. Load rate chart slabs
  loadAuthorRateChart("Cow");
}

function loadAuthorRateChart(milkType = "Cow") {
  const aid = localStorage.getItem("author_id");
  const btnCow = document.getElementById("btnAuthorRateCow");
  const btnBuff = document.getElementById("btnAuthorRateBuffalo");
  const tbody = document.getElementById("authorRateTableBody");

  if (btnCow && btnBuff) {
    if (milkType === "Cow") {
      btnCow.classList.add("auto-style-f0cd48");
      btnCow.classList.remove("auto-style-f61b23");
      btnBuff.classList.add("auto-style-f61b23");
      btnBuff.classList.remove("auto-style-f0cd48");
    } else {
      btnBuff.classList.add("auto-style-f0cd48");
      btnBuff.classList.remove("auto-style-f61b23");
      btnCow.classList.add("auto-style-f61b23");
      btnCow.classList.remove("auto-style-f0cd48");
    }
  }

  if (!tbody || !aid) return;
  tbody.innerHTML = '<tr><td colspan="4" style="text-align:center;"><i class="fa-solid fa-spinner fa-spin"></i> Loading...</td></tr>';

  fetch(`${API}/get_rate_chart/${aid}?milk_type=${milkType}`)
    .then(res => res.json())
    .then(data => {
      const slabs = (data.success && Array.isArray(data.data)) ? data.data : (Array.isArray(data) ? data : []);
      if (slabs.length === 0) {
        tbody.innerHTML = `<tr><td colspan="4" style="text-align:center; color:var(--muted);">No ${safeText(milkType)} slabs configured.</td></tr>`;
        return;
      }
      tbody.innerHTML = slabs.map(s => `
        <tr style="border-bottom:1px solid var(--border);">
          <td style="font-weight:600;">${parseFloat(s.ts1).toFixed(2)}</td>
          <td style="font-weight:600;">${parseFloat(s.ts2).toFixed(2)}</td>
          <td style="color:#15803d; font-weight:700;">₹${parseFloat(s.kgfat).toFixed(2)}</td>
          <td>₹${parseFloat(s.rate_inc || 0).toFixed(2)}</td>
        </tr>
      `).join("");
    })
    .catch(() => {
      tbody.innerHTML = '<tr><td colspan="4" style="text-align:center; color:var(--danger);">Error loading rate chart.</td></tr>';
    });
}

function drawAuthorQualityTrendChart(records) {
  const svg = document.getElementById("authorTrendSvg");
  if (!svg) return;

  const data = [...records].slice(0, 10).reverse();
  if (data.length === 0) {
    svg.innerHTML = `<text x="300" y="110" text-anchor="middle" fill="#6b7280" font-size="14">No data available for trend analysis.</text>`;
    return;
  }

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

  function getX(index) {
    if (data.length <= 1) return paddingLeft + chartWidth / 2;
    return paddingLeft + (index / (data.length - 1)) * chartWidth;
  }

  function getY(value) {
    const val = Math.max(yMin, Math.min(yMax, parseFloat(value) || 0.0));
    return paddingTop + chartHeight - ((val - yMin) / (yMax - yMin)) * chartHeight;
  }

  let html = "";
  const gridSteps = 5;
  for (let i = 0; i <= gridSteps; i++) {
    const yVal = yMin + (i / gridSteps) * (yMax - yMin);
    const yCo = getY(yVal);
    html += `<line x1="${paddingLeft}" y1="${yCo}" x2="${width - paddingRight}" y2="${yCo}" stroke="#e2e8f0" stroke-width="1" />`;
    html += `<text x="${paddingLeft - 8}" y="${yCo + 4}" text-anchor="end" fill="#94a3b8" font-size="10">${yVal.toFixed(1)}%</text>`;
  }

  let fatPoints = "";
  let snfPoints = "";

  data.forEach((r, idx) => {
    const x = getX(idx);
    const yFat = getY(r.fat);
    const ySnf = getY(r.snf);
    fatPoints += `${x},${yFat} `;
    snfPoints += `${x},${ySnf} `;

    const dateLabel = r.date ? (new Date(r.date).getDate() + "/" + (new Date(r.date).getMonth() + 1)) : `#${idx + 1}`;
    html += `<text x="${x}" y="${height - 10}" text-anchor="middle" fill="#64748b" font-size="10">${dateLabel}</text>`;
  });

  html += `<polyline fill="none" stroke="#2563eb" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" points="${fatPoints.trim()}" />`;
  html += `<polyline fill="none" stroke="#16a34a" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" points="${snfPoints.trim()}" />`;

  data.forEach((r, idx) => {
    const x = getX(idx);
    const yFat = getY(r.fat);
    const ySnf = getY(r.snf);
    html += `<circle cx="${x}" cy="${yFat}" r="4" fill="#2563eb"><title>FAT: ${r.fat}%</title></circle>`;
    html += `<circle cx="${x}" cy="${ySnf}" r="4" fill="#16a34a"><title>SNF: ${r.snf}%</title></circle>`;
  });

  svg.innerHTML = html;
}

// ==========================================
// AUTHOR: AI INSIGHTS
// ==========================================
function loadAuthorAiInsights() {
  const aid = localStorage.getItem("author_id");
  if (!aid) return;

  const loading = document.getElementById("authorAiInsightsLoading");
  const content = document.getElementById("authorAiInsightsContent");

  if (loading) loading.style.display = "block";
  if (content) content.style.display = "none";

  fetch(`${API}/api/farmer/insights?author_id=${aid}`, { credentials: "include" })
    .then(res => res.json())
    .then(data => {
      if (loading) loading.style.display = "none";
      if (content) content.style.display = "block";

      if (data.success) {
        document.getElementById("authorAiAvgFat").innerText = (data.stats.avg_fat || 0).toFixed(2) + "%";
        document.getElementById("authorAiTotalQty").innerText = (data.stats.avg_qty || 0).toFixed(1) + " L";
        document.getElementById("authorAiEarnings").innerText = "₹" + (data.stats.total_earnings_30d || 0).toFixed(2);
        document.getElementById("authorAiAdvisoryText").innerText = data.ai_advisory || "No benchmark advisory available.";
        document.getElementById("authorAiInsightText").innerText = data.ai_insight || "No intake potential available.";
      } else {
        document.getElementById("authorAiAdvisoryText").innerText = "Could not load center AI insights.";
        document.getElementById("authorAiInsightText").innerText = "Error: " + (data.error || "Unknown");
      }
    })
    .catch(err => {
      console.error(err);
      if (loading) loading.style.display = "none";
      if (content) content.style.display = "block";
      document.getElementById("authorAiAdvisoryText").innerText = "Network error loading AI insights.";
      document.getElementById("authorAiInsightText").innerText = "Network error.";
    });
}

// ==========================================
// AUTHOR: MEMBER ACCOUNT & PAYOUT PORTAL
// ==========================================
function switchPortalTab(tabName) {
  const tabLedger = document.getElementById("portalTabLedger");
  const tabSettlement = document.getElementById("portalTabSettlement");
  const tabRequests = document.getElementById("portalTabRequests");

  const btnLedger = document.getElementById("tabBtnPassbookLedger");
  const btnSettlement = document.getElementById("tabBtnPaydaySettlement");
  const btnRequests = document.getElementById("tabBtnMemberRequests");

  if (tabLedger) {
    tabLedger.style.display = "none";
    tabLedger.classList.add("is-hidden");
  }
  if (tabSettlement) {
    tabSettlement.style.display = "none";
    tabSettlement.classList.add("is-hidden");
  }
  if (tabRequests) {
    tabRequests.style.display = "none";
    tabRequests.classList.add("is-hidden");
  }

  if (btnLedger) btnLedger.classList.remove("active");
  if (btnSettlement) btnSettlement.classList.remove("active");
  if (btnRequests) btnRequests.classList.remove("active");

  if (tabName === "settlement") {
    if (tabSettlement) {
      tabSettlement.style.display = "block";
      tabSettlement.classList.remove("is-hidden");
    }
    if (btnSettlement) btnSettlement.classList.add("active");
    const payoutDateInput = document.getElementById("recordPayoutDate");
    if (payoutDateInput && !payoutDateInput.value) {
      payoutDateInput.value = new Date().toISOString().split("T")[0];
    }
  } else if (tabName === "requests") {
    if (tabRequests) {
      tabRequests.style.display = "block";
      tabRequests.classList.remove("is-hidden");
    }
    if (btnRequests) btnRequests.classList.add("active");
    loadAdminRequests();
  } else {
    if (tabLedger) {
      tabLedger.style.display = "block";
      tabLedger.classList.remove("is-hidden");
    }
    if (btnLedger) btnLedger.classList.add("active");
  }
}

function applyPassbookCyclePreset(preset) {
  const fromEl = document.getElementById("authorPassbookFromDate");
  const toEl = document.getElementById("authorPassbookToDate");
  if (!fromEl || !toEl) return;

  let baseDate = new Date();
  if (fromEl.value) {
    const parts = fromEl.value.split("-").map(Number);
    if (parts.length === 3 && !isNaN(parts[0]) && !isNaN(parts[1])) {
      baseDate = new Date(parts[0], parts[1] - 1, parts[2] || 1);
    }
  }
  const yyyy = baseDate.getFullYear();
  const mm = String(baseDate.getMonth() + 1).padStart(2, "0");
  const lastDay = new Date(yyyy, baseDate.getMonth() + 1, 0).getDate();

  if (preset === "1-15") {
    fromEl.value = `${yyyy}-${mm}-01`;
    toEl.value = `${yyyy}-${mm}-15`;
  } else if (preset === "16-end") {
    fromEl.value = `${yyyy}-${mm}-16`;
    toEl.value = `${yyyy}-${mm}-${String(lastDay).padStart(2, "0")}`;
  } else if (preset === "full-month") {
    fromEl.value = `${yyyy}-${mm}-01`;
    toEl.value = `${yyyy}-${mm}-${String(lastDay).padStart(2, "0")}`;
  }

  // Visual active toggle for cycle preset buttons
  const buttons = document.querySelectorAll(".btn-cycle-preset");
  buttons.forEach(btn => btn.classList.remove("active"));
  if (typeof event !== "undefined" && event && event.target && event.target.classList.contains("btn-cycle-preset")) {
    event.target.classList.add("active");
  }

  loadAuthorPassbook();
}

function onPassbookMemberChange() {
  const select = document.getElementById("authorPassbookSupplierSelect");
  const userId = select ? select.value.trim() : "";
  const badge = document.getElementById("recordPayoutMemberBadge");
  if (badge) {
    if (userId) {
      const selectedText = select.options[select.selectedIndex] ? select.options[select.selectedIndex].text : userId;
      badge.innerText = `Member: ${selectedText}`;
    } else {
      badge.innerText = "No Member Selected";
    }
  }
  loadAuthorPassbook();
  loadAdminRequests();
}

function submitRecordPayout() {
  const aid = localStorage.getItem("author_id");
  const select = document.getElementById("authorPassbookSupplierSelect");
  const userId = select ? select.value.trim() : "";
  const amtInput = document.getElementById("recordPayoutAmount");
  const dateInput = document.getElementById("recordPayoutDate");
  const modeInput = document.getElementById("recordPayoutMode");
  const refInput = document.getElementById("recordPayoutRef");
  const notesInput = document.getElementById("recordPayoutNotes");
  const btn = document.getElementById("btnRecordPayoutSubmit");

  if (!aid) {
    alert("Center Admin session required.");
    return;
  }
  if (!userId) {
    alert("Please select a supplier member in the header first.");
    if (select) select.focus();
    return;
  }

  const amount = amtInput ? parseFloat(amtInput.value) : 0;
  if (!amount || amount <= 0) {
    alert("Please enter a valid payout amount greater than ₹0.");
    if (amtInput) amtInput.focus();
    return;
  }

  const payoutDate = dateInput && dateInput.value ? dateInput.value : new Date().toISOString().split("T")[0];
  const paymentMode = modeInput ? modeInput.value : "CASH";
  const refNo = refInput ? refInput.value.trim() : "";
  const notes = notesInput ? notesInput.value.trim() : "";

  if (btn) {
    btn.disabled = true;
    btn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Recording Payout...`;
  }

  fetch(`${API}/api/admin/record_payout`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({
      author_id: aid,
      user_id: userId,
      amount: amount,
      date: payoutDate,
      payment_mode: paymentMode,
      reference_no: refNo,
      notes: notes
    })
  })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        alert(data.message || `Payout of ₹${amount.toFixed(2)} recorded successfully! Ledger debited.`);
        if (refInput) refInput.value = "";
        if (notesInput) notesInput.value = "";
        // Refresh passbook ledger and settlement calculations to immediately reflect payout debit
        loadAuthorPassbook();
      } else {
        alert(data.error || "Failed to record payout.");
      }
    })
    .catch(err => {
      console.error("Error recording payout:", err);
      alert("Error recording payout. Please try again.");
    })
    .finally(() => {
      if (btn) {
        btn.disabled = false;
        btn.innerHTML = `<i class="fa-solid fa-check-circle"></i> Record Payout &amp; Debit Ledger`;
      }
    });
}

function initAuthorPassbook() {
  const aid = localStorage.getItem("author_id");
  if (!aid) return;

  // Set default date range
  const fromEl = document.getElementById("authorPassbookFromDate");
  const toEl = document.getElementById("authorPassbookToDate");
  const now = new Date();
  const yyyy = now.getFullYear();
  const mm = String(now.getMonth() + 1).padStart(2, "0");
  const dd = String(now.getDate()).padStart(2, "0");

  if (fromEl && !fromEl.value) {
    fromEl.value = `${yyyy}-${mm}-01`;
  }
  if (toEl && !toEl.value) {
    toEl.value = `${yyyy}-${mm}-${dd}`;
  }

  // Fallback for legacy picker
  const picker = document.getElementById("authorPassbookMonthPicker");
  if (picker && !picker.value) {
    picker.value = `${yyyy}-${mm}`;
  }

  // Populate supplier members dropdown
  const select = document.getElementById("authorPassbookSupplierSelect");
  if (!select) return;

  const currentVal = select.value;
  fetch(`${API}/get_users/${aid}`)
    .then(res => res.json())
    .then(data => {
      const users = (data.success && Array.isArray(data.data)) ? data.data : (Array.isArray(data) ? data : []);
      let opts = '<option value="">-- Select Member --</option>';
      users.forEach(u => {
        opts += `<option value="${safeText(u.user_id)}">${safeText(u.user_id)} - ${safeText(u.user_name)} (${safeText(u.phone)})</option>`;
      });
      select.innerHTML = opts;
      if (currentVal) {
        select.value = currentVal;
      }
      if (select.value) {
        loadAuthorPassbook();
      }
    })
    .catch(err => console.error("Error loading suppliers for passbook:", err));

  // Also refresh incoming requests & badge
  loadAdminRequests();
}


function toggleAuthorPassbookRequestsPanel() {
  const panel = document.getElementById("authorPassbookRequestsPanel");
  if (!panel) return;
  if (panel.style.display === "none") {
    panel.style.display = "block";
    loadAdminRequests();
  } else {
    panel.style.display = "none";
  }
}

let _allMembersPaymentCache = [];

function openAuthorMemberDetailsModal() {
  const modal = document.getElementById("authorMemberDetailsModal");
  if (modal) {
    modal.style.display = "flex";
    fetchAndRenderAllMembersPaymentDetails();
  }
}

function closeAuthorMemberDetailsModal() {
  const modal = document.getElementById("authorMemberDetailsModal");
  if (modal) {
    modal.style.display = "none";
  }
}

function fetchAndRenderAllMembersPaymentDetails() {
  const aid = localStorage.getItem("author_id");
  const tbody = document.getElementById("allMembersPaymentTableBody");
  if (!aid) {
    if (tbody) tbody.innerHTML = '<tr><td colspan="9" style="text-align:center; padding:24px; color:#ef4444;">Author session expired. Please re-login.</td></tr>';
    return;
  }

  if (tbody) {
    tbody.innerHTML = '<tr><td colspan="9" style="text-align:center; padding:32px; color:#64748b;"><i class="fa-solid fa-spinner fa-spin"></i> Loading members payment directory...</td></tr>';
  }

  fetch(`${API}/api/admin/members_payment_details?author_id=${encodeURIComponent(aid)}`, { credentials: "include" })
    .then(res => res.json())
    .then(data => {
      if (!data.success) {
        if (tbody) tbody.innerHTML = `<tr><td colspan="9" style="text-align:center; padding:24px; color:#ef4444;">${safeText(data.error || "Failed to load member payment details")}</td></tr>`;
        return;
      }

      _allMembersPaymentCache = data.members || [];
      updateMembersPaymentSummaryCards(_allMembersPaymentCache);
      renderMembersPaymentTable(_allMembersPaymentCache);
    })
    .catch(err => {
      console.error("Error loading members payment details:", err);
      if (tbody) tbody.innerHTML = '<tr><td colspan="9" style="text-align:center; padding:24px; color:#ef4444;">Network error while fetching members payment details.</td></tr>';
    });
}

function updateMembersPaymentSummaryCards(members) {
  let totalMilk = 0;
  let totalFeed = 0;
  let totalAdv = 0;
  let totalNet = 0;

  members.forEach(m => {
    totalMilk += Number(m.total_milk || 0);
    totalFeed += Number(m.total_feed || 0);
    totalAdv += Number(m.open_advance || 0);
    totalNet += Number(m.net_balance || 0);
  });

  const elMembers = document.getElementById("modalSummaryTotalMembers");
  const elMilk = document.getElementById("modalSummaryTotalMilk");
  const elFeed = document.getElementById("modalSummaryTotalFeed");
  const elAdv = document.getElementById("modalSummaryOpenAdvance");
  const elNet = document.getElementById("modalSummaryNetPayable");

  if (elMembers) elMembers.innerText = members.length;
  if (elMilk) elMilk.innerText = `₹${totalMilk.toFixed(2)}`;
  if (elFeed) elFeed.innerText = `₹${totalFeed.toFixed(2)}`;
  if (elAdv) elAdv.innerText = `₹${totalAdv.toFixed(2)}`;
  if (elNet) elNet.innerText = `₹${totalNet.toFixed(2)}`;
}

function renderMembersPaymentTable(list) {
  const tbody = document.getElementById("allMembersPaymentTableBody");
  const footerCount = document.getElementById("memberDetailsFooterCount");
  if (!tbody) return;

  if (footerCount) {
    footerCount.innerText = `Showing ${list.length} member${list.length === 1 ? '' : 's'}`;
  }

  if (list.length === 0) {
    tbody.innerHTML = '<tr><td colspan="9" style="text-align:center; padding:32px; color:#64748b;">No members found matching your search or filters.</td></tr>';
    return;
  }

  let html = "";
  list.forEach(m => {
    const netBal = Number(m.net_balance || 0);
    const netBalColor = netBal > 0 ? '#16a34a' : (netBal < 0 ? '#dc2626' : '#64748b');
    const netBalPrefix = netBal > 0 ? '+' : '';

    const hasBank = m.bank_account_no && m.bank_account_no !== '--' && m.bank_account_no !== 'Not Provided';
    const bankBadge = hasBank
      ? `<span style="font-size:0.75rem; color:#166534; background:#dcfce7; padding:2px 6px; border-radius:4px; font-weight:600;"><i class="fa-solid fa-circle-check"></i> Linked</span>`
      : `<span style="font-size:0.75rem; color:#b91c1c; background:#fee2e2; padding:2px 6px; border-radius:4px; font-weight:600;"><i class="fa-solid fa-triangle-exclamation"></i> Missing</span>`;

    const lastPayText = m.last_payment_amt > 0
      ? `<div style="font-weight:600; color:#15803d;">₹${Number(m.last_payment_amt).toFixed(2)}</div>
         <div style="font-size:0.75rem; color:#64748b;">${safeText(m.last_payment_date)} ${m.last_payment_utr && m.last_payment_utr !== '-' ? '• ' + safeText(m.last_payment_utr) : ''}</div>`
      : `<span style="color:#94a3b8; font-size:0.8rem;">No prior payout</span>`;

    html += `
      <tr style="border-bottom:1px solid #f1f5f9; transition:background 0.15s;" onmouseover="this.style.background='#f8fafc'" onmouseout="this.style.background='transparent'">
        <td style="padding:10px 12px;">
          <div style="font-weight:600; color:#0f172a; font-size:0.88rem;">${safeText(m.user_name || '--')}</div>
          <div style="font-size:0.76rem; color:#64748b; font-family:monospace;">ID: ${safeText(m.user_id)} • 📞 ${safeText(m.phone || 'N/A')}</div>
        </td>
        <td style="padding:10px 12px;">
          <div style="font-weight:500; color:#1e293b;">${safeText(m.bank_name || 'Not Configured')}</div>
          <div>${bankBadge}</div>
        </td>
        <td style="padding:10px 12px; font-family:monospace; font-size:0.82rem;">
          <div style="color:#0f172a; font-weight:600;">${safeText(m.bank_account_no || '--')}</div>
          <div style="color:#64748b;">IFSC: ${safeText(m.ifsc_code || '--')}</div>
        </td>
        <td style="padding:10px 12px; text-align:right; font-weight:600; color:#15803d;">
          ₹${Number(m.total_milk || 0).toFixed(2)}
        </td>
        <td style="padding:10px 12px; text-align:right; font-weight:600; color:#b91c1c;">
          ₹${Number(m.total_feed || 0).toFixed(2)}
        </td>
        <td style="padding:10px 12px; text-align:right; font-weight:600; color:#d97706;">
          ${Number(m.open_advance || 0) > 0 ? `₹${Number(m.open_advance).toFixed(2)}` : `<span style="color:#cbd5e1;">-</span>`}
        </td>
        <td style="padding:10px 12px; text-align:right;">
          <div style="font-weight:700; color:${netBalColor}; font-size:0.92rem;">
            ${netBalPrefix}₹${netBal.toFixed(2)}
          </div>
          <div style="font-size:0.72rem; color:#64748b;">
            ${netBal > 0 ? 'Payable' : (netBal < 0 ? 'Due to Dairy' : 'Settled')}
          </div>
        </td>
        <td style="padding:10px 12px;">
          ${lastPayText}
        </td>
        <td style="padding:10px 12px; text-align:center;">
          <button type="button" onclick="selectMemberAndOpenPassbook('${safeText(m.user_id)}')" style="background:#0284c7; color:#fff; border:none; padding:5px 10px; border-radius:6px; cursor:pointer; font-size:0.78rem; font-weight:600; display:inline-flex; align-items:center; gap:4px;" title="Open digital passbook ledger for this member">
            <i class="fa-solid fa-book-open"></i> Ledger
          </button>
        </td>
      </tr>
    `;
  });

  tbody.innerHTML = html;
}

function filterAllMembersPaymentTable() {
  const q = (document.getElementById("memberDetailsSearchInput")?.value || "").toLowerCase().trim();
  const filterType = document.getElementById("memberDetailsBalanceFilter")?.value || "ALL";

  const filtered = _allMembersPaymentCache.filter(m => {
    // Text search
    const matchesQuery = !q || 
      (m.user_name && m.user_name.toLowerCase().includes(q)) ||
      (m.user_id && String(m.user_id).toLowerCase().includes(q)) ||
      (m.phone && String(m.phone).toLowerCase().includes(q)) ||
      (m.bank_name && m.bank_name.toLowerCase().includes(q)) ||
      (m.bank_account_no && String(m.bank_account_no).toLowerCase().includes(q)) ||
      (m.ifsc_code && m.ifsc_code.toLowerCase().includes(q));

    if (!matchesQuery) return false;

    // Filter type
    if (filterType === "PAYABLE") {
      return Number(m.net_balance || 0) > 0;
    } else if (filterType === "ADVANCE") {
      return Number(m.open_advance || 0) > 0;
    } else if (filterType === "NO_BANK") {
      return !m.bank_account_no || m.bank_account_no === '--' || m.bank_account_no === 'Not Provided';
    }
    return true;
  });

  renderMembersPaymentTable(filtered);
}

function selectMemberAndOpenPassbook(userId) {
  closeAuthorMemberDetailsModal();
  const select = document.getElementById("authorPassbookSupplierSelect");
  if (select) {
    select.value = userId;
    loadAuthorPassbook();
  }
}

function getAuthorPassbookDateRange() {
  const fromEl = document.getElementById("authorPassbookFromDate");
  const toEl = document.getElementById("authorPassbookToDate");
  if (fromEl && toEl && fromEl.value && toEl.value) {
    return { from: fromEl.value, to: toEl.value };
  }

  const picker = document.getElementById("authorPassbookMonthPicker");
  if (picker && picker.value) {
    const [yyyy, mm] = picker.value.split("-").map(Number);
    const lastDay = new Date(yyyy, mm, 0).getDate();
    return {
      from: `${yyyy}-${String(mm).padStart(2, "0")}-01`,
      to: `${yyyy}-${String(mm).padStart(2, "0")}-${String(lastDay).padStart(2, "0")}`
    };
  }

  const now = new Date();
  const yyyy = now.getFullYear();
  const mm = String(now.getMonth() + 1).padStart(2, "0");
  const dd = String(now.getDate()).padStart(2, "0");
  return {
    from: `${yyyy}-${mm}-01`,
    to: `${yyyy}-${mm}-${dd}`
  };
}

function loadAuthorPassbook() {
  const aid = localStorage.getItem("author_id");
  const select = document.getElementById("authorPassbookSupplierSelect");
  const userId = select ? select.value.trim() : "";
  const tbody = document.getElementById("authorPassbookTableBody");

  const setZeroVal = (id, defaultVal = "₹0.00") => {
    const el = document.getElementById(id);
    if (el) el.innerText = defaultVal;
  };

  if (!userId) {
    if (tbody) tbody.innerHTML = '<tr><td colspan="5" class="pb-loading-cell">Select a supplier member above to generate digital passbook ledger.</td></tr>';
    // Reset Always-Visible Summary Cards
    setZeroVal("authorPbOpeningBal");
    setZeroVal("authorPbTotalCredits");
    setZeroVal("authorPbTotalDebits");
    setZeroVal("authorPbClosingBal");
    const subEl = document.getElementById("authorPbClosingSubtitle");
    if (subEl) {
      subEl.innerText = "Net cash payable to member";
      subEl.style.color = "#1e40af";
    }

    // Reset Payday Settlement Cards & Reconciliation
    setZeroVal("settlementMilkTotal");
    setZeroVal("settlementFeedTotal");
    setZeroVal("settlementFinalAmount");
    setZeroVal("recFinalAmount");
    setZeroVal("settlementAdvanceDeductions");
    setZeroVal("settlementPayoutDeductions");
    setZeroVal("settlementOpeningBal");
    setZeroVal("settlementCashToHandOver");

    // Reset Record Payout Form
    const badge = document.getElementById("recordPayoutMemberBadge");
    if (badge) badge.innerText = "No Member Selected";
    const payoutAmt = document.getElementById("recordPayoutAmount");
    if (payoutAmt) payoutAmt.value = "";
    return;
  }

  const range = getAuthorPassbookDateRange();
  const fromDate = range.from;
  const toDate = range.to;

  if (tbody) tbody.innerHTML = '<tr><td colspan="5" class="pb-loading-cell"><i class="fa-solid fa-spinner fa-spin"></i> Fetching passbook ledger...</td></tr>';

  const url = `${API}/api/farmer/passbook?author_id=${encodeURIComponent(aid)}&user_id=${encodeURIComponent(userId)}&from=${encodeURIComponent(fromDate)}&to=${encodeURIComponent(toDate)}`;

  fetch(url, { credentials: "include" })
    .then(res => res.json())
    .then(data => {
      if (!data.success) {
        if (tbody) tbody.innerHTML = `<tr><td colspan="5" class="pb-loading-cell" style="color:var(--danger);">${safeText(data.error || "Failed to load passbook.")}</td></tr>`;
        return;
      }

      // 1. Always-Visible Summary Cards (Backbone of Single Source of Truth)
      const opBal = Number(data.opening_balance || 0);
      const totCredits = Number(data.total_credit || 0);
      const totDebits = Number(data.total_debit || 0);
      const closBal = Number(data.closing_balance || 0);

      const elOp = document.getElementById("authorPbOpeningBal");
      const elCr = document.getElementById("authorPbTotalCredits");
      const elDb = document.getElementById("authorPbTotalDebits");
      const elCl = document.getElementById("authorPbClosingBal");
      const elClSub = document.getElementById("authorPbClosingSubtitle");

      if (elOp) elOp.innerText = `₹${opBal.toFixed(2)}`;
      if (elCr) elCr.innerText = `₹${totCredits.toFixed(2)}`;
      if (elDb) elDb.innerText = `₹${totDebits.toFixed(2)}`;
      if (elCl) elCl.innerText = `₹${closBal.toFixed(2)}`;
      if (elClSub) {
        if (closBal < 0) {
          elClSub.innerText = `Member owes center: ₹${Math.abs(closBal).toFixed(2)} (Recovery pending)`;
          elClSub.style.color = "#dc2626";
        } else {
          elClSub.innerText = "Net cash payable to member";
          elClSub.style.color = "#1e40af";
        }
      }

      // 2. Tab 2: Payday Settlement & Reconciliation (Reconciled with Ledger)
      const milkTot = Number(data.milk_total || 0);
      const feedTot = Number(data.feed_total || 0);
      const finalAmt = Number(data.final_amount || 0);
      const advTot = Number(data.advance_total || 0);
      const payTot = Number(data.payout_total || 0);
      const cashHandover = Number(data.cash_to_hand_over !== undefined ? data.cash_to_hand_over : closBal);

      const elMilk = document.getElementById("settlementMilkTotal");
      const elFeed = document.getElementById("settlementFeedTotal");
      const elFinal = document.getElementById("settlementFinalAmount");
      const elRecFinal = document.getElementById("recFinalAmount");
      const elRecAdv = document.getElementById("settlementAdvanceDeductions");
      const elRecPay = document.getElementById("settlementPayoutDeductions");
      const elRecOp = document.getElementById("settlementOpeningBal");
      const elCash = document.getElementById("settlementCashToHandOver");

      if (elMilk) elMilk.innerText = `₹${milkTot.toFixed(2)}`;
      if (elFeed) elFeed.innerText = `₹${feedTot.toFixed(2)}`;
      if (elFinal) elFinal.innerText = `₹${finalAmt.toFixed(2)}`;
      if (elRecFinal) elRecFinal.innerText = `₹${finalAmt.toFixed(2)}`;
      if (elRecAdv) elRecAdv.innerText = `₹${advTot.toFixed(2)}`;
      if (elRecPay) elRecPay.innerText = `₹${payTot.toFixed(2)}`;
      if (elRecOp) {
        const sign = opBal >= 0 ? "+" : "-";
        elRecOp.innerText = `${sign}₹${Math.abs(opBal).toFixed(2)}`;
      }
      if (elCash) {
        elCash.innerText = `₹${cashHandover.toFixed(2)}`;
        if (cashHandover < 0) {
          elCash.style.color = "#fca5a5";
        } else {
          elCash.style.color = "#ffffff";
        }
      }

      // Record Payout Form Prefill
      const payoutAmtInput = document.getElementById("recordPayoutAmount");
      if (payoutAmtInput) {
        payoutAmtInput.value = cashHandover > 0 ? cashHandover.toFixed(2) : "";
      }
      const payoutDateInput = document.getElementById("recordPayoutDate");
      if (payoutDateInput && !payoutDateInput.value) {
        payoutDateInput.value = new Date().toISOString().split("T")[0];
      }
      const recBadge = document.getElementById("recordPayoutMemberBadge");
      const selectedText = select.options[select.selectedIndex] ? select.options[select.selectedIndex].text : userId;
      if (recBadge) {
        recBadge.innerText = `Member: ${selectedText}`;
      }

      // Populate member profile, bank details & payout cycle in modal
      const member = data.member_details || {};
      const elCustName = document.getElementById("authorPbCustomerName");
      const elCustId = document.getElementById("authorPbCustomerId");
      const elCustMobile = document.getElementById("authorPbCustomerMobile");

      const nameFromSelect = selectedText.includes(" - ") ? selectedText.split(" - ")[1] : selectedText;

      if (elCustName) elCustName.innerText = member.user_name && member.user_name !== "--" ? member.user_name : nameFromSelect;
      if (elCustId) elCustId.innerText = member.user_id || userId;
      if (elCustMobile) elCustMobile.innerText = member.phone || "Not Provided";

      // Bank Details
      const bank = data.bank_details || {};
      const elBankName = document.getElementById("authorPbBankName");
      const elAccNo = document.getElementById("authorPbAccountNo");
      const elIfsc = document.getElementById("authorPbIfscCode");
      if (elBankName) elBankName.innerText = bank.bank_name || "Not Configured";
      if (elAccNo) elAccNo.innerText = bank.account_no || "--";
      if (elIfsc) elIfsc.innerText = bank.ifsc || "--";

      const lp = data.last_received_payment;
      const elLpAmt = document.getElementById("authorPbLastPaymentAmt");
      const elLpDays = document.getElementById("authorPbLastPaymentDays");
      const elLpRef = document.getElementById("authorPbLastPaymentRef");
      if (elLpAmt && elLpDays && elLpRef) {
        if (lp && lp.amount > 0) {
          elLpAmt.innerText = `₹${Number(lp.amount).toFixed(2)}`;
          const daysText = lp.days_ago !== null && lp.days_ago !== undefined ? `(${lp.days_ago} day${lp.days_ago !== 1 ? 's' : ''} ago)` : '';
          elLpDays.innerText = `Settled ${daysText}`;
          elLpRef.innerText = `${lp.date} ${lp.utr && lp.utr !== '-' ? '• UTR: ' + lp.utr : ''}`;
        } else {
          elLpAmt.innerText = "₹0.00";
          elLpDays.innerText = "(No prior disbursement)";
          elLpRef.innerText = "Pending settlement";
        }
      }

      const sched = data.payment_schedule || {};
      const elCycle = document.getElementById("authorPbCycleLabel");
      const elBadge = document.getElementById("authorPbDaysToPayoutBadge");
      if (elCycle) elCycle.innerText = sched.cycle_label || "10-Day Cycle";
      if (elBadge) {
        const daysLeft = sched.days_to_payout !== undefined ? sched.days_to_payout : 0;
        if (daysLeft === 0) {
          elBadge.innerText = "Payout Due Today";
          elBadge.style.background = "#dcfce7";
          elBadge.style.color = "#15803d";
        } else {
          elBadge.innerText = `${daysLeft} Day${daysLeft !== 1 ? 's' : ''} to Payout (${sched.next_payout_date || ''})`;
          elBadge.style.background = "#e0f2fe";
          elBadge.style.color = "#0369a1";
        }
      }

      // Tab 1: Passbook Ledger Running Balance Table Rows
      const rows = data.rows || [];
      if (rows.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" class="pb-loading-cell">No transactions found for this period.</td></tr>';
        return;
      }

      let html = "";
      rows.forEach((r, idx) => {
        const isCredit = Number(r.credit) > 0;
        const isDebit = Number(r.debit) > 0;
        const rowBg = idx % 2 === 0 ? "background:#ffffff;" : "background:#f8fafc;";
        let typeBadge = "";
        if (r.type === "MILK") {
          typeBadge = `<span class="badge" style="background:#dcfce7; color:#15803d; font-size:0.75rem; margin-right:6px;"><i class="fa-solid fa-droplet"></i> Milk</span>`;
        } else if (r.type === "FEED") {
          typeBadge = `<span class="badge" style="background:#fee2e2; color:#b91c1c; font-size:0.75rem; margin-right:6px;"><i class="fa-solid fa-wheat-awn"></i> Feed</span>`;
        } else if (r.type === "ADVANCE") {
          typeBadge = `<span class="badge" style="background:#fef3c7; color:#b45309; font-size:0.75rem; margin-right:6px;"><i class="fa-solid fa-hand-holding-dollar"></i> Advance</span>`;
        } else if (r.type === "PAYOUT") {
          typeBadge = `<span class="badge" style="background:#fef08a; color:#854d0e; font-size:0.75rem; margin-right:6px;"><i class="fa-solid fa-building-columns"></i> Settled</span>`;
        } else {
          typeBadge = `<span class="badge" style="background:#e2e8f0; color:#334155; font-size:0.75rem; margin-right:6px;"><i class="fa-solid fa-scale-balanced"></i> ${safeText(r.type)}</span>`;
        }
        const creditStr = isCredit ? `<span style="color:#15803d; font-weight:600;">₹${Number(r.credit).toFixed(2)}</span>` : `<span style="color:#94a3b8;">-</span>`;
        const debitStr = isDebit ? `<span style="color:#b91c1c; font-weight:600;">₹${Number(r.debit).toFixed(2)}</span>` : `<span style="color:#94a3b8;">-</span>`;
        const balColor = r.balance >= 0 ? "#1d4ed8" : "#dc2626";

        html += `
          <tr style="${rowBg} border-bottom:1px solid #f1f5f9;">
            <td style="padding:10px 14px; white-space:nowrap; color:#475569;">${safeText(r.date)}</td>
            <td style="padding:10px 14px; color:#1e293b;">${typeBadge}${safeText(r.description)}</td>
            <td style="padding:10px 14px; text-align:right;">${creditStr}</td>
            <td style="padding:10px 14px; text-align:right;">${debitStr}</td>
            <td style="padding:10px 14px; text-align:right; font-weight:700; color:${balColor};">₹${Number(r.balance).toFixed(2)}</td>
          </tr>
        `;
      });
      tbody.innerHTML = html;
    })
    .catch(() => {
      if (tbody) tbody.innerHTML = '<tr><td colspan="5" class="pb-loading-cell" style="color:var(--danger);">Error loading passbook ledger.</td></tr>';
    });
}


function downloadAuthorPassbookPDF() {
  const aid = localStorage.getItem("author_id");
  const select = document.getElementById("authorPassbookSupplierSelect");
  const userId = select ? select.value.trim() : "";

  if (!userId) {
    alert("Please select a supplier member first.");
    return;
  }

  const range = getAuthorPassbookDateRange();
  const fromDate = range.from;
  const toDate = range.to;

  const pdfUrl = `${API}/api/farmer/passbook/pdf?author_id=${encodeURIComponent(aid)}&user_id=${encodeURIComponent(userId)}&from=${encodeURIComponent(fromDate)}&to=${encodeURIComponent(toDate)}`;

  fetch(pdfUrl, { credentials: "include" })
    .then(res => {
      if (!res.ok) throw new Error("Could not generate PDF");
      return res.blob();
    })
    .then(blob => {
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `Passbook_${userId}_${fromDate}_to_${toDate}.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
    })
    .catch(err => {
      console.error(err);
      alert("Failed to download Passbook statement. Please try again.");
    });
}
/* ============================================================
   FARMER & ADMIN REQUESTS WORKFLOW (CASH ADVANCE & FEED ORDER)
============================================================ */

let cachedFeedTypesForFarmer = [];

// --- 1. Center Profile Settings (Author) ---
function loadCenterSettings() {
  const authorId = localStorage.getItem("author_id");
  if (!authorId) return;

  fetch(`${API}/get_author_profile/${encodeURIComponent(authorId)}`)
    .then(res => res.json())
    .then(res => {
      if (res.success && res.data) {
        const d = res.data;
        const nameEl = document.getElementById("settings_author_name");
        const emailEl = document.getElementById("settings_author_email");
        const phoneEl = document.getElementById("settings_author_phone");
        const smsEl = document.getElementById("settingsSmsToggle");
        const capEl = document.getElementById("settingsAdvanceCap");

        if (nameEl) nameEl.innerText = d.author_name || "--";
        if (emailEl) emailEl.innerText = d.email || "--";
        if (phoneEl) phoneEl.innerText = d.phone || "--";
        if (smsEl) smsEl.checked = !!d.sms_enabled;
        if (capEl && d.advance_cap_percent !== undefined) {
          capEl.value = Number(d.advance_cap_percent);
        }
      }
    })
    .catch(err => console.error("Error loading center settings:", err));
}

function saveAdvanceCapSetting() {
  const authorId = localStorage.getItem("author_id");
  const capInput = document.getElementById("settingsAdvanceCap");
  if (!authorId || !capInput) return;

  const capVal = parseFloat(capInput.value);
  if (isNaN(capVal) || capVal < 0 || capVal > 100) {
    alert("Please enter a valid cap percentage between 0 and 100.");
    return;
  }

  fetch(`${API}/update_center_settings`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ author_id: authorId, advance_cap_percent: capVal })
  })
    .then(res => res.json())
    .then(data => {
      alert(data.message || (data.success ? "Advance cap updated successfully!" : "Update failed."));
      if (data.success) loadCenterSettings();
    })
    .catch(err => {
      console.error(err);
      alert("Error saving advance cap setting.");
    });
}

window.saveAdvanceCapSetting = saveAdvanceCapSetting;
window.saveCenterSettings = saveAdvanceCapSetting;
window.loadCenterSettings = loadCenterSettings;
window.loadCurrentAuthorDetails = loadCenterSettings;

// --- 2. Farmer Cash Advance Form & History ---
function setAdvanceFeedback(msg, type) {
  const el = document.getElementById("pbAdvFormFeedback");
  if (!el) return;
  if (!msg) {
    el.classList.add("pb-is-hidden");
    el.textContent = "";
    return;
  }
  el.textContent = msg;
  el.className = "pb-alert-box " + (type === "success" ? "pb-alert-success" : "pb-alert-error");
}

function loadFarmerAdvanceEligibility() {
  const earnEl = document.getElementById("pbAdv15dEarnings");
  const capEl = document.getElementById("pbAdvCapPercent");
  const openEl = document.getElementById("pbAdvOpenBalance");
  const limitEl = document.getElementById("pbAdvEligibleLimit");
  const errEl = document.getElementById("advEligibilityError");
  const btn = document.getElementById("btnSubmitAdvance");

  if (errEl) errEl.classList.add("pb-is-hidden");
  if (earnEl) earnEl.innerText = "Loading...";
  if (capEl) capEl.innerText = "--";
  if (openEl) openEl.innerText = "--";
  if (limitEl) limitEl.innerText = "Loading...";
  window._advEligibleMax = undefined;

  const uid = localStorage.getItem("user_id") || "";
  const aid = localStorage.getItem("author_id") || "";

  return fetch(`${API}/api/farmer/advance_eligibility?user_id=${encodeURIComponent(uid)}&author_id=${encodeURIComponent(aid)}`, {
    credentials: "include"
  })
    .then(res => res.json())
    .then(data => {
      if (!data.success) {
        throw new Error(data.error || "Could not load advance eligibility.");
      }
      const limit = Number(data.eligible_limit || 0);
      window._advEligibleMax = limit;
      if (earnEl) earnEl.innerText = formatINR(data.earnings_15d || 0);
      if (capEl) capEl.innerText = `${Number(data.cap_percent || 0).toFixed(0)}%`;
      if (openEl) openEl.innerText = formatINR(data.open_advance || 0);
      if (limitEl) limitEl.innerText = formatINR(limit);

      if (data.has_pending_request) {
        setAdvanceFeedback("You already have a pending cash advance request awaiting center review.", "error");
        if (btn) btn.disabled = true;
      } else if (btn && !btn.dataset.submitting) {
        btn.disabled = false;
      }
    })
    .catch(err => {
      window._advEligibleMax = 0;
      if (earnEl) earnEl.innerText = "—";
      if (capEl) capEl.innerText = "—";
      if (openEl) openEl.innerText = "—";
      if (limitEl) limitEl.innerText = "—";
      if (errEl) {
        errEl.textContent = err && err.message ? err.message : "Failed to load eligible limit.";
        errEl.classList.remove("pb-is-hidden");
      }
    });
}
window.loadFarmerAdvanceEligibility = loadFarmerAdvanceEligibility;

function openCashAdvanceModal() {
  switchPassbookSubTab("advance");
}

function closeCashAdvanceModal() {}

function submitCashAdvanceRequest(event) {
  if (event && typeof event.preventDefault === "function") event.preventDefault();

  const uid = localStorage.getItem("user_id");
  const aid = localStorage.getItem("author_id") || "";
  const amtInput = document.getElementById("advRequestAmount");
  const noteInput = document.getElementById("advRequestNote");
  const btn = document.getElementById("btnSubmitAdvance");

  if (btn && btn.dataset.submitting === "1") return;
  setAdvanceFeedback("", "error");

  if (!uid) {
    setAdvanceFeedback("Please log in as a member first.", "error");
    return;
  }

  const amount = amtInput ? parseFloat(amtInput.value) : NaN;
  if (isNaN(amount) || amount <= 0) {
    setAdvanceFeedback("Please enter a valid advance amount greater than ₹0.00.", "error");
    if (amtInput) amtInput.focus();
    return;
  }

  if (typeof window._advEligibleMax !== "number") {
    setAdvanceFeedback("Eligible limit is still loading. Please try again in a moment.", "error");
    return;
  }

  if (amount > window._advEligibleMax) {
    setAdvanceFeedback(`Requested amount ${formatINR(amount)} exceeds your eligible limit of ${formatINR(window._advEligibleMax)}.`, "error");
    if (amtInput) amtInput.focus();
    return;
  }

  const note = noteInput ? noteInput.value.trim() : "";

  if (btn) {
    btn.disabled = true;
    btn.dataset.submitting = "1";
    btn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Submitting...`;
  }

  fetch(`${API}/api/farmer/requests`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({
      user_id: uid,
      author_id: aid,
      request_type: "CASH_ADVANCE",
      amount: amount,
      note: note
    })
  })
    .then(res => res.json().then(data => ({ status: res.status, ok: res.ok, data })))
    .then(({ ok, data }) => {
      if (ok && data.success) {
        setAdvanceFeedback(data.message || "Cash advance request submitted successfully.", "success");
        if (amtInput) amtInput.value = "";
        if (noteInput) noteInput.value = "";
        loadFarmerAdvanceEligibility();
        loadFarmerCashAdvances();
      } else {
        setAdvanceFeedback(data.error || "Failed to submit cash advance request.", "error");
      }
    })
    .catch(err => {
      console.error(err);
      setAdvanceFeedback("Network error submitting request. Please try again.", "error");
    })
    .finally(() => {
      if (btn) {
        delete btn.dataset.submitting;
        btn.disabled = false;
        btn.innerHTML = `<i class="fa-solid fa-paper-plane"></i> Submit Request`;
      }
    });
}

window.submitCashAdvanceRequest = submitCashAdvanceRequest;
window.submitCashAdvance = submitCashAdvanceRequest;

function loadFarmerCashAdvances() {
  const uid = localStorage.getItem("user_id");
  const aid = localStorage.getItem("author_id") || "";
  const tbody = document.getElementById("farmerAdvanceHistoryTableBody");
  const errBanner = document.getElementById("pbAdvHistoryErrorBanner");
  if (!tbody || !uid) return;
  if (errBanner) errBanner.classList.add("pb-is-hidden");

  tbody.innerHTML = `<tr><td colspan="7" class="pb-loading-cell"><i class="fa-solid fa-spinner fa-spin"></i> Loading advance history...</td></tr>`;

  fetch(`${API}/api/farmer/advances?user_id=${encodeURIComponent(uid)}&author_id=${encodeURIComponent(aid)}`, {
    credentials: "include"
  })
    .then(res => res.json())
    .then(res => {
      if (!res.success || !Array.isArray(res.data)) {
        const msg = res.error || "Could not load advance history.";
        if (errBanner) {
          errBanner.textContent = msg;
          errBanner.classList.remove("pb-is-hidden");
        }
        tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding:18px; color:#ef4444;">${safeText(msg)}</td></tr>`;
        return;
      }

      if (!res.data.length) {
        tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding:24px; color:#64748b;">No cash advance requests yet.</td></tr>`;
        return;
      }

      tbody.innerHTML = res.data.map(a => {
        const st = String(a.status || "").toUpperCase();
        let statusBadge = `<span class="pb-status-badge pb-badge-neutral">${escapeHtml(st || "—")}</span>`;
        if (st === "PENDING") {
          statusBadge = `<span class="pb-status-badge pb-badge-pending"><i class="fa-solid fa-hourglass-half"></i> Pending</span>`;
        } else if (st === "APPROVED" || st === "CLEARED") {
          statusBadge = `<span class="pb-status-badge pb-badge-paid"><i class="fa-solid fa-circle-check"></i> ${st === "CLEARED" ? "Cleared" : "Approved"}</span>`;
        } else if (st === "REJECTED") {
          statusBadge = `<span class="pb-status-badge pb-badge-rejected"><i class="fa-solid fa-circle-xmark"></i> Rejected</span>`;
        }

        const dateStr = formatDateDMY(a.request_date);
        const reqAmtStr = a.requested_amount !== null && a.requested_amount !== undefined ? formatINR(a.requested_amount) : "—";
        const appAmtStr = a.approved_amount !== null && a.approved_amount !== undefined ? formatINR(a.approved_amount) : "—";
        const recAmtStr = a.amount_recovered !== null && a.amount_recovered !== undefined ? formatINR(a.amount_recovered) : "—";
        const balDueStr = a.balance_due !== null && a.balance_due !== undefined ? formatINR(a.balance_due) : "—";

        let actionHtml = "—";
        if (a.can_cancel && a.request_id) {
          actionHtml = `
            <button type="button" class="btn-outline" style="padding:3px 8px; font-size:0.75rem; border-color:#ef4444; color:#ef4444;" onclick="cancelFarmerRequest(${a.request_id})">
              <i class="fa-solid fa-ban"></i> Cancel
            </button>
          `;
        }

        return `
          <tr>
            <td style="white-space:nowrap;">${safeText(dateStr)}</td>
            <td class="pb-num"><strong>${reqAmtStr}</strong></td>
            <td class="pb-num">${appAmtStr}</td>
            <td>${statusBadge}</td>
            <td class="pb-num pb-text-green">${recAmtStr}</td>
            <td class="pb-num ${(a.balance_due || 0) > 0 ? 'pb-text-red' : ''}">${balDueStr}</td>
            <td>${actionHtml}</td>
          </tr>
        `;
      }).join("");
    })
    .catch(err => {
      console.error(err);
      if (errBanner) {
        errBanner.textContent = "Network error loading advance history.";
        errBanner.classList.remove("pb-is-hidden");
      }
      tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding:18px; color:#ef4444;">Network error loading advance history.</td></tr>`;
    });
}
window.loadFarmerCashAdvances = loadFarmerCashAdvances;

// --- 3. Farmer Feed Order Panel (Feed Section) ---
function loadFarmerFeedTypes() {
  const aid = localStorage.getItem("author_id") || "";
  const select = document.getElementById("farmerOrderFeedType");
  if (!select) return;

  if (!aid) {
    select.innerHTML = `<option value="">-- No collection center selected --</option>`;
    return;
  }

  fetch(`${API}/get_feed_types/${encodeURIComponent(aid)}`)
    .then(res => res.json())
    .then(data => {
      if (data.success && Array.isArray(data.feed_types)) {
        cachedFeedTypesForFarmer = data.feed_types;
        let html = `<option value="">-- Choose Feed --</option>`;
        data.feed_types.forEach(f => {
          const stock = (f.stock_quantity !== undefined && f.stock_quantity !== null) ? Number(f.stock_quantity) : 0;
          const price = (f.unit_price !== undefined && f.unit_price !== null) ? Number(f.unit_price) : 0.0;
          const priceStr = price > 0 ? ` • ₹${price.toFixed(2)}/bag` : "";
          const label = `${f.feed_name} (${f.feed_type})${priceStr} - Balance Stock: ${stock.toFixed(0)} Bags`;
          html += `<option value="${escapeHtml(f.feed_name)} (${escapeHtml(f.feed_type)})" data-stock="${stock}" data-price="${price}">${escapeHtml(label)}</option>`;
        });
        select.innerHTML = html;
      } else {
        select.innerHTML = `<option value="">No feed types configured</option>`;
      }
    })
    .catch(err => console.error("Error loading feed types for farmer:", err));
}

function onFarmerFeedSelectChange() {
  const select = document.getElementById("farmerOrderFeedType");
  const hint = document.getElementById("feedStockInfoHint");
  const qtyInput = document.getElementById("farmerOrderFeedQty");
  const amtInput = document.getElementById("farmerOrderFeedAmt");
  if (!select || !hint) return;

  const opt = select.options[select.selectedIndex];
  if (!opt || !opt.value) {
    hint.innerText = "";
    return;
  }

  const stock = parseFloat(opt.getAttribute("data-stock") || "0");
  const price = parseFloat(opt.getAttribute("data-price") || "0");
  const priceText = price > 0 ? ` | Price: ₹${price.toFixed(2)}/bag` : "";

  if (stock <= 0) {
    hint.innerHTML = `<span style="color:#ef4444;"><i class="fa-solid fa-circle-exclamation"></i> <strong>Out of stock</strong> at center.${priceText}</span>`;
  } else if (stock <= 5) {
    hint.innerHTML = `<span style="color:#d97706;"><i class="fa-solid fa-triangle-exclamation"></i> Low center stock: <strong>${stock.toFixed(0)} bags</strong> available.${priceText}</span>`;
  } else {
    hint.innerHTML = `<span style="color:#16a34a;"><i class="fa-solid fa-circle-check"></i> Available balance stock: <strong>${stock.toFixed(0)} bags</strong>.${priceText}</span>`;
  }

  // Recalculate amount if quantity entered
  const qty = qtyInput && qtyInput.value ? parseFloat(qtyInput.value) : 1;
  if (qtyInput && (!qtyInput.value || qtyInput.value <= 0)) {
    qtyInput.value = 1;
  }
  if (amtInput && price > 0) {
    amtInput.value = ((parseFloat(qtyInput.value) || 1) * price).toFixed(2);
  }
}

function onFarmerFeedQtyChange() {
  const select = document.getElementById("farmerOrderFeedType");
  const qtyInput = document.getElementById("farmerOrderFeedQty");
  const amtInput = document.getElementById("farmerOrderFeedAmt");
  if (!select || !qtyInput || !amtInput) return;

  const opt = select.options[select.selectedIndex];
  if (!opt || !opt.value) return;

  const price = parseFloat(opt.getAttribute("data-price") || "0");
  const qty = parseFloat(qtyInput.value || "0");
  if (price > 0 && qty >= 0) {
    amtInput.value = (qty * price).toFixed(2);
  }
}

function submitFarmerFeedOrder() {
  const uid = localStorage.getItem("user_id");
  const aid = localStorage.getItem("author_id") || "";
  const select = document.getElementById("farmerOrderFeedType");
  const qtyInput = document.getElementById("farmerOrderFeedQty");
  const amtInput = document.getElementById("farmerOrderFeedAmt");
  const noteInput = document.getElementById("farmerOrderFeedNote");

  if (!uid) {
    alert("Please log in as a member first.");
    return;
  }

  const feedType = select ? select.value.trim() : "";
  const quantity = qtyInput ? parseFloat(qtyInput.value) : 0;
  const amount = amtInput && amtInput.value ? parseFloat(amtInput.value) : null;
  const note = noteInput ? noteInput.value.trim() : "";

  if (!feedType) {
    alert("Please choose a feed option.");
    if (select) select.focus();
    return;
  }
  if (!quantity || quantity <= 0) {
    alert("Please enter a valid quantity of bags (1 or more).");
    if (qtyInput) qtyInput.focus();
    return;
  }

  const feedSubmitBtn = document.querySelector('#feedSection button[onclick*="submitFarmerFeedOrder"]');
  if (feedSubmitBtn && feedSubmitBtn.disabled) return;
  if (feedSubmitBtn) {
    feedSubmitBtn.disabled = true;
    feedSubmitBtn.dataset.origHtml = feedSubmitBtn.innerHTML;
    feedSubmitBtn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Submitting...`;
  }

  fetch(`${API}/api/farmer/requests`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({
      user_id: uid,
      author_id: aid,
      request_type: "FEED_ORDER",
      feed_type: feedType,
      quantity: quantity,
      amount: amount,
      note: note
    })
  })
    .then(res => res.json().then(data => ({ status: res.status, ok: res.ok, data })))
    .then(({ ok, data }) => {
      if (ok && data.success) {
        alert(data.message || "Feed order submitted successfully!");
        if (qtyInput) qtyInput.value = "";
        if (amtInput) amtInput.value = "";
        if (noteInput) noteInput.value = "";
        loadFarmerFeedOrders();
      } else {
        alert(data.error || "Failed to submit feed order.");
      }
    })
    .catch(err => {
      console.error(err);
      alert("Error submitting feed order.");
    })
    .finally(() => {
      if (feedSubmitBtn) {
        feedSubmitBtn.disabled = false;
        feedSubmitBtn.innerHTML = feedSubmitBtn.dataset.origHtml || `<i class="fa-solid fa-paper-plane"></i> Submit Feed Order`;
      }
    });
}

function loadFarmerFeedOrders() {
  const uid = localStorage.getItem("user_id");
  const aid = localStorage.getItem("author_id") || "";
  const tbody = document.getElementById("farmerFeedOrdersTableBody");
  if (!tbody || !uid) return;

  tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding:16px; color:#64748b;"><i class="fa-solid fa-spinner fa-spin"></i> Loading recent orders...</td></tr>`;

  fetch(`${API}/api/farmer/requests?user_id=${encodeURIComponent(uid)}&author_id=${encodeURIComponent(aid)}`, {
    credentials: "include"
  })
    .then(res => res.json())
    .then(res => {
      if (!res.success || !Array.isArray(res.data)) {
        tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding:16px; color:#ef4444;">Could not load orders.</td></tr>`;
        return;
      }

      // Filter only FEED_ORDER or show all
      const orders = res.data.filter(r => r.request_type === "FEED_ORDER");
      if (!orders.length) {
        tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding:16px; color:#94a3b8;">No feed orders placed yet.</td></tr>`;
        return;
      }

      tbody.innerHTML = orders.map(o => {
        let statusBadge = "";
        if (o.status === "PENDING") {
          statusBadge = `<span class="badge" style="background:#fef3c7; color:#92400e; font-weight:700; padding:3px 8px; border-radius:6px;"><i class="fa-solid fa-hourglass-half"></i> Pending</span>`;
        } else if (o.status === "APPROVED") {
          statusBadge = `<span class="badge" style="background:#dcfce7; color:#166534; font-weight:700; padding:3px 8px; border-radius:6px;"><i class="fa-solid fa-circle-check"></i> Approved</span>`;
        } else if (o.status === "REJECTED") {
          statusBadge = `<span class="badge" style="background:#fee2e2; color:#991b1b; font-weight:700; padding:3px 8px; border-radius:6px;"><i class="fa-solid fa-circle-xmark"></i> Rejected</span>`;
        } else {
          statusBadge = `<span class="badge" style="background:#f1f5f9; color:#475569; font-weight:600; padding:3px 8px; border-radius:6px;">${escapeHtml(o.status)}</span>`;
        }

        const dateStr = o.created_at ? o.created_at.split(" ")[0] : "--";
        const amtStr = o.amount ? `₹${Number(o.amount).toFixed(2)}` : "--";
        const adminNoteStr = o.admin_note ? escapeHtml(o.admin_note) : "--";

        let actionHtml = "--";
        if (o.status === "PENDING") {
          actionHtml = `
            <button type="button" class="btn-outline" style="padding:3px 8px; font-size:0.75rem; border-color:#ef4444; color:#ef4444;" onclick="cancelFarmerRequest(${o.id})">
              <i class="fa-solid fa-ban"></i> Cancel
            </button>
          `;
        }

        return `
          <tr>
            <td>${dateStr}</td>
            <td><strong>${escapeHtml(o.feed_type || "--")}</strong></td>
            <td>${o.quantity || 0}</td>
            <td>${amtStr}</td>
            <td>${statusBadge}</td>
            <td style="font-size:0.8rem; color:#64748b;">${adminNoteStr}</td>
            <td>${actionHtml}</td>
          </tr>
        `;
      }).join("");
    })
    .catch(err => {
      console.error(err);
      tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding:16px; color:#ef4444;">Error loading feed orders.</td></tr>`;
    });
}

function cancelFarmerRequest(id) {
  if (!confirm("Are you sure you want to cancel this pending request?")) return;

  const uid = localStorage.getItem("user_id");
  const aid = localStorage.getItem("author_id") || "";

  fetch(`${API}/api/farmer/requests/${id}/cancel`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ user_id: uid, author_id: aid })
  })
    .then(res => res.json())
    .then(data => {
      alert(data.message || (data.success ? "Request cancelled." : "Failed to cancel."));
      if (data.success) {
        if (typeof loadFarmerFeedOrders === "function") loadFarmerFeedOrders();
        if (typeof loadFarmerPassbook === "function") loadFarmerPassbook();
        if (typeof loadFarmerCashAdvances === "function") loadFarmerCashAdvances();
      }
    })
    .catch(() => alert("Error cancelling request."));
}

// --- 4. Admin Requests Review & Approval (Author) ---
function loadAdminRequests() {
  const authorId = localStorage.getItem("author_id");
  const tbody = document.getElementById("adminRequestsTable");
  const pbTbody = document.getElementById("authorPbRequestsTable");

  if ((!tbody && !pbTbody) || !authorId) return;

  const profilesPanel = document.getElementById("profilesRequestsPanel");
  const isProfilesActive = profilesPanel && !profilesPanel.classList.contains("d-none");

  const adminStatusEl = document.getElementById("adminReqStatusFilter");
  const adminTypeEl = document.getElementById("adminReqTypeFilter");
  const pbStatusEl = document.getElementById("authorPbReqStatusFilter");
  const pbTypeEl = document.getElementById("authorPbReqTypeFilter");

  const statusSelect = isProfilesActive
    ? (adminStatusEl || pbStatusEl)
    : (pbStatusEl || adminStatusEl);
  const typeSelect = isProfilesActive
    ? (adminTypeEl || pbTypeEl)
    : (pbTypeEl || adminTypeEl);

  const statusVal = statusSelect ? statusSelect.value : "";
  const typeVal = typeSelect ? typeSelect.value : "";

  // Keep both dropdown sets in sync if they exist
  if (isProfilesActive) {
    if (pbStatusEl && statusSelect) pbStatusEl.value = statusSelect.value;
    if (pbTypeEl && typeSelect) pbTypeEl.value = typeSelect.value;
  } else {
    if (adminStatusEl && statusSelect) adminStatusEl.value = statusSelect.value;
    if (adminTypeEl && typeSelect) adminTypeEl.value = typeSelect.value;
  }

  const loadingHtml = `<tr><td colspan="8" style="text-align:center; padding:20px; color:#64748b;"><i class="fa-solid fa-spinner fa-spin"></i> Loading member requests...</td></tr>`;
  if (tbody) tbody.innerHTML = loadingHtml;
  if (pbTbody) pbTbody.innerHTML = loadingHtml;

  let url = `${API}/api/admin/requests?author_id=${encodeURIComponent(authorId)}`;
  if (statusVal) url += `&status=${encodeURIComponent(statusVal)}`;
  if (typeVal) url += `&request_type=${encodeURIComponent(typeVal)}`;

  const scopeSelect = document.getElementById("authorPbReqMemberScope");
  const selUser = document.getElementById("authorPassbookSupplierSelect");
  if (scopeSelect && scopeSelect.value === "SELECTED" && selUser && selUser.value.trim()) {
    url += `&user_id=${encodeURIComponent(selUser.value.trim())}`;
  }

  fetch(url, { credentials: "include" })
    .then(res => res.json())
    .then(res => {
      if (!res.success || !Array.isArray(res.data)) {
        let errHtml = "";
        if (res.error && (res.error.includes("Forbidden") || res.error.includes("Admin access required"))) {
          errHtml = `<tr><td colspan="8" style="text-align:center; padding:24px; color:#b91c1c; background:#fef2f2; border-radius:8px;">
            <i class="fa-solid fa-lock" style="font-size:1.6rem; color:#dc2626; margin-bottom:8px; display:block;"></i>
            <strong style="font-size:1rem;">Admin Session Required</strong><br>
            <span style="font-size:0.85rem; color:#64748b; margin-top:4px; display:inline-block;">You are currently logged in with a Farmer account (or your session expired). Center Admin credentials are required to view and approve member requests.</span><br>
            <button type="button" class="btn-primary" style="margin-top:12px; padding:6px 16px; font-size:0.85rem; border-radius:6px;" onclick="logout()">
              <i class="fa-solid fa-right-from-bracket"></i> Sign In as Center Admin
            </button>
          </td></tr>`;
        } else {
          errHtml = `<tr><td colspan="8" style="text-align:center; padding:20px; color:#ef4444;">Error loading requests: ${escapeHtml(res.error || "Failed")}</td></tr>`;
        }
        if (tbody) tbody.innerHTML = errHtml;
        if (pbTbody) pbTbody.innerHTML = errHtml;
        return;
      }

      // Count pending requests and update badges
      const pendingCount = res.data.filter(x => x.status === "PENDING").length;
      const badgeEl = document.getElementById("authorPendingReqBadge");
      const portalBadgeEl = document.getElementById("authorPortalReqBadge");
      const countEl = document.getElementById("authorRequestsHeaderCount");

      if (badgeEl) {
        if (pendingCount > 0) {
          badgeEl.innerText = pendingCount;
          badgeEl.style.display = "inline-block";
        } else {
          badgeEl.style.display = "none";
        }
      }

      if (portalBadgeEl) {
        portalBadgeEl.innerText = pendingCount;
        if (pendingCount > 0) {
          portalBadgeEl.style.display = "inline-block";
          portalBadgeEl.style.background = "#ef4444";
          portalBadgeEl.style.color = "#ffffff";
        } else {
          portalBadgeEl.style.display = "none";
        }
      }

      if (countEl) {
        countEl.innerText = `${pendingCount} Pending Review`;
        countEl.style.background = pendingCount > 0 ? "#fee2e2" : "#dcfce7";
        countEl.style.color = pendingCount > 0 ? "#991b1b" : "#166534";
      }

      if (!res.data.length) {
        const emptyHtml = `<tr><td colspan="8" style="text-align:center; padding:20px; color:#94a3b8;">No matching member requests found.</td></tr>`;
        if (tbody) tbody.innerHTML = emptyHtml;
        if (pbTbody) pbTbody.innerHTML = emptyHtml;
        return;
      }

      const html = res.data.map(r => {
        let typeBadge = "";
        let detailsHtml = "";

        if (r.request_type === "CASH_ADVANCE") {
          typeBadge = `<span class="badge" style="background:#fef3c7; color:#92400e; padding:3px 8px; border-radius:6px; font-weight:700;"><i class="fa-solid fa-hand-holding-dollar"></i> Cash Advance</span>`;
          detailsHtml = `<strong style="color:#b45309; font-size:0.95rem;">₹${Number(r.amount || 0).toFixed(2)}</strong>`;
        } else {
          typeBadge = `<span class="badge" style="background:#dcfce7; color:#166534; padding:3px 8px; border-radius:6px; font-weight:700;"><i class="fa-solid fa-wheat-awn"></i> Feed Order</span>`;
          const amtText = r.amount ? ` • ₹${Number(r.amount).toFixed(2)}` : "";
          detailsHtml = `<div><strong>${escapeHtml(r.feed_type || "--")}</strong></div><div style="font-size:0.8rem; color:#64748b;">${r.quantity || 0} Bags${amtText}</div>`;
        }

        let statusBadge = "";
        if (r.status === "PENDING") {
          statusBadge = `<span class="badge" style="background:#fef3c7; color:#92400e; padding:3px 8px; border-radius:6px; font-weight:700;"><i class="fa-solid fa-clock"></i> Pending</span>`;
        } else if (r.status === "APPROVED") {
          statusBadge = `<span class="badge" style="background:#dcfce7; color:#166534; padding:3px 8px; border-radius:6px; font-weight:700;"><i class="fa-solid fa-circle-check"></i> Approved</span>`;
        } else if (r.status === "REJECTED") {
          statusBadge = `<span class="badge" style="background:#fee2e2; color:#991b1b; padding:3px 8px; border-radius:6px; font-weight:700;"><i class="fa-solid fa-circle-xmark"></i> Rejected</span>`;
        } else {
          statusBadge = `<span class="badge" style="background:#f1f5f9; color:#475569; padding:3px 8px; border-radius:6px; font-weight:600;">${escapeHtml(r.status)}</span>`;
        }

        const dateStr = r.created_at ? r.created_at.split(" ")[0] : "--";
        const noteStr = r.note ? escapeHtml(r.note) : "<span style='color:#94a3b8;'>None</span>";

        let actionCol = "";
        if (r.status === "PENDING") {
          actionCol = `
            <div style="display:flex; gap:6px;">
              <button type="button" class="btn-success" style="padding:4px 8px; font-size:0.75rem;" onclick="adminApproveRequestAction(${r.id}, '${r.request_type}')" title="Approve and record atomically">
                <i class="fa-solid fa-check"></i> Approve
              </button>
              <button type="button" class="btn-outline" style="padding:4px 8px; font-size:0.75rem; border-color:#ef4444; color:#ef4444;" onclick="adminRejectRequestAction(${r.id}, '${r.request_type}')" title="Reject request">
                <i class="fa-solid fa-xmark"></i> Reject
              </button>
            </div>
          `;
        } else {
          actionCol = `<span style="font-size:0.8rem; color:#64748b;">${r.admin_note ? escapeHtml(r.admin_note) : "Decided"}</span>`;
        }

        return `
          <tr>
            <td><strong>#${r.id}</strong></td>
            <td>
              <div><strong>${escapeHtml(r.user_name || r.user_id)}</strong></div>
              <small style="color:#64748b;">ID: ${escapeHtml(r.user_id)} ${r.user_phone ? '• ' + escapeHtml(r.user_phone) : ''}</small>
            </td>
            <td>${typeBadge}</td>
            <td>${detailsHtml}</td>
            <td style="font-size:0.82rem;">${noteStr}</td>
            <td>${statusBadge}</td>
            <td>${dateStr}</td>
            <td>${actionCol}</td>
          </tr>
        `;
      }).join("");

      if (tbody) tbody.innerHTML = html;
      if (pbTbody) pbTbody.innerHTML = html;
    })
    .catch(err => {
      console.error("Error in loadAdminRequests:", err);
      const errHtml = `<tr><td colspan="8" style="text-align:center; padding:20px; color:#ef4444;">Network error loading requests.</td></tr>`;
      if (tbody) tbody.innerHTML = errHtml;
      if (pbTbody) pbTbody.innerHTML = errHtml;
    });
}

function adminApproveRequestAction(id, type) {
  const authorId = localStorage.getItem("author_id");
  const typeLabel = type === "CASH_ADVANCE" ? "Cash Advance" : "Feed Order";
  const note = prompt(`Approve this ${typeLabel}?\n\nEnter optional note for member:`, "Approved by Collection Center");
  if (note === null) return; // User cancelled prompt

  fetch(`${API}/api/admin/requests/${id}/approve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ author_id: authorId, admin_note: note })
  })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        alert(data.message || "Request approved and ledger record created successfully!");
        loadAdminRequests();
        if (typeof loadFeedTypes === "function") loadFeedTypes();
        // Auto-create ledger debit is handled atomically by backend, now refresh passbook ledger:
        loadAuthorPassbook();
      } else {
        alert(data.error || "Approval failed.");
      }
    })
    .catch(err => {
      console.error(err);
      alert("Error processing approval.");
    });
}

function adminRejectRequestAction(id, type) {
  const authorId = localStorage.getItem("author_id");
  const typeLabel = type === "CASH_ADVANCE" ? "Cash Advance" : "Feed Order";
  const note = prompt(`Reject this ${typeLabel}?\n\nEnter reason for rejection:`, "Rejected by Center Admin");
  if (note === null) return;

  fetch(`${API}/api/admin/requests/${id}/reject`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ author_id: authorId, admin_note: note })
  })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        alert(data.message || "Request rejected.");
        loadAdminRequests();
      } else {
        alert(data.error || "Failed to reject request.");
      }
    })
    .catch(err => {
      console.error(err);
      alert("Error rejecting request.");
    });
}

// --- 5. Admin Direct Disburse Advance (Passbook Section) with Cap Blocking ---
let _authorCurrentAdvMaxEligible = 0;

function checkAuthorAdvLimit() {
  const amtInput = document.getElementById("authorAdvAmount");
  const warnEl = document.getElementById("authorAdvLimitWarning");
  if (!amtInput || !warnEl) return;

  const val = parseFloat(amtInput.value);
  if (_authorCurrentAdvMaxEligible > 0 && !isNaN(val) && val > _authorCurrentAdvMaxEligible) {
    warnEl.style.display = "block";
    warnEl.innerText = `⚠️ Amount exceeds max eligible advance of ₹${_authorCurrentAdvMaxEligible.toFixed(2)} (Cap limit)`;
  } else {
    warnEl.style.display = "none";
    warnEl.innerText = "";
  }
}

function openAuthorDisburseAdvanceModal() {
  const select = document.getElementById("authorPassbookSupplierSelect");
  const userId = select ? select.value.trim() : "";
  const aid = localStorage.getItem("author_id");

  if (!userId) {
    alert("Please select a supplier member from the dropdown first.");
    if (select) select.focus();
    return;
  }

  const modal = document.getElementById("authorDisburseAdvanceModal");
  if (modal) modal.style.display = "flex";

  const memberNameEl = document.getElementById("authorAdvMemberName");
  const earnEl = document.getElementById("authorAdv15dEarnings");
  const capEl = document.getElementById("authorAdvCapPercent");
  const maxEl = document.getElementById("authorAdvMaxEligible");
  const amtInput = document.getElementById("authorAdvAmount");
  const dateInput = document.getElementById("authorAdvDate");
  const noteInput = document.getElementById("authorAdvNote");
  const warnEl = document.getElementById("authorAdvLimitWarning");

  _authorCurrentAdvMaxEligible = 0;
  if (warnEl) {
    warnEl.style.display = "none";
    warnEl.innerText = "";
  }

  const selectedText = select.options[select.selectedIndex] ? select.options[select.selectedIndex].text : userId;
  if (memberNameEl) memberNameEl.innerText = selectedText;
  if (earnEl) earnEl.innerText = "Calculating...";
  if (maxEl) maxEl.innerText = "Calculating...";
  if (amtInput) amtInput.value = "";
  if (noteInput) noteInput.value = "";
  if (dateInput) {
    const today = new Date();
    dateInput.value = today.toISOString().split("T")[0];
  }

  // Calculate 15-day revenue & center cap
  const today = new Date();
  const pastDate = new Date();
  pastDate.setDate(today.getDate() - 15);
  const fromDate = pastDate.toISOString().split("T")[0];
  const toDate = today.toISOString().split("T")[0];

  Promise.all([
    fetch(`${API}/get_author_profile/${encodeURIComponent(aid)}`).then(r => r.json()).catch(() => ({})),
    fetch(`${API}/payment_report?from_date=${fromDate}&to_date=${toDate}&user_id=${encodeURIComponent(userId)}&author_id=${encodeURIComponent(aid)}`).then(r => r.json()).catch(() => ({}))
  ]).then(([authorRes, payRes]) => {
    let capPct = 50.0;
    if (authorRes && authorRes.success && authorRes.data && authorRes.data.advance_cap_percent !== undefined) {
      capPct = Number(authorRes.data.advance_cap_percent);
    }
    const earnings15d = (payRes && payRes.success && payRes.milk_total) ? Number(payRes.milk_total) : 0;
    const maxAllowed = Math.round(((earnings15d * capPct) / 100.0) * 100) / 100;
    _authorCurrentAdvMaxEligible = maxAllowed;

    if (earnEl) earnEl.innerText = `₹${earnings15d.toFixed(2)}`;
    if (capEl) capEl.innerText = `${capPct.toFixed(0)}%`;
    if (maxEl) maxEl.innerText = `₹${maxAllowed.toFixed(2)}`;
  }).catch(() => {
    if (earnEl) earnEl.innerText = "₹0.00";
    if (maxEl) maxEl.innerText = "₹0.00";
    _authorCurrentAdvMaxEligible = 0;
  });
}

function closeAuthorDisburseAdvanceModal() {
  const modal = document.getElementById("authorDisburseAdvanceModal");
  if (modal) modal.style.display = "none";
}

function submitAuthorDisburseAdvance() {
  const select = document.getElementById("authorPassbookSupplierSelect");
  const userId = select ? select.value.trim() : "";
  const aid = localStorage.getItem("author_id");
  const amtInput = document.getElementById("authorAdvAmount");
  const dateInput = document.getElementById("authorAdvDate");
  const noteInput = document.getElementById("authorAdvNote");
  const btn = document.getElementById("btnAuthorSubmitAdvance");

  if (!userId) {
    alert("Please select a supplier member first.");
    return;
  }

  const amount = amtInput ? parseFloat(amtInput.value) : 0;
  if (!amount || amount <= 0) {
    alert("Please enter a valid advance amount greater than ₹0.");
    if (amtInput) amtInput.focus();
    return;
  }

  // Block over-limit amounts based on recent milk revenue cap
  if (_authorCurrentAdvMaxEligible > 0 && amount > _authorCurrentAdvMaxEligible) {
    alert(`Over-limit advance blocked!\n\nThe requested amount of ₹${amount.toFixed(2)} exceeds the member's eligible cap of ₹${_authorCurrentAdvMaxEligible.toFixed(2)} based on recent milk revenue.`);
    if (amtInput) amtInput.focus();
    return;
  }

  const advDate = dateInput ? dateInput.value : "";
  const note = noteInput ? noteInput.value.trim() : "";

  if (btn) {
    btn.disabled = true;
    btn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Disbursing...`;
  }

  fetch(`${API}/api/admin/issue_advance`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({
      author_id: aid,
      user_id: userId,
      amount: amount,
      date: advDate,
      note: note
    })
  })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        alert(data.message || "Cash advance disbursed successfully! Ledger debited.");
        closeAuthorDisburseAdvanceModal();
        loadAuthorPassbook();
      } else {
        alert(data.error || "Failed to disburse advance.");
      }
    })
    .catch(err => {
      console.error(err);
      alert("Error disbursing cash advance.");
    })
    .finally(() => {
      if (btn) {
        btn.disabled = false;
        btn.innerHTML = `<i class="fa-solid fa-hand-holding-dollar"></i> Disburse Advance`;
      }
    });
}


// --- 6. Feed Entry Member Orders Integration ---
function checkPendingFeedOrdersBadge() {
  const authorId = localStorage.getItem("author_id");
  if (!authorId) return;

  fetch(`${API}/api/admin/requests?author_id=${encodeURIComponent(authorId)}&request_type=FEED_ORDER&status=PENDING`, { credentials: "include" })
    .then(res => res.json())
    .then(res => {
      if (!res.success || !Array.isArray(res.data)) return;
      const count = res.data.length;
      const tabBadge = document.getElementById("feedOrderPendingBadge");
      const sideBadge = document.getElementById("sidebarFeedOrdersBadge");

      if (tabBadge) {
        if (count > 0) {
          tabBadge.innerText = count;
          tabBadge.style.display = "inline-block";
        } else {
          tabBadge.style.display = "none";
        }
      }
      if (sideBadge) {
        if (count > 0) {
          sideBadge.innerText = count;
          sideBadge.style.display = "inline-block";
        } else {
          sideBadge.style.display = "none";
        }
      }
    })
    .catch(err => console.debug("Error checking feed orders count:", err));
}

function loadAdminFeedOrders() {
  const authorId = localStorage.getItem("author_id");
  const tbody = document.getElementById("adminFeedOrdersTable");
  const statusFilter = document.getElementById("feedOrderStatusFilter");

  if (!tbody || !authorId) return;

  const status = statusFilter ? statusFilter.value : "";
  tbody.innerHTML = `<tr><td colspan="9" style="text-align:center; padding:20px; color:#64748b;"><i class="fa-solid fa-spinner fa-spin"></i> Loading member feed orders...</td></tr>`;

  let url = `${API}/api/admin/requests?author_id=${encodeURIComponent(authorId)}&request_type=FEED_ORDER`;
  if (status) {
    url += `&status=${encodeURIComponent(status)}`;
  }

  fetch(url, { credentials: "include" })
    .then(res => res.json())
    .then(res => {
      if (!res.success || !Array.isArray(res.data)) {
        tbody.innerHTML = `<tr><td colspan="9" style="text-align:center; padding:20px; color:#ef4444;">Error loading feed orders: ${escapeHtml(res.error || "Failed")}</td></tr>`;
        return;
      }

      // Update badge counts
      checkPendingFeedOrdersBadge();

      if (!res.data.length) {
        tbody.innerHTML = `<tr><td colspan="9" style="text-align:center; padding:24px; color:#94a3b8;"><i class="fa-solid fa-box-open" style="font-size:1.5rem; margin-bottom:6px; display:block;"></i>No ${status ? status.toLowerCase() : ""} feed orders found.</td></tr>`;
        return;
      }

      tbody.innerHTML = res.data.map(order => {
        let statusBadge = "";
        if (order.status === "PENDING") {
          statusBadge = `<span class="badge" style="background:#fef3c7; color:#92400e; padding:3px 8px; border-radius:6px; font-weight:700;"><i class="fa-solid fa-clock"></i> Pending</span>`;
        } else if (order.status === "APPROVED") {
          statusBadge = `<span class="badge" style="background:#dcfce7; color:#166534; padding:3px 8px; border-radius:6px; font-weight:700;"><i class="fa-solid fa-circle-check"></i> Approved</span>`;
        } else if (order.status === "REJECTED") {
          statusBadge = `<span class="badge" style="background:#fee2e2; color:#991b1b; padding:3px 8px; border-radius:6px; font-weight:700;"><i class="fa-solid fa-circle-xmark"></i> Rejected</span>`;
        } else {
          statusBadge = `<span class="badge" style="background:#f1f5f9; color:#475569; padding:3px 8px; border-radius:6px; font-weight:600;">${escapeHtml(order.status)}</span>`;
        }

        const dateStr = order.created_at ? order.created_at.split(" ")[0] : "--";
        const estAmount = order.amount ? `₹${Number(order.amount).toFixed(2)}` : `<span style="color:#94a3b8;">--</span>`;
        const noteStr = order.note ? escapeHtml(order.note) : `<span style="color:#94a3b8;">None</span>`;

        let actionCol = "";
        if (order.status === "PENDING") {
          actionCol = `
            <div style="display:flex; gap:6px; justify-content:center;">
              <button type="button" class="btn-success" style="padding:4px 8px; font-size:0.75rem;" onclick="adminApproveFeedOrder(${order.id})" title="Approve order and deduct inventory">
                <i class="fa-solid fa-check"></i> Approve
              </button>
              <button type="button" class="btn-outline" style="padding:4px 8px; font-size:0.75rem; border-color:#ef4444; color:#ef4444;" onclick="adminRejectFeedOrder(${order.id})" title="Reject order">
                <i class="fa-solid fa-xmark"></i> Reject
              </button>
            </div>
          `;
        } else {
          actionCol = `<span style="font-size:0.8rem; color:#64748b;">${order.admin_note ? escapeHtml(order.admin_note) : "Completed"}</span>`;
        }

        return `
          <tr>
            <td><strong>#${order.id}</strong></td>
            <td>
              <div><strong>${escapeHtml(order.user_name || order.user_id)}</strong></div>
              <small style="color:#64748b;">ID: ${escapeHtml(order.user_id)} ${order.user_phone ? '• ' + escapeHtml(order.user_phone) : ''}</small>
            </td>
            <td><strong style="color:#0f766e;">${escapeHtml(order.feed_type || "--")}</strong></td>
            <td style="text-align:center;"><span style="font-weight:700; font-size:1rem; color:#1e293b;">${order.quantity || 0}</span> <span style="font-size:0.75rem; color:#64748b;">bags</span></td>
            <td style="text-align:right; font-weight:600;">${estAmount}</td>
            <td style="font-size:0.82rem; max-width:180px; word-break:break-word;">${noteStr}</td>
            <td style="text-align:center;">${statusBadge}</td>
            <td style="font-size:0.82rem; color:#475569;">${dateStr}</td>
            <td style="text-align:center;">${actionCol}</td>
          </tr>
        `;
      }).join("");
    })
    .catch(err => {
      console.error(err);
      tbody.innerHTML = `<tr><td colspan="9" style="text-align:center; padding:20px; color:#ef4444;">Network error loading feed orders.</td></tr>`;
    });
}

function adminApproveFeedOrder(id) {
  const authorId = localStorage.getItem("author_id");
  const note = prompt("Approve this member cattle feed order?\n\nEnter optional note for member (e.g. Ready for collection):", "Approved. Ready for collection.");
  if (note === null) return;

  fetch(`${API}/api/admin/requests/${id}/approve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ author_id: authorId, admin_note: note })
  })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        alert(data.message || "Feed order approved and deducted from center inventory!");
        loadAdminFeedOrders();
        checkPendingFeedOrdersBadge();
        if (typeof loadFeedTypes === "function") loadFeedTypes();
        if (typeof loadRecentFeed === "function") loadRecentFeed();
      } else {
        alert(data.error || "Approval failed.");
      }
    })
    .catch(err => {
      console.error(err);
      alert("Error approving feed order.");
    });
}

function adminRejectFeedOrder(id) {
  const authorId = localStorage.getItem("author_id");
  const note = prompt("Reject this member feed order?\n\nEnter reason for rejection (e.g. Out of stock):", "Out of stock / please contact center");
  if (note === null) return;

  fetch(`${API}/api/admin/requests/${id}/reject`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ author_id: authorId, admin_note: note })
  })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        alert(data.message || "Feed order rejected.");
        loadAdminFeedOrders();
        checkPendingFeedOrdersBadge();
      } else {
        alert(data.error || "Failed to reject feed order.");
      }
    })
    .catch(err => {
      console.error(err);
      alert("Error rejecting feed order.");
    });
}

/* ============================================================
   5. ANIMAL PROFILES CONTROLLER (ADMIN & FARMER)
   ============================================================ */

function getAnimalStatusChip(status) {
  const s = (status || "MILKING").toUpperCase();
  let cls = "chip-milking";
  let icon = "fa-circle-check";
  if (s === "DRY") { cls = "chip-dry"; icon = "fa-circle-pause"; }
  else if (s === "PREGNANT") { cls = "chip-pregnant"; icon = "fa-heart"; }
  else if (s === "SOLD") { cls = "chip-sold"; icon = "fa-handshake"; }
  else if (s === "DEAD") { cls = "chip-dead"; icon = "fa-circle-xmark"; }
  return `<span class="animal-status-chip ${cls}"><i class="fa-solid ${icon}"></i> ${s}</span>`;
}

function getAnimalStageBadge(stage) {
  if (!stage) return "";
  let cls = "stage-other";
  if (stage === "Early") cls = "stage-early";
  else if (stage === "Mid") cls = "stage-mid";
  else if (stage === "Late") cls = "stage-late";
  return `<span class="animal-stage-badge ${cls}">${stage} Stage</span>`;
}

/* ------------------------------------------------------------
   ADMIN (AUTHOR) ANIMAL MANAGEMENT
   ------------------------------------------------------------ */
let currentAuthorAnimalsList = [];

function switchProfilesTab(tab) {
  const membersTabBtn = document.getElementById("btnProfilesMembers");
  const cattleTabBtn = document.getElementById("btnProfilesCattle");
  const requestsTabBtn = document.getElementById("btnProfilesRequests");
  const membersPanel = document.getElementById("profilesMembersPanel");
  const cattlePanel = document.getElementById("profilesCattlePanel");
  const requestsPanel = document.getElementById("profilesRequestsPanel");

  if (!membersPanel || !cattlePanel) return;

  if (tab === "cattle") {
    membersPanel.classList.add("d-none");
    cattlePanel.classList.remove("d-none");
    if (requestsPanel) requestsPanel.classList.add("d-none");
    if (cattleTabBtn) {
      cattleTabBtn.classList.remove("profile-tab-btn-inactive");
      cattleTabBtn.classList.add("profile-tab-btn-active");
    }
    if (membersTabBtn) {
      membersTabBtn.classList.remove("profile-tab-btn-active");
      membersTabBtn.classList.add("profile-tab-btn-inactive");
    }
    if (requestsTabBtn) {
      requestsTabBtn.classList.remove("profile-tab-btn-active");
      requestsTabBtn.classList.add("profile-tab-btn-inactive");
    }
    loadAuthorAnimals();
  } else if (tab === "requests") {
    membersPanel.classList.add("d-none");
    cattlePanel.classList.add("d-none");
    if (requestsPanel) requestsPanel.classList.remove("d-none");
    if (requestsTabBtn) {
      requestsTabBtn.classList.remove("profile-tab-btn-inactive");
      requestsTabBtn.classList.add("profile-tab-btn-active");
    }
    if (membersTabBtn) {
      membersTabBtn.classList.remove("profile-tab-btn-active");
      membersTabBtn.classList.add("profile-tab-btn-inactive");
    }
    if (cattleTabBtn) {
      cattleTabBtn.classList.remove("profile-tab-btn-active");
      cattleTabBtn.classList.add("profile-tab-btn-inactive");
    }
    if (typeof loadAdminRequests === "function") loadAdminRequests();
    if (typeof loadUpdateRequests === "function") loadUpdateRequests();
  } else {
    cattlePanel.classList.add("d-none");
    membersPanel.classList.remove("d-none");
    if (requestsPanel) requestsPanel.classList.add("d-none");
    if (membersTabBtn) {
      membersTabBtn.classList.remove("profile-tab-btn-inactive");
      membersTabBtn.classList.add("profile-tab-btn-active");
    }
    if (cattleTabBtn) {
      cattleTabBtn.classList.remove("profile-tab-btn-active");
      cattleTabBtn.classList.add("profile-tab-btn-inactive");
    }
    if (requestsTabBtn) {
      requestsTabBtn.classList.remove("profile-tab-btn-active");
      requestsTabBtn.classList.add("profile-tab-btn-inactive");
    }
    loadNavAuthorUsers();
    fetchNextNavUserId();
  }
}

function fetchAuthorCattleCount() {
  const authorId = localStorage.getItem("author_id");
  const cattleBadge = document.getElementById("authorCattleCountBadge");
  if (!authorId || !cattleBadge) return;
  fetch(`${API}/api/farmer/animals?author_id=${encodeURIComponent(authorId)}&is_admin=1`, { credentials: "include" })
    .then(res => res.json())
    .then(res => {
      if (res.success && Array.isArray(res.data)) {
        cattleBadge.textContent = `${res.data.length} Head`;
      }
    })
    .catch(() => {});
}

function viewMemberAnimals(userId) {
  showSection('authorProfilesSection');
  switchProfilesTab('cattle');
  loadAuthorAnimals(userId);
}

function loadAuthorAnimals(targetUserId = null) {
  const authorId = localStorage.getItem("author_id");
  if (!authorId) return;

  const grid = document.getElementById("authorAnimalsGrid");
  if (!grid) return;

  // Also ensure member filter dropdown is populated
  populateAuthorAnimalMemberFilter();

  if (targetUserId !== null) {
    const memberFilterSelect = document.getElementById("authorAnimalMemberFilter");
    if (memberFilterSelect) {
      memberFilterSelect.value = targetUserId;
    }
  }

  const memberFilter = document.getElementById("authorAnimalMemberFilter") ? document.getElementById("authorAnimalMemberFilter").value : "";
  const statusFilter = document.getElementById("authorAnimalStatusFilter") ? document.getElementById("authorAnimalStatusFilter").value : "";
  const speciesFilter = document.getElementById("authorAnimalSpeciesFilter") ? document.getElementById("authorAnimalSpeciesFilter").value : "";

  let url = `${API}/api/farmer/animals?author_id=${encodeURIComponent(authorId)}&is_admin=1`;
  if (memberFilter) url += `&user_id=${encodeURIComponent(memberFilter)}`;
  if (statusFilter) url += `&status=${encodeURIComponent(statusFilter)}`;
  if (speciesFilter) url += `&species=${encodeURIComponent(speciesFilter)}`;

  grid.innerHTML = `<div class="animals-loading-card"><i class="fa-solid fa-spinner fa-spin"></i> Loading animal profiles...</div>`;

  fetch(url, { credentials: "include" })
    .then(res => res.json())
    .then(res => {
      if (!res.success) {
        grid.innerHTML = `<div class="animals-empty-state"><i class="fa-solid fa-triangle-exclamation"></i> ${safeText(res.error || "Failed to load animals")}</div>`;
        return;
      }

      currentAuthorAnimalsList = res.data || [];
      const cattleBadge = document.getElementById("authorCattleCountBadge");
      if (cattleBadge) {
        cattleBadge.textContent = `${currentAuthorAnimalsList.length} Head`;
      }
      if (currentAuthorAnimalsList.length === 0) {
        grid.innerHTML = `
          <div class="animals-empty-state">
            <i class="fa-solid fa-cow icon-empty-cow"></i>
            <h4 class="empty-title">No animals registered yet</h4>
            <p class="empty-sub">Click "+ Register Animal" above to add cattle for your collection center members.</p>
          </div>
        `;
        return;
      }

      grid.innerHTML = currentAuthorAnimalsList.map(a => renderAnimalCardHtml(a, true)).join("");
    })
    .catch(err => {
      console.error("Error loading animals:", err);
      grid.innerHTML = `<div class="animals-empty-state"><i class="fa-solid fa-triangle-exclamation"></i> Error loading animal records.</div>`;
    });
}

function populateAuthorAnimalMemberFilter() {
  const authorId = localStorage.getItem("author_id");
  const filterSelect = document.getElementById("authorAnimalMemberFilter");
  const formMemberSelect = document.getElementById("authorAnimalUserId");
  if (!authorId || !filterSelect) return;

  if (filterSelect.options.length <= 1) {
    fetch(`${API}/get_users_by_author/${authorId}`)
      .then(res => res.json())
      .then(users => {
        if (!Array.isArray(users)) return;
        let optHtml = `<option value="">-- All Center Members --</option>`;
        let formOptHtml = `<option value="">-- Select Member --</option>`;
        users.forEach(u => {
          const label = `${u.user_id} - ${u.user_name || "Member"}`;
          optHtml += `<option value="${u.user_id}">${label}</option>`;
          formOptHtml += `<option value="${u.user_id}">${label}</option>`;
        });
        filterSelect.innerHTML = optHtml;
        if (formMemberSelect) formMemberSelect.innerHTML = formOptHtml;
      })
      .catch(err => console.error("Error loading members for animal filter:", err));
  }
}

function renderAnimalCardHtml(a, isAdmin) {
  const species = (a.species || "COW").toUpperCase();
  const avatarClass = species === "BUFFALO" ? "buffalo" : "cow";
  const speciesIcon = species === "BUFFALO" ? "fa-water" : "fa-cow";
  const statusChip = getAnimalStatusChip(a.status);
  const stageBadge = getAnimalStageBadge(a.lactation_stage);

  const dimText = a.days_in_milk !== null && a.days_in_milk !== undefined
    ? `${a.days_in_milk} days`
    : (a.last_calving_date ? "N/A" : "Not recorded");

  const calvingText = a.last_calving_date ? a.last_calving_date : "No date";
  const ownerLabel = a.user_name ? `${a.user_name} (${a.user_id})` : `Member #${a.user_id}`;

  const editFn = isAdmin ? `openAuthorAnimalModal(${a.id})` : `openFarmerAnimalModal(${a.id})`;
  const statusChangeFn = isAdmin ? `changeAnimalStatusPrompt(${a.id}, true)` : `changeAnimalStatusPrompt(${a.id}, false)`;

  return `
    <div class="animal-card">
      <div>
        <div class="animal-header">
          <div class="animal-title-area">
            <div class="animal-avatar ${avatarClass}">
              <i class="fa-solid ${speciesIcon}"></i>
            </div>
            <div>
              <span class="animal-tag">#${a.tag_no}</span>
              <div class="animal-name">${a.name || species}</div>
              <div class="animal-breed">${a.breed || "Standard Breed"} &bull; ${species}</div>
            </div>
          </div>
          <div>
            ${statusChip}
          </div>
        </div>

        ${isAdmin ? `<div class="member-owner-tag"><i class="fa-solid fa-user"></i> <b>Owner:</b> ${ownerLabel}</div>` : ""}

        <div class="animal-stats-strip">
          <div>
            <div class="animal-stat-label">Lactation No.</div>
            <div class="animal-stat-val">L-${a.lactation_no || 1}</div>
          </div>
          <div>
            <div class="animal-stat-label">Days in Milk</div>
            <div class="animal-stat-val">${dimText} ${stageBadge}</div>
          </div>
          <div>
            <div class="animal-stat-label">Last Calved</div>
            <div class="animal-stat-val">${calvingText}</div>
          </div>
          <div>
            <div class="animal-stat-label">Born / Age</div>
            <div class="animal-stat-val">${a.date_of_birth ? a.date_of_birth : "Not specified"}</div>
          </div>
        </div>

        ${a.notes ? `<div class="animal-notes"><i class="fa-regular fa-note-sticky"></i> "${a.notes}"</div>` : ""}
      </div>

      <div class="animal-actions">
        <button type="button" class="animal-btn-status" onclick="${statusChangeFn}" title="Change status to SOLD or DEAD">
          <i class="fa-solid fa-arrows-rotate"></i> Change Status
        </button>
        <button type="button" class="animal-btn-edit" onclick="${editFn}" title="Edit animal details">
          <i class="fa-solid fa-pen"></i> Edit
        </button>
      </div>
    </div>
  `;
}

function openAuthorAnimalModal(animalId = null, prefillUserId = null) {
  const modal = document.getElementById("authorAnimalModal");
  const form = document.getElementById("authorAnimalForm");
  const title = document.getElementById("authorAnimalModalTitle");
  const editIdField = document.getElementById("authorAnimalEditId");
  if (!modal || !form) return;

  populateAuthorAnimalMemberFilter();
  form.reset();

  if (animalId) {
    const a = currentAuthorAnimalsList.find(item => item.id === animalId);
    if (!a) return;
    title.innerHTML = `<i class="fa-solid fa-pen-to-square cert-modal-icon"></i> Edit Animal #${safeText(a.tag_no)}`;
    editIdField.value = a.id;

    if (document.getElementById("authorAnimalUserId")) {
      document.getElementById("authorAnimalUserId").value = a.user_id;
      document.getElementById("authorAnimalUserId").disabled = true;
    }
    document.getElementById("authorAnimalTagNo").value = a.tag_no || "";
    document.getElementById("authorAnimalName").value = a.name || "";
    document.getElementById("authorAnimalSpecies").value = a.species || "COW";
    document.getElementById("authorAnimalBreed").value = a.breed || "";
    document.getElementById("authorAnimalDob").value = a.date_of_birth || "";
    document.getElementById("authorAnimalLactation").value = a.lactation_no || 1;
    document.getElementById("authorAnimalCalvingDate").value = a.last_calving_date || "";
    document.getElementById("authorAnimalStatus").value = a.status || "MILKING";
    document.getElementById("authorAnimalNotes").value = a.notes || "";
  } else {
    title.innerHTML = `<i class="fa-solid fa-cow cert-modal-icon"></i> Register Animal Profile`;
    editIdField.value = "";
    const userSel = document.getElementById("authorAnimalUserId");
    if (userSel) {
      userSel.disabled = false;
      if (prefillUserId) {
        userSel.value = prefillUserId;
      }
    }
  }

  modal.style.display = "flex";
}

function closeAuthorAnimalModal() {
  const modal = document.getElementById("authorAnimalModal");
  if (modal) modal.style.display = "none";
}

function submitAuthorAnimalForm(e) {
  e.preventDefault();
  const authorId = localStorage.getItem("author_id");
  const editId = document.getElementById("authorAnimalEditId").value;
  const userId = document.getElementById("authorAnimalUserId").value;
  const tagNo = document.getElementById("authorAnimalTagNo").value.trim();
  const name = document.getElementById("authorAnimalName").value.trim();
  const species = document.getElementById("authorAnimalSpecies").value;
  const breed = document.getElementById("authorAnimalBreed").value.trim();
  const dob = document.getElementById("authorAnimalDob").value;
  const lactationNo = parseInt(document.getElementById("authorAnimalLactation").value, 10) || 1;
  const calvingDate = document.getElementById("authorAnimalCalvingDate").value;
  const status = document.getElementById("authorAnimalStatus").value;
  const notes = document.getElementById("authorAnimalNotes").value.trim();

  if (!userId) {
    alert("Please select a Member Owner");
    return;
  }
  if (!tagNo) {
    alert("Please enter Tag / Ear number");
    return;
  }

  const payload = {
    author_id: authorId,
    user_id: userId,
    tag_no: tagNo,
    name: name,
    species: species,
    breed: breed,
    date_of_birth: dob || null,
    lactation_no: lactationNo,
    last_calving_date: calvingDate || null,
    status: status,
    notes: notes,
    is_admin: 1
  };

  const btn = document.getElementById("btnAuthorAnimalSubmit");
  if (btn) btn.disabled = true;

  const url = editId ? `${API}/api/farmer/animals/${editId}` : `${API}/api/farmer/animals`;
  const method = editId ? "PUT" : "POST";

  fetch(url, {
    method: method,
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify(payload)
  })
    .then(res => res.json())
    .then(res => {
      if (btn) btn.disabled = false;
      if (res.success) {
        alert(res.message || "Animal saved successfully.");
        closeAuthorAnimalModal();
        loadAuthorAnimals();
        loadNavAuthorUsers();
        if (activeModalMember && String(activeModalMember.user_id) === String(userId)) {
          openMemberFullDetailsModal(userId);
        }
      } else {
        alert(res.error || "Failed to save animal.");
      }
    })
    .catch(err => {
      if (btn) btn.disabled = false;
      console.error("Error submitting animal form:", err);
      alert("Error saving animal profile.");
    });
}

/* ------------------------------------------------------------
   FARMER (MEMBER) ANIMAL MANAGEMENT
   ------------------------------------------------------------ */
let currentFarmerAnimalsList = [];

function loadFarmerAnimals() {
  const userId = localStorage.getItem("user_id");
  const authorId = localStorage.getItem("author_id") || "";
  if (!userId) return;

  const grid = document.getElementById("userAnimalsGrid");
  if (!grid) return;

  const statusFilter = document.getElementById("userAnimalStatusFilter") ? document.getElementById("userAnimalStatusFilter").value : "";
  const speciesFilter = document.getElementById("userAnimalSpeciesFilter") ? document.getElementById("userAnimalSpeciesFilter").value : "";

  let url = `${API}/api/farmer/animals?user_id=${encodeURIComponent(userId)}&author_id=${encodeURIComponent(authorId)}`;
  if (statusFilter) url += `&status=${encodeURIComponent(statusFilter)}`;
  if (speciesFilter) url += `&species=${encodeURIComponent(speciesFilter)}`;

  grid.innerHTML = `<div class="animals-loading-card"><i class="fa-solid fa-spinner fa-spin"></i> Loading your animal profiles...</div>`;

  fetch(url, { credentials: "include" })
    .then(res => res.json())
    .then(res => {
      if (!res.success) {
        grid.innerHTML = `<div class="animals-empty-state"><i class="fa-solid fa-triangle-exclamation"></i> ${safeText(res.error || "Failed to load animals")}</div>`;
        return;
      }

      currentFarmerAnimalsList = res.data || [];
      if (currentFarmerAnimalsList.length === 0) {
        grid.innerHTML = `
          <div class="animals-empty-state">
            <i class="fa-solid fa-cow icon-empty-cow"></i>
            <h4 class="empty-title">No animals registered yet</h4>
            <p class="empty-sub">Add your dairy cattle to track calving dates and lactation stages.</p>
          </div>
        `;
        return;
      }

      grid.innerHTML = currentFarmerAnimalsList.map(a => renderAnimalCardHtml(a, false)).join("");
    })
    .catch(err => {
      console.error("Error loading farmer animals:", err);
      grid.innerHTML = `<div class="animals-empty-state"><i class="fa-solid fa-triangle-exclamation"></i> Error loading your animal records.</div>`;
    });
}

function openFarmerAnimalModal(animalId = null) {
  const modal = document.getElementById("userAnimalModal");
  const form = document.getElementById("userAnimalForm");
  const title = document.getElementById("userAnimalModalTitle");
  const editIdField = document.getElementById("userAnimalEditId");
  if (!modal || !form) return;

  form.reset();

  if (animalId) {
    const a = currentFarmerAnimalsList.find(item => item.id === animalId);
    if (!a) return;
    title.innerHTML = `<i class="fa-solid fa-pen-to-square cert-modal-icon"></i> Edit Cattle #${safeText(a.tag_no)}`;
    editIdField.value = a.id;

    document.getElementById("userAnimalTagNo").value = a.tag_no || "";
    document.getElementById("userAnimalName").value = a.name || "";
    document.getElementById("userAnimalSpecies").value = a.species || "COW";
    document.getElementById("userAnimalBreed").value = a.breed || "";
    document.getElementById("userAnimalDob").value = a.date_of_birth || "";
    document.getElementById("userAnimalLactation").value = a.lactation_no || 1;
    document.getElementById("userAnimalCalvingDate").value = a.last_calving_date || "";
    document.getElementById("userAnimalStatus").value = a.status || "MILKING";
    document.getElementById("userAnimalNotes").value = a.notes || "";
  } else {
    title.innerHTML = `<i class="fa-solid fa-cow cert-modal-icon"></i> Register Animal Profile`;
    editIdField.value = "";
  }

  modal.style.display = "flex";
}

function closeFarmerAnimalModal() {
  const modal = document.getElementById("userAnimalModal");
  if (modal) modal.style.display = "none";
}

function submitFarmerAnimalForm(e) {
  e.preventDefault();
  const userId = localStorage.getItem("user_id");
  const authorId = localStorage.getItem("author_id") || "";
  const editId = document.getElementById("userAnimalEditId").value;
  const tagNo = document.getElementById("userAnimalTagNo").value.trim();
  const name = document.getElementById("userAnimalName").value.trim();
  const species = document.getElementById("userAnimalSpecies").value;
  const breed = document.getElementById("userAnimalBreed").value.trim();
  const dob = document.getElementById("userAnimalDob").value;
  const lactationNo = parseInt(document.getElementById("userAnimalLactation").value, 10) || 1;
  const calvingDate = document.getElementById("userAnimalCalvingDate").value;
  const status = document.getElementById("userAnimalStatus").value;
  const notes = document.getElementById("userAnimalNotes").value.trim();

  if (!userId) {
    alert("Session expired. Please log in again.");
    return;
  }
  if (!tagNo) {
    alert("Please enter Tag / Ear number");
    return;
  }

  const payload = {
    author_id: authorId,
    user_id: userId,
    tag_no: tagNo,
    name: name,
    species: species,
    breed: breed,
    date_of_birth: dob || null,
    lactation_no: lactationNo,
    last_calving_date: calvingDate || null,
    status: status,
    notes: notes
  };

  const btn = document.getElementById("btnUserAnimalSubmit");
  if (btn) btn.disabled = true;

  const url = editId ? `${API}/api/farmer/animals/${editId}` : `${API}/api/farmer/animals`;
  const method = editId ? "PUT" : "POST";

  fetch(url, {
    method: method,
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify(payload)
  })
    .then(res => res.json())
    .then(res => {
      if (btn) btn.disabled = false;
      if (res.success) {
        alert(res.message || "Animal saved successfully.");
        closeFarmerAnimalModal();
        loadFarmerAnimals();
      } else {
        alert(res.error || "Failed to save animal.");
      }
    })
    .catch(err => {
      if (btn) btn.disabled = false;
      console.error("Error submitting farmer animal form:", err);
      alert("Error saving animal profile.");
    });
}

function changeAnimalStatusPrompt(animalId, isAdmin) {
  const authorId = localStorage.getItem("author_id") || "";
  const userId = localStorage.getItem("user_id") || "";

  const choice = prompt("Select new animal status:\nType 'SOLD' or 'DEAD':", "SOLD");
  if (!choice) return;

  const cleanChoice = choice.trim().toUpperCase();
  if (cleanChoice !== "SOLD" && cleanChoice !== "DEAD") {
    alert("Invalid status. Please enter either SOLD or DEAD.");
    return;
  }

  fetch(`${API}/api/farmer/animals/${animalId}`, {
    method: "DELETE",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({
      author_id: authorId,
      user_id: userId,
      status: cleanChoice,
      is_admin: isAdmin ? 1 : 0
    })
  })
    .then(res => res.json())
    .then(res => {
      if (res.success) {
        alert(res.message || `Animal status updated to ${cleanChoice}.`);
        if (isAdmin) {
          loadAuthorAnimals();
          loadNavAuthorUsers();
          if (activeModalMember && activeModalMember.user_id) {
            openMemberFullDetailsModal(activeModalMember.user_id);
          }
        } else {
          loadFarmerAnimals();
        }
      } else {
        alert(res.error || "Failed to update status.");
      }
    })
    .catch(err => {
      console.error("Error updating animal status:", err);
      alert("Error updating animal status.");
    });
}

/* ============================================================
   MANAGE MEMBERS & FULL DETAILS MODAL CONTROLLER
   ============================================================ */
let navAuthorUsersCache = [];
let activeModalMember = null;

function loadNavAuthorUsers() {
  const aid = localStorage.getItem("author_id");
  const table = document.getElementById("navUserTable");
  if (!aid || !table) return;

  table.innerHTML = `<tr><td colspan="9" style="text-align:center; padding:18px;"><i class="fa-solid fa-spinner fa-spin"></i> Loading members directory...</td></tr>`;

  fetch(`${API}/get_users_by_author/${aid}`)
    .then(res => res.json())
    .then(data => {
      navAuthorUsersCache = Array.isArray(data) ? data : [];
      renderNavUsersTable(navAuthorUsersCache);
    })
    .catch(err => {
      console.error("Nav user load error:", err);
      table.innerHTML = `<tr><td colspan="9" style="text-align:center; color:#dc2626;">Error loading members.</td></tr>`;
    });
}

function renderNavUsersTable(users) {
  const table = document.getElementById("navUserTable");
  if (!table) return;

  if (!users || !users.length) {
    table.innerHTML = `<tr><td colspan="9" class="pb-loading-cell">No members found. Use "Add New Member" above to create one.</td></tr>`;
    return;
  }

  table.innerHTML = users.map(u => {
    const animCount = Number(u.animal_count || 0);
    const animBadge = `
      <span class="animal-status-chip ${animCount > 0 ? 'chip-milking' : 'chip-sold'}" onclick="openMemberFullDetailsModal('${u.user_id}')" title="Click to view full details and animals">
        <i class="fa-solid fa-cow"></i> ${animCount} ${animCount === 1 ? 'Animal' : 'Animals'}
      </span>
    `;

    return `
      <tr class="clickable-member-cell" onclick="event.target.tagName !== 'BUTTON' && event.target.tagName !== 'I' && openMemberFullDetailsModal('${u.user_id}')">
        <td>
          <span class="member-table-uid">#${safeText(u.user_id)}</span>
        </td>
        <td>
          <span class="member-table-avatar-qr" style="display:inline-flex; align-items:center; justify-content:center; font-family:monospace; font-size:0.65rem; font-weight:700; border:1px dashed var(--border);" title="Member ID">${safeText(u.user_id)}</span>
        </td>
        <td>${safeText(u.login_id || u.user_id)}</td>
        <td>
          <div class="member-table-name">${safeText(u.user_name)}</div>
        </td>
        <td>${animBadge}</td>
        <td>${safeText(u.phone)}</td>
        <td>${safeText(u.aadhar_no || "—")}</td>
        <td>${safeText(u.bank_account_no || "—")}</td>
        <td>
          <div class="member-table-actions">
            <button type="button" class="btn-primary" onclick="openMemberFullDetailsModal('${u.user_id}')" title="View complete profile and animals">
              <i class="fa-solid fa-eye"></i> Details &amp; Cattle
            </button>
            <button type="button" class="btn-outline" onclick="openEditUserModal('${u.user_id}', '${escapeHtml(u.user_name)}', '${u.phone}', '${u.aadhar_no || ''}', '${u.bank_account_no || ''}', '${u.ifsc_code || ''}', '${u.bank_name || ''}', '${u.rfid_tag || ''}')" title="Edit Member Profile">
              <i class="fa-solid fa-pen"></i> Edit
            </button>
            <button type="button" class="btn-outline" style="border-color:#d97706; color:#d97706;" onclick="adminResetFarmerPassword('${u.user_id}')" title="Generate Temporary Password">
              <i class="fa-solid fa-key"></i> Reset Pwd
            </button>
          </div>
        </td>
      </tr>
    `;
  }).join("");
}

function filterNavUsersTable() {
  const q = (document.getElementById("navUserSearchBox")?.value || "").toLowerCase().trim();
  if (!q) {
    renderNavUsersTable(navAuthorUsersCache);
    return;
  }
  const filtered = navAuthorUsersCache.filter(u => {
    return (
      (u.user_id || "").toLowerCase().includes(q) ||
      (u.user_name || "").toLowerCase().includes(q) ||
      (u.phone || "").toLowerCase().includes(q) ||
      (u.aadhar_no || "").toLowerCase().includes(q) ||
      (u.bank_account_no || "").toLowerCase().includes(q)
    );
  });
  renderNavUsersTable(filtered);
}

function fetchNextNavUserId() {
  const authorId = localStorage.getItem("author_id");
  if (!authorId) return;

  fetch(`${API}/get_next_user_id/${authorId}`)
    .then(res => res.json())
    .then(data => {
      if (data.success && data.next_user_id) {
        const uidInput = document.getElementById("nav_uid");
        if (uidInput && !uidInput.value) {
          uidInput.value = data.next_user_id;
        }
      }
    })
    .catch(err => console.error("Error fetching next user ID for nav form:", err));
}

function addNavUser() {
  const author_id = localStorage.getItem("author_id");
  const user_id = document.getElementById("nav_uid").value.trim();
  const name = document.getElementById("nav_uname").value.trim();
  const phone = document.getElementById("nav_userPhone").value.trim();
  const password = document.getElementById("nav_pwd").value;
  const aadhar_no = document.getElementById("nav_userAadhar") ? document.getElementById("nav_userAadhar").value.trim() : "";
  const bank_account_no = document.getElementById("nav_userBankAccount") ? document.getElementById("nav_userBankAccount").value.trim() : "";
  const ifsc_code = document.getElementById("nav_userIfsc") ? document.getElementById("nav_userIfsc").value.trim().toUpperCase() : "";
  const bank_name = document.getElementById("nav_userBankName") ? document.getElementById("nav_userBankName").value.trim() : "";
  const rfid_tag = document.getElementById("nav_userRfid") ? document.getElementById("nav_userRfid").value.trim() : "";

  if (!author_id || !user_id || !name || !phone || !password) {
    alert("Please fill all required fields (User ID, Name, Phone, Password).");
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
      alert(d.message || (d.success ? "User registered successfully!" : "Failed to add user"));
      if (d.success) {
        document.getElementById("nav_uid").value = "";
        document.getElementById("nav_uname").value = "";
        document.getElementById("nav_userPhone").value = "";
        document.getElementById("nav_pwd").value = "";
        if (document.getElementById("nav_userAadhar")) document.getElementById("nav_userAadhar").value = "";
        if (document.getElementById("nav_userBankAccount")) document.getElementById("nav_userBankAccount").value = "";
        if (document.getElementById("nav_userIfsc")) document.getElementById("nav_userIfsc").value = "";
        if (document.getElementById("nav_userBankName")) document.getElementById("nav_userBankName").value = "";
        if (document.getElementById("nav_userRfid")) document.getElementById("nav_userRfid").value = "";

        loadNavAuthorUsers();
        fetchNextNavUserId();
        // Also refresh settings tab list if open
        if (typeof loadAuthorUsers === "function") loadAuthorUsers();
      }
    })
    .catch(err => {
      console.error(err);
      alert("Add user request failed.");
    });
}

function openMemberFullDetailsModal(userId) {
  const authorId = localStorage.getItem("author_id");
  const modal = document.getElementById("memberDetailsModal");
  if (!modal || !authorId || !userId) return;

  modal.style.display = "flex";

  const updateModalFields = (u) => {
    const avatarEl = document.getElementById("modalMemberAvatar");
    if (avatarEl) avatarEl.innerText = (u.user_name || "M").charAt(0).toUpperCase();
    const nameEl = document.getElementById("modalMemberName");
    if (nameEl) nameEl.innerText = u.user_name || `Member ${userId}`;
    const idEl = document.getElementById("modalMemberIdBadge");
    if (idEl) idEl.innerText = `#${userId}`;
    const phoneEl = document.getElementById("modalMemberPhone");
    if (phoneEl) phoneEl.innerText = u.phone || "No phone registered";
    const centerEl = document.getElementById("modalMemberCenter");
    if (centerEl) centerEl.innerText = localStorage.getItem("milk_center_name") || "Milk Collection Center";
    const aadharEl = document.getElementById("modalMemberAadhar");
    if (aadharEl) aadharEl.innerText = u.aadhar_no || "Not linked";
    const bankEl = document.getElementById("modalMemberBankAcc");
    if (bankEl) bankEl.innerText = u.bank_account_no || "Not linked";
    const ifscEl = document.getElementById("modalMemberBankIfsc");
    if (ifscEl) ifscEl.innerText = `${u.bank_name || "Bank"} (${u.ifsc_code || "IFSC —"})`;
    const rfidEl = document.getElementById("modalMemberRfid");
    if (rfidEl) rfidEl.innerText = u.rfid_tag || "No card linked";
  };

  // Check cache first
  let member = navAuthorUsersCache.find(u => String(u.user_id) === String(userId));
  activeModalMember = member || { user_id: userId, user_name: `Member ${userId}` };
  updateModalFields(activeModalMember);

  // Also query profile API for most up-to-date KYC
  fetch(`${API}/get_user_profile/${encodeURIComponent(userId)}?author_id=${encodeURIComponent(authorId)}`)
    .then(r => r.json())
    .then(p => {
      if (p && p.user_id) {
        activeModalMember = Object.assign({}, activeModalMember, p);
        updateModalFields(activeModalMember);
      }
    })
    .catch(() => {});

  const animalsContainer = document.getElementById("modalMemberAnimalsContainer");
  animalsContainer.innerHTML = `<div class="animals-loading-card"><i class="fa-solid fa-spinner fa-spin"></i> Loading cattle &amp; livestock for ${escapeHtml(activeModalMember.user_name)}...</div>`;

  // Fetch all animals for this specific member
  fetch(`${API}/api/farmer/animals?author_id=${encodeURIComponent(authorId)}&user_id=${encodeURIComponent(userId)}&is_admin=1`, { credentials: "include" })
    .then(res => res.json())
    .then(res => {
      if (!res.success) {
        animalsContainer.innerHTML = `<div class="animals-empty-state"><i class="fa-solid fa-triangle-exclamation"></i> ${safeText(res.error || "Failed to load animals")}</div>`;
        return;
      }

      const animals = res.data || [];
      const countEl = document.getElementById("modalMemberAnimalCount");
      if (countEl) countEl.innerText = animals.length;

      if (animals.length === 0) {
        animalsContainer.innerHTML = `
          <div class="animals-empty-state">
            <i class="fa-solid fa-cow icon-empty-cow"></i>
            <h4 class="empty-title">No animals registered for this member</h4>
            <p class="empty-sub">Click "+ Add Animal" to register a cow or buffalo for ${escapeHtml(activeModalMember.user_name)}.</p>
          </div>
        `;
        return;
      }

      animalsContainer.innerHTML = animals.map(a => renderAnimalCardHtml(a, true)).join("");
    })
    .catch(err => {
      console.error("Error loading member animals:", err);
      animalsContainer.innerHTML = `<div class="animals-empty-state"><i class="fa-solid fa-triangle-exclamation"></i> Error fetching animals.</div>`;
    });
}

function closeMemberDetailsModal() {
  const modal = document.getElementById("memberDetailsModal");
  if (modal) modal.style.display = "none";
}

function addAnimalForCurrentModalMember() {
  if (!activeModalMember || !activeModalMember.user_id) return;
  const uid = activeModalMember.user_id;
  closeMemberDetailsModal();
  openAuthorAnimalModal(null, uid);
}

/* ============================================================
   ADMIN PASSWORD RESET & KYC REVEAL ACTIONS
============================================================ */
async function adminResetFarmerPassword(userId) {
  if (!userId) {
    alert("Please select a valid user");
    return;
  }
  if (!confirm(`Generate a new temporary password for Member ${userId}? This will immediately update the database.`)) {
    return;
  }
  try {
    const res = await fetch(`${API}/api/admin/farmers/${encodeURIComponent(userId)}/reset-password`, {
      method: "POST",
      headers: { "Content-Type": "application/json" }
    });
    const data = await res.json();
    if (res.ok && data.success) {
      prompt("TEMPORARY PASSWORD GENERATED\nCopy this temporary password and securely provide it to the farmer (it will only be shown once):", data.temporary_password);
    } else {
      alert(data.message || data.error || "Failed to reset password.");
    }
  } catch (err) {
    alert("Network error while resetting password.");
  }
}

async function adminRevealKyc(userId) {
  if (!userId) {
    alert("User ID missing");
    return;
  }
  const adminPassword = prompt("SECURITY VERIFICATION\nPlease enter your administrator password to decrypt and view sensitive KYC data:");
  if (!adminPassword) {
    return;
  }
  try {
    const res = await fetch(`${API}/api/admin/farmers/${encodeURIComponent(userId)}/reveal-kyc`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ password: adminPassword })
    });
    const data = await res.json();
    if (res.ok && data.success) {
      if (document.getElementById("editUserAadharField")) {
        document.getElementById("editUserAadharField").value = data.aadhar_no || "";
      }
      if (document.getElementById("editUserBankAccField")) {
        document.getElementById("editUserBankAccField").value = data.bank_account_no || "";
      }
      if (document.getElementById("editUserIfscField")) {
        document.getElementById("editUserIfscField").value = data.ifsc_code || "";
      }
      if (document.getElementById("editUserBankNameField")) {
        document.getElementById("editUserBankNameField").value = data.bank_name || "";
      }
      alert(`KYC REVEALED SUCCESSFULLY:\nAadhaar Number: ${data.aadhar_no || 'Not Set'}\nBank Account No: ${data.bank_account_no || 'Not Set'}\nIFSC Code: ${data.ifsc_code || 'Not Set'}\nBank Name: ${data.bank_name || 'Not Set'}`);
    } else {
      alert(data.message || data.error || "Authentication failed. Could not reveal KYC.");
    }
  } catch (err) {
    alert("Network error while revealing KYC.");
  }
}

/* ============================================================
   HARDWARE DEVICES INTEGRATION & DIAGNOSTICS HUB
============================================================ */

let webSerialPort = null;
let webSerialReader = null;
let webSerialKeepReading = false;
let amcuHardwarePollTimer = null;
let lastHandledReadingId = null;
let cachedActiveAnalyzerProfile = null;
let cachedAllAnalyzerProfiles = [];

// --- Web Serial API Direct Connection ---
async function toggleWebSerialConnection() {
  if (webSerialPort) {
    // User requested disconnection
    try {
      webSerialKeepReading = false;
      if (webSerialReader) {
        await webSerialReader.cancel().catch(() => {});
        webSerialReader = null;
      }
      if (webSerialPort) {
        await webSerialPort.close().catch(() => {});
        webSerialPort = null;
      }
    } catch (err) {
      console.warn("Error while closing serial port:", err);
    }
    updateWebSerialUi(false);
    showHardwareNotification("USB COM Port disconnected.", "info");
    return;
  }

  // Check browser Web Serial support
  if (!('serial' in navigator)) {
    const isChrome = /Chrome/.test(navigator.userAgent) && /Google Inc/.test(navigator.vendor);
    const msg = isChrome
      ? "Web Serial API is available in Google Chrome and Microsoft Edge, but may require HTTPS or localhost origin.\n\nAlternatively, you can run the background Python Serial Bridge:\npython scripts/serial_bridge.py --port COM3"
      : "Your browser does not support the Web Serial API directly.\n\nPlease open Milk Hub in Google Chrome or Microsoft Edge for zero-install direct USB COM port connection, OR run the local Python serial bridge script:\npython scripts/serial_bridge.py --port COM3";
    alert(msg);
    showHardwareNotification("Web Serial unsupported in this browser. Use Chrome/Edge or Python Bridge.", "warning");
    return;
  }

  try {
    // Request port from user
    webSerialPort = await navigator.serial.requestPort();
    
    // Determine baud rate from active profile or default to 9600
    let baud = 9600;
    if (cachedActiveAnalyzerProfile && cachedActiveAnalyzerProfile.baud_rate) {
      baud = parseInt(cachedActiveAnalyzerProfile.baud_rate) || 9600;
    }

    await webSerialPort.open({ baudRate: baud });
    webSerialKeepReading = true;
    updateWebSerialUi(true, baud);
    showHardwareNotification(`Connected to serial device at ${baud} baud. Listening for test data...`, "success");

    // Start background stream consumer
    readWebSerialStream(webSerialPort);
  } catch (err) {
    console.error("Web Serial connection failed:", err);
    webSerialPort = null;
    updateWebSerialUi(false);
    if (err.name !== "NotFoundError") {
      alert("Failed to open COM port: " + err.message + "\n\nMake sure the port is not open in another application (e.g. PuTTY or Arduino Serial Monitor).");
    }
  }
}

async function readWebSerialStream(port) {
  let lineBuffer = "";
  const textDecoder = new TextDecoderStream();
  const readableStreamClosed = port.readable.pipeTo(textDecoder.writable).catch(() => {});
  const reader = textDecoder.readable.getReader();
  webSerialReader = reader;

  try {
    while (webSerialKeepReading) {
      const { value, done } = await reader.read();
      if (done) break;
      if (value) {
        lineBuffer += value;
        const lines = lineBuffer.split(/\r?\n/);
        lineBuffer = lines.pop(); // Keep incomplete trailing fragment in buffer

        for (const line of lines) {
          const trimmed = line.trim();
          if (trimmed.length > 0) {
            console.log("[WebSerial Raw Line]:", trimmed);
            // Ingest line to Milk Hub backend
            ingestSerialLine(trimmed);
          }
        }
      }
    }
  } catch (err) {
    if (webSerialKeepReading) {
      console.warn("Serial reader error / device detached:", err);
      showHardwareNotification("Serial connection interrupted. Check USB cable.", "error");
    }
  } finally {
    try { reader.releaseLock(); } catch (_) {}
    updateWebSerialUi(false);
  }
}

function ingestSerialLine(rawLine) {
  fetch(`${API}/api/admin/analyzer/ingest`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ lines: [rawLine] })
  })
    .then(res => res.json())
    .then(data => {
      if (data.success && data.readings && data.readings.length > 0) {
        const r = data.readings[0];
        if (r.status === "PENDING" && r.parsed) {
          applyIncomingAnalyzerReading(r);
        } else if (r.status === "REJECTED") {
          showHardwareNotification(`Reading rejected: ${r.reject_reason || 'Out of calibrated ranges'}`, "warning");
        }
      }
    })
    .catch(err => {
      console.warn("Failed to ingest serial line:", err);
    });
}

function updateWebSerialUi(isConnected, baudRate = 9600) {
  const btnAmcu = document.getElementById("btnWebSerial");
  const btnAmcuText = document.getElementById("btnWebSerialText");
  const btnTab = document.getElementById("btnHwConnectCom");
  const btnTabText = document.getElementById("btnHwConnectComText");

  const dot = document.getElementById("hwStatusDot");
  const text = document.getElementById("hwStatusText");
  const desc = document.getElementById("hwStatusDesc");
  const badgeDev = document.getElementById("badgeDevAnalyzer");

  if (isConnected) {
    if (btnAmcu) btnAmcu.classList.add("active");
    if (btnAmcuText) btnAmcuText.innerText = "Disconnect Port";
    if (btnTab) btnTab.classList.add("active");
    if (btnTabText) btnTabText.innerText = "Disconnect COM Port";

    if (dot) {
      dot.className = "hw-dot hw-dot-connected";
    }
    if (text) {
      text.innerText = "Hardware: Connected (COM Port Streaming)";
    }
    if (desc) {
      desc.innerText = `Direct USB COM Port open at ${baudRate} baud (8N1). Waiting for machine test.`;
    }
    if (badgeDev) {
      badgeDev.className = "hw-badge hw-badge-connected";
      badgeDev.innerText = "COM Streaming";
    }
  } else {
    if (btnAmcu) btnAmcu.classList.remove("active");
    if (btnAmcuText) btnAmcuText.innerText = "Connect COM Port";
    if (btnTab) btnTab.classList.remove("active");
    if (btnTabText) btnTabText.innerText = "Connect COM Port";

    if (dot) {
      dot.className = cachedActiveAnalyzerProfile ? "hw-dot hw-dot-listening" : "hw-dot hw-dot-disconnected";
    }
    if (text) {
      text.innerText = cachedActiveAnalyzerProfile ? "Hardware: Ready (Profile Active)" : "Hardware: Disconnected";
    }
    if (desc) {
      desc.innerText = cachedActiveAnalyzerProfile
        ? `Profile '${cachedActiveAnalyzerProfile.name}' active. Connect COM port or run Python bridge.`
        : "Milk analyzer not streaming data. Connect USB COM port or run local bridge.";
    }
    if (badgeDev) {
      badgeDev.className = cachedActiveAnalyzerProfile ? "hw-badge hw-badge-warning" : "hw-badge hw-badge-disconnected";
      badgeDev.innerText = cachedActiveAnalyzerProfile ? "Idle / Waiting" : "Disconnected";
    }
  }
}

// --- AMCU Hardware Polling & Reading Application ---
function startAmcuHardwarePolling() {
  if (amcuHardwarePollTimer) return;
  // Immediate poll
  pollAmcuAnalyzerReading();
  amcuHardwarePollTimer = setInterval(pollAmcuAnalyzerReading, 2500);
}

function stopAmcuHardwarePolling() {
  if (amcuHardwarePollTimer) {
    clearInterval(amcuHardwarePollTimer);
    amcuHardwarePollTimer = null;
  }
}

function pollAmcuAnalyzerReading() {
  fetch(`${API}/api/admin/analyzer/latest`, { credentials: "include" })
    .then(res => res.json())
    .then(data => {
      if (!data.success) return;

      if (data.active_profile) {
        cachedActiveAnalyzerProfile = data.active_profile;
      }

      if (data.reading) {
        // Fresh reading exists within TTL
        const r = data.reading;
        if (r.id !== lastHandledReadingId) {
          applyIncomingAnalyzerReading(r);
        } else {
          // Just update age timer
          const ageEl = document.getElementById("hwReadingAge");
          if (ageEl) ageEl.innerText = `${Math.round(r.seconds_ago)}s ago`;
        }
      } else {
        // No fresh reading right now
        if (!webSerialPort) {
          const dot = document.getElementById("hwStatusDot");
          const text = document.getElementById("hwStatusText");
          const desc = document.getElementById("hwStatusDesc");
          if (data.active_profile) {
            if (dot) dot.className = "hw-dot hw-dot-listening";
            if (text) text.innerText = `Hardware: Listening (${data.active_profile.name})`;
            if (desc) desc.innerText = `Listening for serial telemetry on ingest API (${data.active_profile.baud_rate} baud).`;
          } else {
            if (dot) dot.className = "hw-dot hw-dot-disconnected";
            if (text) text.innerText = "Hardware: Disconnected";
            if (desc) desc.innerText = "No active machine profile configured. Set up an analyzer profile in Settings.";
          }
        }
      }
    })
    .catch(() => {});
}

function applyIncomingAnalyzerReading(reading) {
  lastHandledReadingId = reading.id;
  const p = reading.parsed || {};

  const fatInput = document.getElementById("amcuFat");
  const clrInput = document.getElementById("amcuClr");
  const snfInput = document.getElementById("amcuSnf");

  if (p.fat !== undefined && fatInput) {
    fatInput.value = parseFloat(p.fat).toFixed(2);
  }
  if (p.clr !== undefined && clrInput) {
    clrInput.value = parseFloat(p.clr).toFixed(1);
  }
  if (p.snf !== undefined && snfInput) {
    snfInput.value = parseFloat(p.snf).toFixed(2);
  }

  // Store reading id on window for center quality audit logging on AMCU submit
  window.lastAmcuAnalyzerReadingId = reading.id;

  if (typeof calculateAmcuPrice === "function") {
    calculateAmcuPrice();
  }

  // Update AMCU Reading Card
  const rCard = document.getElementById("hwReadingCard");
  if (rCard) {
    rCard.style.display = "flex";
    if (document.getElementById("hwFatVal")) document.getElementById("hwFatVal").innerText = parseFloat(p.fat || 0).toFixed(2);
    if (document.getElementById("hwSnfVal")) document.getElementById("hwSnfVal").innerText = parseFloat(p.snf || 0).toFixed(2);
    if (document.getElementById("hwClrVal")) document.getElementById("hwClrVal").innerText = parseFloat(p.clr || 0).toFixed(1);
    if (document.getElementById("hwReadingAge")) document.getElementById("hwReadingAge").innerText = reading.seconds_ago ? `${Math.round(reading.seconds_ago)}s ago` : "Just now";
  }

  const dot = document.getElementById("hwStatusDot");
  const text = document.getElementById("hwStatusText");
  const desc = document.getElementById("hwStatusDesc");
  if (dot) dot.className = "hw-dot hw-dot-connected";
  if (text) text.innerText = "Hardware: Test Reading Ingested!";
  if (desc) desc.innerText = `Machine sample parsed: FAT ${parseFloat(p.fat || 0).toFixed(2)}%, SNF ${parseFloat(p.snf || 0).toFixed(2)}%, CLR ${parseFloat(p.clr || 0).toFixed(1)}.`;

  showHardwareNotification(`Captured test from ${reading.profile_name || 'Milk Analyzer'}: FAT ${p.fat}% | SNF ${p.snf}% | CLR ${p.clr}`, "success");
}

// --- Simulate Test Hardware Reading ---
function simulateHardwareReading() {
  const fat = (3.8 + Math.random() * 0.8).toFixed(2);
  const clr = (27.5 + Math.random() * 1.5).toFixed(1);
  const snf = ((parseFloat(clr) / 4) + (0.2 * parseFloat(fat)) + 0.36).toFixed(2);

  fetch(`${API}/api/admin/analyzer/simulate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({
      fat: parseFloat(fat),
      snf: parseFloat(snf),
      clr: parseFloat(clr),
      added_water: 0.0
    })
  })
    .then(res => res.json())
    .then(data => {
      if (data.success && data.reading) {
        applyIncomingAnalyzerReading(data.reading);
        // If on hardware settings tab, refresh status
        const hwSec = document.getElementById("hardwareSettings");
        if (hwSec && hwSec.style.display !== "none") {
          loadHardwareSettingsTab();
        }
      } else {
        alert("Failed to inject simulation reading: " + (data.error || "Unknown"));
      }
    })
    .catch(err => {
      alert("Simulation request failed. Check server connection.");
    });
}

// --- Hardware Guide Modal Handlers ---
function openHardwareGuideModal() {
  const modal = document.getElementById("hardwareGuideModal");
  if (modal) modal.style.display = "flex";
}

function closeHardwareGuideModal() {
  const modal = document.getElementById("hardwareGuideModal");
  if (modal) modal.style.display = "none";
}

function showHardwareNotification(message, type = "info") {
  const banner = document.getElementById("hwNotificationBanner");
  const msgEl = document.getElementById("hwBannerMsg");
  const icon = document.getElementById("hwBannerIcon");
  if (!banner || !msgEl) return;

  msgEl.innerText = message;
  if (icon) {
    icon.className = type === "success" ? "fa-solid fa-circle-check"
      : type === "warning" ? "fa-solid fa-triangle-exclamation"
      : type === "error" ? "fa-solid fa-circle-xmark"
      : "fa-solid fa-circle-info";
  }

  banner.style.display = "flex";
  banner.style.background = type === "success" ? "#ecfdf5" : type === "warning" ? "#fffbeb" : type === "error" ? "#fef2f2" : "#eff6ff";
  banner.style.color = type === "success" ? "#065f46" : type === "warning" ? "#92400e" : type === "error" ? "#991b1b" : "#1e40af";
  banner.style.borderColor = type === "success" ? "#a7f3d0" : type === "warning" ? "#fde68a" : type === "error" ? "#fecaca" : "#bfdbfe";

  setTimeout(() => {
    if (banner) banner.style.display = "none";
  }, 6000);
}

function dismissHardwareNotification() {
  const banner = document.getElementById("hwNotificationBanner");
  if (banner) banner.style.display = "none";
}

// ============================================================
// HARDWARE SETTINGS TAB: LOAD, DIAGNOSE & MANAGE
// ============================================================

async function loadHardwareSettingsTab() {
  await runHardwareDiagnostics();
}

async function runHardwareDiagnostics() {
  const diagBox = document.getElementById("hwDiagnosticsContainer");
  const btnDiag = document.getElementById("btnRunDiagnostics");
  if (btnDiag) {
    btnDiag.innerHTML = '<i class="fa-solid fa-rotate-right fa-spin"></i> Scanning...';
    btnDiag.disabled = true;
  }

  if (diagBox) {
    diagBox.innerHTML = '<div class="hw-diag-loading"><i class="fa-solid fa-spinner fa-spin"></i> Running full hardware diagnostics...</div>';
  }

  try {
    const res = await fetch(`${API}/api/admin/hardware/status`, { credentials: "include" });
    const data = await res.json();

    if (!data.success) {
      if (diagBox) {
        diagBox.innerHTML = `<div class="hw-problem-card severity-error"><div class="hw-prob-icon"><i class="fa-solid fa-circle-xmark"></i></div><div class="hw-prob-content"><div class="hw-prob-title">Diagnostics Failed</div><div class="hw-prob-desc">${data.error || 'Failed to retrieve hardware status.'}</div></div></div>`;
      }
      return;
    }

    renderHardwareStatusData(data);
  } catch (err) {
    console.error("Hardware diagnostics scan error:", err);
    if (diagBox) {
      diagBox.innerHTML = `<div class="hw-problem-card severity-error"><div class="hw-prob-icon"><i class="fa-solid fa-circle-xmark"></i></div><div class="hw-prob-content"><div class="hw-prob-title">Connection Error</div><div class="hw-prob-desc">Could not reach the Milk Hub hardware diagnostics endpoint. Verify backend is running.</div></div></div>`;
    }
  } finally {
    if (btnDiag) {
      btnDiag.innerHTML = '<i class="fa-solid fa-rotate-right"></i> Run Diagnostics';
      btnDiag.disabled = false;
    }
  }
}

function renderHardwareStatusData(data) {
  const diagBox = document.getElementById("hwDiagnosticsContainer");
  const an = data.analyzer || {};
  const activeProf = an.active_profile;
  cachedActiveAnalyzerProfile = activeProf;
  cachedAllAnalyzerProfiles = an.profiles || [];

  // 1. KPI Summary Cards
  const kpiProf = document.getElementById("hwKpiProfile");
  const kpiBaud = document.getElementById("hwKpiBaud");
  if (kpiProf) {
    kpiProf.innerText = activeProf ? activeProf.name : "None Configured";
    kpiProf.style.color = activeProf ? "var(--primary)" : "#dc2626";
  }
  if (kpiBaud) {
    kpiBaud.innerText = activeProf ? `${activeProf.baud_rate} bps (${activeProf.data_bits || 8}${String(activeProf.parity || 'N')[0].toUpperCase()}${activeProf.stop_bits || 1})` : "Click 'Activate Preset' below";
  }

  const kpiReading = document.getElementById("hwKpiReading");
  const kpiReadingTime = document.getElementById("hwKpiReadingTime");
  if (an.latest_reading && an.latest_reading.parsed) {
    const p = an.latest_reading.parsed;
    if (kpiReading) kpiReading.innerText = `FAT: ${parseFloat(p.fat || 0).toFixed(2)}% | SNF: ${parseFloat(p.snf || 0).toFixed(2)}%`;
    if (kpiReadingTime) {
      const sec = Math.round(an.latest_reading.seconds_ago);
      kpiReadingTime.innerText = sec < 60 ? `${sec}s ago (Fresh)` : `${Math.round(sec / 60)} min ago (${an.latest_reading.status})`;
    }
  } else {
    if (kpiReading) kpiReading.innerText = "No Reading Yet";
    if (kpiReadingTime) kpiReadingTime.innerText = "Awaiting test stream";
  }

  const kpiToday = document.getElementById("hwKpiToday");
  const kpiTodaySub = document.getElementById("hwKpiTodaySub");
  const stats = an.readings_stats || {};
  if (kpiToday) kpiToday.innerText = `${stats.total_today || 0} Ingested Today`;
  if (kpiTodaySub) kpiTodaySub.innerText = `${stats.pending_today || 0} Pending | ${stats.used_today || 0} Used | ${stats.rejected_today || 0} Rejected`;

  const kpiRfid = document.getElementById("hwKpiRfid");
  const kpiRfidSub = document.getElementById("hwKpiRfidSub");
  const rStats = (data.rfid && data.rfid.stats) || {};
  const rTotal = rStats.total_farmers || 0;
  const rMapped = rStats.rfid_mapped || 0;
  const rPct = rTotal > 0 ? Math.round((rMapped / rTotal) * 100) : 0;
  if (kpiRfid) kpiRfid.innerText = `${rPct}% Mapped`;
  if (kpiRfidSub) kpiRfidSub.innerText = `${rMapped} of ${rTotal} Farmers with RFID`;

  // 2. Problem Diagnosis ("Where is the Problem?")
  const diags = data.diagnostics || [];
  const badgeSubnav = document.getElementById("hwSettingsBadge");
  const issuesCount = diags.filter(d => d.severity === "error" || d.severity === "warning").length;
  if (badgeSubnav) {
    if (issuesCount > 0) {
      badgeSubnav.innerText = issuesCount;
      badgeSubnav.style.display = "inline-block";
    } else {
      badgeSubnav.style.display = "none";
    }
  }

  if (diagBox) {
    if (diags.length === 0) {
      diagBox.innerHTML = `
        <div class="hw-problem-card severity-success">
          <div class="hw-prob-icon"><i class="fa-solid fa-circle-check"></i></div>
          <div class="hw-prob-content">
            <div class="hw-prob-header">
              <span class="hw-prob-title" style="color: #166534;">All Hardware Subsystems Operational</span>
              <span class="hw-badge hw-badge-connected">Status: Healthy</span>
            </div>
            <div class="hw-prob-desc">
              Your Milk Analyzer profile is active and valid, scales are set to continuous capture, RFID can scanning is enabled, and the thermal receipt printer engine is ready.
            </div>
          </div>
        </div>
      `;
    } else {
      diagBox.innerHTML = `
        <div style="font-size: 0.82rem; font-weight: 700; color: #475569; margin-bottom: 8px; display: flex; align-items: center; gap: 6px;">
          <i class="fa-solid fa-stethoscope" style="color: #0284c7;"></i> Automated Diagnostic Findings & Resolutions (${diags.length}):
        </div>
      ` + diags.map(d => {
        let actionBtnHtml = "";
        if (d.quick_action === "seed_profile") {
          actionBtnHtml = `<button type="button" class="btn-primary hw-btn-sm" onclick="applyAnalyzerPreset('universal')"><i class="fa-solid fa-wand-magic-sparkles"></i> Initialize Standard Profile</button>`;
        } else if (d.quick_action === "connect_serial") {
          actionBtnHtml = `<button type="button" class="btn-primary hw-btn-sm" onclick="toggleWebSerialConnection()"><i class="fa-solid fa-plug"></i> Connect COM Port</button>`;
        } else if (d.quick_action === "simulate_reading") {
          actionBtnHtml = `<button type="button" class="btn-outline hw-btn-sm" onclick="simulateHardwareReading()"><i class="fa-solid fa-bolt"></i> Simulate Test Reading</button>`;
        } else if (d.quick_action === "edit_profile") {
          actionBtnHtml = `<button type="button" class="btn-outline hw-btn-sm" onclick="openEditProfileModal(${activeProf ? activeProf.id : ''})"><i class="fa-solid fa-pen"></i> Fix Regex Pattern</button>`;
        } else if (d.quick_action === "test_rfid") {
          actionBtnHtml = `<button type="button" class="btn-outline hw-btn-sm" onclick="document.getElementById('hwTestRfidInput').focus()"><i class="fa-solid fa-id-card-clip"></i> Test RFID Tag Scanner</button>`;
        }

        const iconClass = d.severity === "error" ? "fa-circle-xmark" : d.severity === "warning" ? "fa-triangle-exclamation" : "fa-circle-info";

        return `
          <div class="hw-problem-card severity-${d.severity}">
            <div class="hw-prob-icon"><i class="fa-solid ${iconClass}"></i></div>
            <div class="hw-prob-content">
              <div class="hw-prob-header">
                <span class="hw-prob-title">${escapeHtml(d.title)}</span>
                <span class="hw-prob-devbadge">${escapeHtml(d.device_name || d.device)}</span>
              </div>
              <div class="hw-prob-desc"><strong>Problem:</strong> ${escapeHtml(d.problem)}</div>
              <div class="hw-prob-cause"><strong>Root Cause:</strong> ${escapeHtml(d.root_cause)}</div>
              <div class="hw-prob-fix"><strong><i class="fa-solid fa-wrench"></i> Resolution:</strong> ${escapeHtml(d.resolution)}</div>
              ${actionBtnHtml ? `<div style="margin-top: 6px;">${actionBtnHtml}</div>` : ''}
            </div>
          </div>
        `;
      }).join("");
    }
  }

  // 3. Update Device Cards
  const badgeDevAn = document.getElementById("badgeDevAnalyzer");
  const methDevAn = document.getElementById("hwDevAnalyzerMethod");
  const profDevAn = document.getElementById("hwDevAnalyzerProfile");
  const teleDevAn = document.getElementById("hwDevAnalyzerTelemetry");

  if (activeProf) {
    if (profDevAn) profDevAn.innerText = `${activeProf.name} (${activeProf.baud_rate} baud)`;
    if (badgeDevAn) {
      if (webSerialPort) {
        badgeDevAn.className = "hw-badge hw-badge-connected";
        badgeDevAn.innerText = "COM Streaming";
      } else if (an.latest_reading && an.latest_reading.is_fresh) {
        badgeDevAn.className = "hw-badge hw-badge-connected";
        badgeDevAn.innerText = "Receiving";
      } else {
        badgeDevAn.className = "hw-badge hw-badge-warning";
        badgeDevAn.innerText = "Profile Ready";
      }
    }
  } else {
    if (profDevAn) profDevAn.innerText = "No Profile Active";
    if (badgeDevAn) {
      badgeDevAn.className = "hw-badge hw-badge-disconnected";
      badgeDevAn.innerText = "Action Needed";
    }
  }

  if (teleDevAn) {
    if (an.latest_reading) {
      const sec = Math.round(an.latest_reading.seconds_ago);
      teleDevAn.innerHTML = `<span style="color:#16a34a;"><i class="fa-solid fa-circle-check"></i> Active (Last received ${sec < 60 ? sec + 's ago' : Math.round(sec / 60) + 'm ago'})</span>`;
    } else {
      teleDevAn.innerHTML = `<span style="color:#eab308;"><i class="fa-solid fa-clock"></i> No packets received yet</span>`;
    }
  }

  // RFID Mapping in device card
  const devRfidMapped = document.getElementById("hwDevRfidMapped");
  if (devRfidMapped) {
    devRfidMapped.innerText = `${rMapped} / ${rTotal} Farmers (${rPct}%)`;
  }

  // Camera Status in device card
  const devCamStatus = document.getElementById("hwDevCamStatus");
  if (devCamStatus) {
    if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
      devCamStatus.innerHTML = '<span style="color:#16a34a;"><i class="fa-solid fa-circle-check"></i> Supported (HTML5 Video)</span>';
    } else {
      devCamStatus.innerHTML = '<span style="color:#dc2626;"><i class="fa-solid fa-circle-xmark"></i> Not Available</span>';
    }
  }

  // 4. Render Profiles Table
  renderProfilesTable(an.profiles || []);

  // 5. Update Center Policy Switch
  const reqToggle = document.getElementById("hwAnalyzerRequiredToggle");
  if (reqToggle) {
    reqToggle.checked = Boolean(an.analyzer_required);
  }
}

function renderProfilesTable(profiles) {
  const tbody = document.getElementById("analyzerProfilesTableBody");
  if (!tbody) return;

  if (!profiles || profiles.length === 0) {
    tbody.innerHTML = `
      <tr>
        <td colspan="7" style="text-align:center; padding: 18px; color: var(--muted);">
          No profiles configured yet. Click any preset button above to create a standard profile for your machine.
        </td>
      </tr>
    `;
    return;
  }

  tbody.innerHTML = profiles.map(p => {
    const isActive = Boolean(p.is_active);
    const statusBadge = isActive
      ? `<span class="badge" style="background:#dcfce7; color:#15803d; font-weight:700;"><i class="fa-solid fa-circle-check"></i> ACTIVE</span>`
      : `<button type="button" class="btn-outline hw-btn-sm" onclick="activateAnalyzerProfile(${p.id})" title="Set this profile as active"><i class="fa-solid fa-check"></i> Activate</button>`;

    const framing = `${p.data_bits || 8}${String(p.parity || 'none')[0].toUpperCase()}${p.stop_bits || 1}`;

    return `
      <tr style="${isActive ? 'background: #f0fdf4;' : ''}">
        <td>${statusBadge}</td>
        <td><strong>${escapeHtml(p.name)}</strong></td>
        <td><code>${p.baud_rate} bps</code></td>
        <td>${framing}</td>
        <td><code>${escapeHtml(p.line_ending || 'LF')}</code></td>
        <td><code style="font-size:0.75rem; word-break:break-all;">${escapeHtml(p.line_pattern)}</code></td>
        <td>
          <div style="display:flex; gap:6px;">
            <button type="button" class="btn-outline hw-btn-sm" onclick="openEditProfileModal(${p.id})" title="Edit Profile">
              <i class="fa-solid fa-pen"></i>
            </button>
            <button type="button" class="btn-outline hw-btn-sm" style="color:#ef4444; border-color:#fecaca;" onclick="deleteAnalyzerProfile(${p.id})" title="Delete Profile">
              <i class="fa-solid fa-trash-can"></i>
            </button>
          </div>
        </td>
      </tr>
    `;
  }).join("");
}

// --- Profile Management CRUD Handlers ---
function openNewProfileForm() {
  document.getElementById("analyzerModalTitle").innerText = "Add Analyzer Profile";
  document.getElementById("profFormId").value = "";
  document.getElementById("profFormName").value = "";
  document.getElementById("profFormBaud").value = "9600";
  document.getElementById("profFormEnding").value = "LF";
  document.getElementById("profFormDataBits").value = "8";
  document.getElementById("profFormParity").value = "none";
  document.getElementById("profFormStopBits").value = "1";
  document.getElementById("profFormPattern").value = "FAT:\\s*(?P<fat>\\d+\\.\\d+)\\s+SNF:\\s*(?P<snf>\\d+\\.\\d+)\\s+CLR:\\s*(?P<clr>\\d+\\.\\d+)";
  document.getElementById("profFormIsActive").checked = true;

  const modal = document.getElementById("analyzerProfileModal");
  if (modal) modal.style.display = "flex";
}

function openEditProfileModal(profileId) {
  const p = cachedAllAnalyzerProfiles.find(x => x.id === profileId);
  if (!p) return;

  document.getElementById("analyzerModalTitle").innerText = "Edit Analyzer Profile";
  document.getElementById("profFormId").value = p.id;
  document.getElementById("profFormName").value = p.name || "";
  document.getElementById("profFormBaud").value = String(p.baud_rate || 9600);
  document.getElementById("profFormEnding").value = p.line_ending || "LF";
  document.getElementById("profFormDataBits").value = String(p.data_bits || 8);
  document.getElementById("profFormParity").value = p.parity || "none";
  document.getElementById("profFormStopBits").value = String(p.stop_bits || 1);
  document.getElementById("profFormPattern").value = p.line_pattern || "";
  document.getElementById("profFormIsActive").checked = Boolean(p.is_active);

  const modal = document.getElementById("analyzerProfileModal");
  if (modal) modal.style.display = "flex";
}

function closeAnalyzerProfileModal() {
  const modal = document.getElementById("analyzerProfileModal");
  if (modal) modal.style.display = "none";
}

function saveAnalyzerProfileSubmit() {
  const id = document.getElementById("profFormId").value;
  const name = document.getElementById("profFormName").value.trim();
  const baud_rate = parseInt(document.getElementById("profFormBaud").value) || 9600;
  const line_ending = document.getElementById("profFormEnding").value;
  const data_bits = parseInt(document.getElementById("profFormDataBits").value) || 8;
  const parity = document.getElementById("profFormParity").value;
  const stop_bits = parseInt(document.getElementById("profFormStopBits").value) || 1;
  const line_pattern = document.getElementById("profFormPattern").value.trim();
  const is_active = document.getElementById("profFormIsActive").checked;

  if (!name) {
    alert("Please enter a profile name.");
    return;
  }
  if (!line_pattern) {
    alert("Please enter a regex line pattern.");
    return;
  }

  const payload = {
    name,
    baud_rate,
    line_ending,
    data_bits,
    parity,
    stop_bits,
    flow_control: "none",
    line_pattern,
    is_active
  };

  const url = id ? `${API}/api/admin/analyzer/profiles/${id}` : `${API}/api/admin/analyzer/profiles`;
  const method = id ? "PUT" : "POST";

  fetch(url, {
    method,
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify(payload)
  })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        closeAnalyzerProfileModal();
        alert(data.message || "Profile saved successfully!");
        runHardwareDiagnostics();
      } else {
        alert("Failed to save profile: " + (data.error || "Validation error"));
      }
    })
    .catch(err => {
      alert("Error saving profile. Check network connection.");
    });
}

function applyAnalyzerPreset(presetKey) {
  fetch(`${API}/api/admin/analyzer/seed-profile`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ preset: presetKey })
  })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        alert(`Preset activated: ${data.profile.name}`);
        runHardwareDiagnostics();
      } else {
        alert("Failed to activate preset: " + (data.error || "Unknown"));
      }
    })
    .catch(() => alert("Failed to activate preset."));
}

function activateAnalyzerProfile(profileId) {
  fetch(`${API}/api/admin/analyzer/profiles/${profileId}/activate`, {
    method: "POST",
    credentials: "include"
  })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        runHardwareDiagnostics();
      } else {
        alert("Failed to activate profile: " + (data.error || "Unknown"));
      }
    })
    .catch(() => alert("Failed to activate profile."));
}

function deleteAnalyzerProfile(profileId) {
  if (!confirm("Are you sure you want to delete this analyzer profile?")) return;

  fetch(`${API}/api/admin/analyzer/profiles/${profileId}`, {
    method: "DELETE",
    credentials: "include"
  })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        runHardwareDiagnostics();
      } else {
        alert("Failed to delete profile: " + (data.error || "Unknown"));
      }
    })
    .catch(() => alert("Failed to delete profile."));
}

// --- Regex Test Parse Tool ---
function testParseAnalyzerPattern() {
  const line = (document.getElementById("testParseInputLine").value || "").trim();
  const pattern = (document.getElementById("testParsePattern").value || "").trim();
  const resBox = document.getElementById("testParseResultBox");

  if (!line) return alert("Please enter a sample string to test.");
  if (!pattern) return alert("Please enter a regex pattern.");

  if (resBox) {
    resBox.innerHTML = '<span style="color:#38bdf8;"><i class="fa-solid fa-spinner fa-spin"></i> Parsing sample line...</span>';
  }

  fetch(`${API}/api/admin/analyzer/test-parse`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ lines: [line], pattern })
  })
    .then(res => res.json())
    .then(data => {
      if (!resBox) return;
      if (data.success && data.results && data.results.length > 0) {
        const item = data.results[0];
        if (item.matched && item.parsed) {
          const p = item.parsed;
          let pills = "";
          for (const [k, v] of Object.entries(p)) {
            pills += `<span style="display:inline-block; background:#047857; color:#fff; padding:3px 8px; border-radius:4px; margin:2px 4px 2px 0;"><strong>${escapeHtml(k)}:</strong> ${v}</span> `;
          }
          resBox.innerHTML = `
            <div style="color:#4ade80; font-weight:bold; margin-bottom:6px;">
              <i class="fa-solid fa-circle-check"></i> Pattern Matched Successfully!
            </div>
            <div style="margin-bottom:8px;">${pills}</div>
            <div style="color:#94a3b8; font-size:0.75rem;">Parsed JSON: ${escapeHtml(JSON.stringify(p))}</div>
          `;
        } else {
          resBox.innerHTML = `
            <div style="color:#f87171; font-weight:bold;">
              <i class="fa-solid fa-circle-xmark"></i> No Match Found.
            </div>
            <div style="color:#cbd5e1; margin-top:4px; font-size:0.78rem;">
              The regular expression pattern did not match the provided sample output string. Check whitespace, casing, or delimiters.
            </div>
          `;
        }
      } else {
        resBox.innerHTML = `<span style="color:#f87171;">Parse error: ${escapeHtml(data.error || 'Invalid regex pattern')}</span>`;
      }
    })
    .catch(() => {
      if (resBox) resBox.innerHTML = '<span style="color:#f87171;">Network error executing test parse.</span>';
    });
}

function copyActivePatternToTestBox() {
  if (cachedActiveAnalyzerProfile && cachedActiveAnalyzerProfile.line_pattern) {
    document.getElementById("testParsePattern").value = cachedActiveAnalyzerProfile.line_pattern;
    alert("Copied active profile pattern to test box!");
  } else {
    alert("No active profile configured yet.");
  }
}

// --- Quality Policy Toggle ---
function toggleAnalyzerRequiredSetting() {
  const chk = document.getElementById("hwAnalyzerRequiredToggle");
  const isReq = chk ? chk.checked : false;

  fetch(`${API}/api/admin/analyzer/settings`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ analyzer_required: isReq })
  })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        alert(`Strict Analyzer Quality Policy has been ${isReq ? 'ENABLED' : 'DISABLED'}.\n\n${isReq ? 'All manual milk quality entries now require an analyzer reading or an explicit override reason.' : 'Manual quality entries are now permitted without mandatory override reason.'}`);
      } else {
        alert("Failed to update quality policy.");
      }
    })
    .catch(() => alert("Network error saving policy."));
}

// --- Thermal POS Printer Test ---
function testPrintSlip() {
  const url = `${API}/download_receipt/test`;
  window.open(url, "_blank");
}

// --- Interactive RFID Test Sandbox ---
function testRfidInHardwareTab() {
  const input = document.getElementById("hwTestRfidInput");
  const result = document.getElementById("hwTestRfidResult");
  if (!input || !result) return;

  const tag = input.value.trim();
  if (!tag) {
    result.innerHTML = '<span style="color:#94a3b8;">Please enter or scan an RFID tag ID.</span>';
    return;
  }

  const authorId = localStorage.getItem("author_id") || "";
  result.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Resolving supplier tag...';

  fetch(`${API}/get_user_by_rfid?rfid_tag=${encodeURIComponent(tag)}&author_id=${encodeURIComponent(authorId)}`)
    .then(res => res.json())
    .then(data => {
      if (data.success && data.user) {
        const u = data.user;
        result.innerHTML = `<span style="color:#15803d; font-weight:700;"><i class="fa-solid fa-circle-check"></i> Farmer Resolved: ${escapeHtml(u.user_name)} (ID: ${escapeHtml(u.user_id)})</span>`;
      } else {
        result.innerHTML = `<span style="color:#b91c1c;"><i class="fa-solid fa-circle-xmark"></i> Tag '${escapeHtml(tag)}' not mapped to any registered farmer.</span>`;
      }
    })
    .catch(() => {
      result.innerHTML = '<span style="color:#b91c1c;">RFID lookup failed. Check connection.</span>';
    });
}

// --- Interactive Webcam Test Sandbox ---
function testWebcamInHardwareTab() {
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    alert("Webcam access is not supported by your browser or requires a secure HTTPS origin.");
    return;
  }

  navigator.mediaDevices.getUserMedia({ video: true })
    .then(stream => {
      alert("SUCCESS: Camera permission granted!\n\nYour laptop/webcam is accessible for scanning Farmer QR ID cards.");
      // Stop stream tracks
      stream.getTracks().forEach(t => t.stop());
      const devCamStatus = document.getElementById("hwDevCamStatus");
      if (devCamStatus) {
        devCamStatus.innerHTML = '<span style="color:#16a34a;"><i class="fa-solid fa-circle-check"></i> Permission Granted & Verified</span>';
      }
    })
    .catch(err => {
      alert("Camera Access Denied or Unavailable:\n" + err.message + "\n\nPlease click the lock/tune icon in your browser URL address bar and allow Camera permissions for Milk Hub.");
      const devCamStatus = document.getElementById("hwDevCamStatus");
      if (devCamStatus) {
        devCamStatus.innerHTML = `<span style="color:#dc2626;"><i class="fa-solid fa-circle-xmark"></i> Permission Blocked: ${safeText(err.name)}</span>`;
      }
    });
}

// --- Weighing Scale Actions ---
function simulateScaleWeight() {
  const qtyInput = document.getElementById("amcuQuantity");
  if (qtyInput) {
    qtyInput.value = "15.50";
    if (typeof calculateAmcuPrice === "function") {
      calculateAmcuPrice();
    }
  }
  alert("Weighing Scale Simulation: Injected 15.50 L test weight into AMCU quantity field.");
}

function toggleAmcuQtyAuto() {
  const chk = document.getElementById("chkQtyAuto");
  if (chk) {
    chk.checked = !chk.checked;
    chk.dispatchEvent(new Event('change'));
    alert(`Weighing scale continuous auto-capture ${chk.checked ? 'ENABLED' : 'DISABLED'}. (Shortcut: F2)`);
  }
}





/* ================================================
   FARMER IN-APP NOTIFICATIONS
   ================================================ */
let _farmerNotifLastUnread = null;
let _farmerNotifPollTimer = null;

function _notifIconMeta(type) {
  const t = String(type || "info").toLowerCase();
  if (t === "milk") return { cls: "milk", icon: "fa-droplet" };
  if (t === "feed") return { cls: "feed", icon: "fa-wheat-awn" };
  if (t === "payout") return { cls: "payout", icon: "fa-money-check-dollar" };
  if (t === "advance") return { cls: "advance", icon: "fa-hand-holding-dollar" };
  return { cls: "info", icon: "fa-bell" };
}

function showFarmerNotifToast(title, body, link) {
  let toast = document.getElementById("farmerNotifToast");
  if (!toast) {
    toast = document.createElement("div");
    toast.id = "farmerNotifToast";
    toast.className = "farmer-notif-toast";
    document.body.appendChild(toast);
  }
  toast.innerHTML = `<strong>${safeText(title)}</strong><span>${safeText(body)}</span>`;
  toast.onclick = () => {
    toast.remove();
    if (link && typeof showUserSection === "function") {
      showUserSection(link);
    }
  };
  toast.style.display = "block";
  clearTimeout(toast._hideTimer);
  toast._hideTimer = setTimeout(() => {
    if (toast.parentNode) toast.remove();
  }, 6000);
}

function loadFarmerNotifications(showNewToast = false) {
  const bellBtn = document.getElementById("farmerNotifBellBtn");
  const badge = document.getElementById("farmerNotifBadge");
  const list = document.getElementById("farmerNotifList");
  if (!bellBtn || !badge || !list) return;

  fetch(`${API}/api/farmer/notifications`, { credentials: "include" })
    .then(res => res.json())
    .then(res => {
      if (!res.success || !Array.isArray(res.data)) {
        list.innerHTML = `<div class="farmer-notif-empty">Could not load notifications.</div>`;
        return;
      }

      const unread = Number(res.unread_count || 0);
      if (unread > 0) {
        badge.textContent = unread > 99 ? "99+" : String(unread);
        badge.classList.remove("pb-is-hidden");
      } else {
        badge.textContent = "0";
        badge.classList.add("pb-is-hidden");
      }

      // Show toast when new unread notifications arrive during live polling
      if (showNewToast && _farmerNotifLastUnread !== null && unread > _farmerNotifLastUnread && res.data.length > 0) {
        const newest = res.data.find(n => !n.is_read) || res.data[0];
        showFarmerNotifToast(newest.title || "New Notification", newest.body || "", newest.link || "");
      }
      _farmerNotifLastUnread = unread;

      if (res.data.length === 0) {
        list.innerHTML = `<div class="farmer-notif-empty">No notifications yet.</div>`;
        return;
      }

      list.innerHTML = res.data.map(n => {
        const meta = _notifIconMeta(n.type);
        const unreadCls = n.is_read ? "" : "unread";
        const timeStr = n.created_at ? (typeof formatDateDMY === "function" ? formatDateDMY(n.created_at) : String(n.created_at).slice(0, 10)) : "";
        const timePart = (n.created_at && String(n.created_at).length >= 16) ? " " + String(n.created_at).slice(11, 16) : "";
        const safeLink = safeText(n.link || "").replace(/'/g, "");
        return `
          <div class="farmer-notif-item ${unreadCls}" onclick="markFarmerNotifRead(${Number(n.id)}, '${safeLink}')">
            <div class="farmer-notif-icon ${meta.cls}"><i class="fa-solid ${meta.icon}"></i></div>
            <div class="farmer-notif-content">
              <div class="farmer-notif-title">${safeText(n.title || "Notification")}</div>
              <div class="farmer-notif-body">${safeText(n.body || "")}</div>
              <div class="farmer-notif-time">${safeText(timeStr + timePart)}</div>
            </div>
          </div>
        `;
      }).join("");
    })
    .catch(() => {
      if (list) list.innerHTML = `<div class="farmer-notif-empty">Network error loading notifications.</div>`;
    });
}
window.loadFarmerNotifications = loadFarmerNotifications;

function toggleFarmerNotifDropdown() {
  const dropdown = document.getElementById("farmerNotifDropdown");
  const bellBtn = document.getElementById("farmerNotifBellBtn");
  if (!dropdown || !bellBtn) return;
  const isHidden = dropdown.classList.contains("pb-is-hidden");
  dropdown.classList.toggle("pb-is-hidden", !isHidden);
  bellBtn.setAttribute("aria-expanded", isHidden ? "true" : "false");
  if (isHidden) loadFarmerNotifications(false);
}
window.toggleFarmerNotifDropdown = toggleFarmerNotifDropdown;

function markFarmerNotifRead(notifId, link) {
  fetch(`${API}/api/farmer/notifications/read`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ id: notifId })
  })
    .then(() => loadFarmerNotifications(false))
    .catch(() => {});

  const dropdown = document.getElementById("farmerNotifDropdown");
  const bellBtn = document.getElementById("farmerNotifBellBtn");
  if (dropdown) dropdown.classList.add("pb-is-hidden");
  if (bellBtn) bellBtn.setAttribute("aria-expanded", "false");

  if (link && typeof showUserSection === "function") {
    showUserSection(link);
  }
}
window.markFarmerNotifRead = markFarmerNotifRead;

function markAllFarmerNotifsRead() {
  fetch(`${API}/api/farmer/notifications/read`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ id: "all" })
  })
    .then(() => loadFarmerNotifications(false))
    .catch(() => {});
}
window.markAllFarmerNotifsRead = markAllFarmerNotifsRead;

document.addEventListener("DOMContentLoaded", function () {
  if (!document.getElementById("farmerNotifBellBtn")) return;
  loadFarmerNotifications(false);
  if (_farmerNotifPollTimer) clearInterval(_farmerNotifPollTimer);
  _farmerNotifPollTimer = setInterval(function () {
    if (!document.hidden && localStorage.getItem("user_id")) {
      loadFarmerNotifications(true);
    }
  }, 20000);

  document.addEventListener("click", function (e) {
    const wrap = document.getElementById("farmerNotifWrap");
    const dropdown = document.getElementById("farmerNotifDropdown");
    const bellBtn = document.getElementById("farmerNotifBellBtn");
    if (!wrap || !dropdown || dropdown.classList.contains("pb-is-hidden")) return;
    if (!wrap.contains(e.target)) {
      dropdown.classList.add("pb-is-hidden");
      if (bellBtn) bellBtn.setAttribute("aria-expanded", "false");
    }
  });

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") {
      const dropdown = document.getElementById("farmerNotifDropdown");
      const bellBtn = document.getElementById("farmerNotifBellBtn");
      if (dropdown && !dropdown.classList.contains("pb-is-hidden")) {
        dropdown.classList.add("pb-is-hidden");
        if (bellBtn) bellBtn.setAttribute("aria-expanded", "false");
      }
    }
  });
});
