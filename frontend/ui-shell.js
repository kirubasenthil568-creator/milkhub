/* ==========================================================================
   MILK HUB ERP — UNIFIED UI SHELL CONTROLLER (ui-shell.js)
   Handles: Collapsible sidebar, active tab sync, dynamic topbar title,
            mobile bottom navigation + More bottom sheet, PWA registration,
            offline status banner, real Admin & Farmer home dashboards,
            and mobile card mirroring for milk collection tables.
   ========================================================================== */
(function () {
  "use strict";

  const AUTHOR_PAGE_TITLES = {
    home: ["Dashboard", "Overview of daily milk collection and centre operations"],
    amcu: ["AMCU Direct Entry", "Fast milk collection entry, analyzer readings & printing"],
    dailyRegisterSection: ["Daily Register", "Shift-wise collection register and totals"],
    feed: ["Feed Entry", "Cattle feed inventory, sales & pending member orders"],
    rate: ["Rate Chart & Trends", "Pricing formulas and historical rate trends"],
    reportSection: ["Reports", "Milk, feed and payout reports for date ranges"],
    disputesSection: ["Disputes", "Member quality and quantity dispute resolution"],
    authorAiInsightsSection: ["AI Insights", "Automated anomaly alerts and operational insights"],
    authorProfilesSection: ["Member & Cattle Profiles", "Searchable member directory, KYC & herd profiles"],
    memberPayoutPortalSection: ["Member payout portal", "Billing cycle reconciliation, advances & settlements"],
    authorSettings: ["Settings", "Centre profile, feed catalogue & analyzer hardware"],
    payment: ["Payments", "Member payment records"]
  };

  const USER_PAGE_TITLES = {
    homeSection: ["Home", "Your daily milk supply, earnings and shift overview"],
    milkSection: ["Milk Records", "Complete milk pouring history, quality & payment status"],
    feedSection: ["Feed Details", "Cattle feed purchases and direct order requests"],
    reportSection: ["Report", "Date-range milk and feed statements"],
    userDisputesSection: ["Disputes", "Raise or track milk record inquiries"],
    aiInsightsSection: ["AI Insights", "Quality feedback and herd recommendations"],
    passbookSection: ["Digital Passbook", "Financial statement, advances & payment receipts"],
    userAnimalsSection: ["Animal Profiles", "Registered cattle and lactation events"],
    userSettings: ["Settings", "Your profile, KYC, bank details & password"]
  };

  function mhEscape(s) {
    if (s === null || s === undefined) return "";
    return String(s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  }

  function mhMoney(v) {
    const n = Number(v || 0);
    return "₹" + n.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }

  function mhNum(v, dec) {
    const n = Number(v || 0);
    return n.toFixed(dec === undefined ? 2 : dec);
  }

  function mhCurrentShift() {
    const now = new Date();
    const isPM = now.getHours() >= 13; // Matches backend api_admin_shift_overview
    return {
      code: isPM ? "PM" : "AM",
      label: isPM ? "Evening Shift" : "Morning Shift",
      isEvening: isPM
    };
  }

  function mhLocalIsoDate(d) {
    const dt = d || new Date();
    const y = dt.getFullYear();
    const m = String(dt.getMonth() + 1).padStart(2, "0");
    const day = String(dt.getDate()).padStart(2, "0");
    return `${y}-${m}-${day}`;
  }

  function mhParseIsoDate(val) {
    if (!val) return "";
    const s = String(val).trim();
    if (/^\d{4}-\d{2}-\d{2}/.test(s)) return s.slice(0, 10);
    const dt = new Date(s);
    if (!Number.isNaN(dt.getTime())) return mhLocalIsoDate(dt);
    return s.slice(0, 10);
  }

  function mhHumanDate(val) {
    const iso = mhParseIsoDate(val);
    if (/^\d{4}-\d{2}-\d{2}$/.test(iso)) {
      const [y, m, d] = iso.split("-").map(Number);
      const dt = new Date(y, m - 1, d);
      return dt.toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" });
    }
    return iso;
  }

  function mhInitials(name) {
    const clean = String(name || "MH").trim();
    const parts = clean.split(/\s+/).filter(Boolean);
    if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
    return clean.slice(0, 2).toUpperCase();
  }

  function mhGetApiBase() {
    if (typeof API !== "undefined" && API) return API;
    if (window.MILK_HUB_API_URL) return window.MILK_HUB_API_URL;
    const isLocal = window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1";
    if (!isLocal) return window.location.origin;
    return window.location.port === "5000" ? window.location.origin : "http://127.0.0.1:5000";
  }

  // ---------- PWA & Offline Banner ----------
  function initOfflineAndPwa() {
    if (!document.querySelector(".mh-offline-banner")) {
      const banner = document.createElement("div");
      banner.className = "mh-offline-banner";
      banner.setAttribute("role", "status");
      banner.setAttribute("aria-live", "polite");
      banner.innerHTML = '<i class="fa-solid fa-wifi"></i> <span>You are offline. Live data entry and payments require a connection.</span>';
      document.body.prepend(banner);
    }

    function syncOnline() {
      document.body.classList.toggle("mh-is-offline", !navigator.onLine);
    }
    window.addEventListener("online", syncOnline);
    window.addEventListener("offline", syncOnline);
    syncOnline();

    if ("serviceWorker" in navigator && (window.location.protocol === "https:" || window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1")) {
      navigator.serviceWorker.register("sw.js").catch(() => {});
    }
  }

  // ---------- Live Topbar Clock & Shift Pill ----------
  function updateTopbarClock() {
    const now = new Date();
    const shift = mhCurrentShift();
    const dateEl = document.getElementById("mhTopbarDate");
    const shiftEl = document.getElementById("mhTopbarShift");
    const shiftText = document.getElementById("mhTopbarShiftText");
    if (dateEl) {
      dateEl.textContent = now.toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short", year: "numeric" });
    }
    if (shiftEl && shiftText) {
      shiftText.textContent = shift.label;
      shiftEl.classList.toggle("is-evening", shift.isEvening);
    }
  }

  // ---------- Sidebar Collapse ----------
  window.toggleSidebarCollapse = function () {
    const collapsed = document.body.classList.toggle("mh-sidebar-collapsed");
    try {
      localStorage.setItem("mh_sidebar_collapsed", collapsed ? "1" : "0");
    } catch (_) {}
    const icon = document.querySelector(".mh-collapse-btn i");
    if (icon) {
      icon.className = collapsed ? "fa-solid fa-angles-right" : "fa-solid fa-angles-left";
    }
  };

  function restoreSidebarState() {
    try {
      if (localStorage.getItem("mh_sidebar_collapsed") === "1" && window.innerWidth > 768) {
        document.body.classList.add("mh-sidebar-collapsed");
        const icon = document.querySelector(".mh-collapse-btn i");
        if (icon) icon.className = "fa-solid fa-angles-right";
      }
    } catch (_) {}
  }

  // ---------- Active Nav & Dynamic Topbar Title Sync ----------
  function syncActiveNavAndTitle(sectionId, isAuthor) {
    const map = isAuthor ? AUTHOR_PAGE_TITLES : USER_PAGE_TITLES;
    const info = map[sectionId];
    const titleEl = document.querySelector(".header-brand-title");
    const subEl = document.querySelector(".header-brand-subtitle");
    if (info && titleEl) {
      titleEl.textContent = info[0];
    }
    if (info && subEl) {
      const centerBadge = document.getElementById(isAuthor ? "authorMilkCenterBadge" : "userMilkCenterBadge");
      const centerText = centerBadge && centerBadge.textContent.trim();
      subEl.textContent = centerText && centerText !== "Milk Centre" ? `${centerText} · ${info[1]}` : info[1];
    }

    // Highlight active sidebar item matching sectionId
    const matchId = sectionId === "dailyRegisterSection" ? "amcu" : sectionId;
    document.querySelectorAll(".sidebar-nav-item").forEach((el) => {
      const oc = el.getAttribute("onclick") || "";
      const isMatch = oc.includes(`'${matchId}'`) || oc.includes(`"${matchId}"`);
      el.classList.toggle("active", isMatch);
      if (isMatch) {
        el.setAttribute("aria-current", "page");
      } else {
        el.removeAttribute("aria-current");
      }
    });

    // Settings button active state
    const settingsBtn = document.querySelector(".settings-icon-btn");
    if (settingsBtn) {
      const isSet = sectionId === "authorSettings" || sectionId === "userSettings";
      settingsBtn.classList.toggle("active", isSet);
    }

    // Mobile bottom nav active state
    let anyBottomMatch = false;
    document.querySelectorAll(".mh-bnav-btn[data-mh-sec]").forEach((btn) => {
      const m = btn.getAttribute("data-mh-sec") === matchId;
      btn.classList.toggle("active", m);
      if (m) anyBottomMatch = true;
    });
    const moreBtn = document.getElementById("mhMoreNavBtn");
    if (moreBtn) {
      moreBtn.classList.toggle("active", !anyBottomMatch);
    }

    // Sync More sheet items
    document.querySelectorAll(".mh-sheet-item[data-mh-sec]").forEach((btn) => {
      btn.classList.toggle("active", btn.getAttribute("data-mh-sec") === matchId);
    });
  }

  // ---------- Keyboard accessibility for sidebar items ----------
  function enhanceSidebarItems() {
    document.querySelectorAll(".sidebar-nav-item").forEach((el) => {
      if (!el.hasAttribute("role")) el.setAttribute("role", "button");
      if (!el.hasAttribute("tabindex")) el.setAttribute("tabindex", "0");
      if (!el.dataset.mhKeyBound) {
        el.dataset.mhKeyBound = "1";
        el.addEventListener("keydown", (e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            el.click();
          }
        });
      }
      // Wrap text node in .mh-nav-label for clean collapsed hiding
      if (!el.querySelector(".mh-nav-label")) {
        const icon = el.querySelector("i");
        const badge = el.querySelector(".badge");
        const labelText = Array.from(el.childNodes)
          .filter((n) => n.nodeType === Node.TEXT_NODE)
          .map((n) => n.textContent.trim())
          .filter(Boolean)
          .join(" ");
        if (labelText && icon) {
          Array.from(el.childNodes).forEach((n) => {
            if (n.nodeType === Node.TEXT_NODE) n.remove();
          });
          const span = document.createElement("span");
          span.className = "mh-nav-label";
          span.textContent = labelText;
          el.setAttribute("title", labelText);
          icon.after(span);
          if (badge) el.appendChild(badge);
        }
      }
    });
  }

  // ---------- Mobile Bottom Nav + More Sheet ----------
  function buildMobileNavigation(isAuthor) {
    if (document.getElementById("mhBottomNav")) return;

    // Gather ALL existing sidebar nav items in EXACT original order
    const navItems = Array.from(document.querySelectorAll(".sidebar-nav .sidebar-nav-item")).map((el) => {
      const oc = el.getAttribute("onclick") || "";
      const secMatch = oc.match(/show(?:User)?Section\(['"]([^'"]+)['"]\)/);
      const secId = secMatch ? secMatch[1] : "";
      const iconEl = el.querySelector("i");
      const iconClass = iconEl ? iconEl.className : "fa-solid fa-circle";
      const labelEl = el.querySelector(".mh-nav-label");
      const fullLabel = labelEl ? labelEl.textContent.trim() : el.textContent.trim();
      return { secId, iconClass, fullLabel, triggerEl: el };
    });

    const primaryIds = isAuthor
      ? [
          { id: "home", label: "Home", icon: "fa-solid fa-house" },
          { id: "amcu", label: "Collection", icon: "fa-solid fa-clipboard-list" },
          { id: "authorProfilesSection", label: "Members", icon: "fa-solid fa-address-card" },
          { id: "memberPayoutPortalSection", label: "Payouts", icon: "fa-solid fa-wallet" }
        ]
      : [
          { id: "homeSection", label: "Home", icon: "fa-solid fa-house" },
          { id: "milkSection", label: "Milk", icon: "fa-solid fa-droplet" },
          { id: "passbookSection", label: "Passbook", icon: "fa-solid fa-book" },
          { id: "feedSection", label: "Feed", icon: "fa-solid fa-wheat-awn" }
        ];

    const nav = document.createElement("nav");
    nav.id = "mhBottomNav";
    nav.className = "mh-bottom-nav";
    nav.setAttribute("aria-label", "Mobile navigation");

    primaryIds.forEach((p) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "mh-bnav-btn";
      btn.setAttribute("data-mh-sec", p.id);
      btn.innerHTML = `<i class="${p.icon}"></i><span>${mhEscape(p.label)}</span>`;
      btn.addEventListener("click", () => {
        const match = navItems.find((n) => n.secId === p.id);
        if (match && match.triggerEl) {
          match.triggerEl.click();
        } else if (isAuthor && typeof window.showSection === "function") {
          window.showSection(p.id);
        } else if (!isAuthor && typeof window.showUserSection === "function") {
          window.showUserSection(p.id);
        }
        window.scrollTo({ top: 0, behavior: "smooth" });
      });
      nav.appendChild(btn);
    });

    const moreBtn = document.createElement("button");
    moreBtn.id = "mhMoreNavBtn";
    moreBtn.type = "button";
    moreBtn.className = "mh-bnav-btn";
    moreBtn.innerHTML = '<i class="fa-solid fa-grip"></i><span>More</span>';
    moreBtn.addEventListener("click", openMoreSheet);
    nav.appendChild(moreBtn);
    document.body.appendChild(nav);

    // Bottom Sheet backdrop & sheet containing ALL tabs in original order
    const backdrop = document.createElement("div");
    backdrop.id = "mhMoreBackdrop";
    backdrop.className = "mh-more-backdrop";
    backdrop.addEventListener("click", closeMoreSheet);

    const sheet = document.createElement("div");
    sheet.id = "mhMoreSheet";
    sheet.className = "mh-more-sheet";
    sheet.setAttribute("role", "dialog");
    sheet.setAttribute("aria-modal", "true");
    sheet.setAttribute("aria-label", "All navigation menu");

    let listHtml = navItems
      .map(
        (n, idx) =>
          `<button type="button" class="mh-sheet-item" data-mh-sec="${mhEscape(n.secId)}" data-mh-idx="${idx}">
            <i class="${mhEscape(n.iconClass)}"></i>
            <span>${mhEscape(n.fullLabel)}</span>
          </button>`
      )
      .join("");

    listHtml += `
      <button type="button" class="mh-sheet-item" data-mh-sec="${isAuthor ? "authorSettings" : "userSettings"}" id="mhSheetSettings">
        <i class="fa-solid fa-gear"></i>
        <span>Settings</span>
      </button>
      <button type="button" class="mh-sheet-item danger" id="mhSheetLogout">
        <i class="fa-solid fa-right-from-bracket"></i>
        <span>Logout</span>
      </button>`;

    sheet.innerHTML = `
      <div class="mh-sheet-handle"></div>
      <div class="mh-sheet-header">
        <span class="mh-sheet-title">All Modules</span>
        <button type="button" class="mh-sheet-close" id="mhSheetCloseBtn" aria-label="Close menu"><i class="fa-solid fa-xmark"></i></button>
      </div>
      <div class="mh-sheet-list">${listHtml}</div>`;

    document.body.appendChild(backdrop);
    document.body.appendChild(sheet);

    sheet.querySelector("#mhSheetCloseBtn").addEventListener("click", closeMoreSheet);
    sheet.querySelectorAll("[data-mh-idx]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.getAttribute("data-mh-idx"));
        closeMoreSheet();
        if (navItems[idx] && navItems[idx].triggerEl) navItems[idx].triggerEl.click();
        window.scrollTo({ top: 0, behavior: "smooth" });
      });
    });
    sheet.querySelector("#mhSheetSettings").addEventListener("click", () => {
      closeMoreSheet();
      const sb = document.querySelector(".settings-icon-btn");
      if (sb) sb.click();
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
    sheet.querySelector("#mhSheetLogout").addEventListener("click", () => {
      closeMoreSheet();
      if (typeof window.logout === "function") window.logout();
    });
  }

  function openMoreSheet() {
    const bd = document.getElementById("mhMoreBackdrop");
    const sh = document.getElementById("mhMoreSheet");
    if (bd) bd.classList.add("open");
    if (sh) sh.classList.add("open");
  }

  function closeMoreSheet() {
    const bd = document.getElementById("mhMoreBackdrop");
    const sh = document.getElementById("mhMoreSheet");
    if (bd) bd.classList.remove("open");
    if (sh) sh.classList.remove("open");
  }

  // ---------- Author Home Dashboard (100% Real Data) ----------
  let authorDashInFlight = false;
  window.renderAuthorHomeDashboard = function () {
    const root = document.getElementById("mhAuthorHomeDash");
    if (!root || authorDashInFlight) return;
    authorDashInFlight = true;

    const shift = mhCurrentShift();
    const today = mhLocalIsoDate();
    const greetName = localStorage.getItem("author_name") || "Operator";
    const greetEl = document.getElementById("mhAuthorGreetName");
    if (greetEl) greetEl.textContent = greetName;

    fetch(`${mhGetApiBase()}/api/admin/shift_overview?date=${today}&shift=${shift.code}`, {
      credentials: "include"
    })
      .then((r) => r.json())
      .then((data) => {
        if (!data || !data.success) return;

        // Sync centre & operator names
        if (data.author_name && greetEl) {
          greetEl.textContent = data.author_name;
          const sbName = document.getElementById("mhSidebarUserName");
          if (sbName) sbName.textContent = data.author_name;
          const sbAv = document.getElementById("mhSidebarAvatar");
          if (sbAv) sbAv.textContent = mhInitials(data.author_name);
        }
        const centerSub = document.getElementById("mhAuthorCenterLine");
        if (centerSub && data.center_title) {
          centerSub.textContent = `${data.center_title} · ${data.shift_label} active`;
        }
        const shiftBadge = document.getElementById("mhHomeShiftBadge");
        if (shiftBadge) {
          shiftBadge.textContent = data.shift_label;
          shiftBadge.className = "mh-badge " + (data.shift === "PM" ? "mh-badge-warning" : "mh-badge-success");
        }

        // Real KPIs — strictly zero when empty
        const setTxt = (id, v) => {
          const el = document.getElementById(id);
          if (el) el.textContent = v;
        };
        setTxt("mhKpiTodayQty", `${mhNum(data.today_total_quantity, 2)} L`);
        setTxt("mhKpiTodayQtyMeta", data.today_entry_count > 0 ? `${data.today_entry_count} collection ${data.today_entry_count === 1 ? "entry" : "entries"} today` : "No collections logged today");
        setTxt("mhKpiMembers", String(data.total_registered_farmers || 0));
        setTxt("mhKpiMembersMeta", data.total_registered_farmers > 0 ? "Registered active suppliers" : "Add your first member");
        setTxt("mhKpiUniqueToday", String(data.unique_members_today || 0));
        setTxt("mhKpiUniqueMeta", `${data.pouring_farmers || 0} unique in ${data.shift === "PM" ? "evening" : "morning"} shift`);
        setTxt("mhKpiTodayAmt", mhMoney(data.today_total_amount));
        setTxt("mhKpiAmtMeta", data.avg_rate > 0 ? `Avg ₹${mhNum(data.avg_rate, 2)}/L this shift` : (data.trend_vs_yesterday || "Based on today's entries"));

        // Morning & Evening shift summary cards
        const renderShift = (s, activeCode, prefix) => {
          const card = document.getElementById(`mhShiftCard${prefix}`);
          if (card) card.classList.toggle("is-active", s.shift === activeCode);
          setTxt(`mhShift${prefix}Qty`, `${mhNum(s.total_quantity, 1)} L`);
          setTxt(`mhShift${prefix}Members`, `${s.unique_members} (${s.entry_count})`);
          setTxt(`mhShift${prefix}Amt`, mhMoney(s.total_amount));
          setTxt(`mhShift${prefix}Quality`, s.entry_count > 0 ? `FAT ${mhNum(s.avg_fat, 2)}% · SNF ${mhNum(s.avg_snf, 2)}%` : "No readings yet");
        };
        if (data.morning_summary) renderShift(data.morning_summary, data.shift, "AM");
        if (data.evening_summary) renderShift(data.evening_summary, data.shift, "PM");

        // Update sidebar feed order badge
        const feedBadge = document.getElementById("sidebarFeedOrdersBadge");
        if (feedBadge && typeof data.pending_feed_orders === "number") {
          feedBadge.textContent = String(data.pending_feed_orders);
        }

        // Real 7-day trend chart
        const trendBox = document.getElementById("mhTrendChartBox");
        if (trendBox) {
          const trend = Array.isArray(data.daily_trend) ? data.daily_trend : [];
          const maxQty = Math.max(...trend.map((d) => Number(d.total_quantity || 0)), 0);
          if (maxQty <= 0) {
            trendBox.innerHTML = `
              <div class="mh-empty-state">
                <i class="fa-solid fa-chart-column"></i>
                <div class="mh-empty-state-title">No collection history yet</div>
                <p class="mh-empty-state-text">Log milk collections in AMCU Direct Entry to view your real 7-day volume trend.</p>
              </div>`;
          } else {
            trendBox.innerHTML = `
              <div class="mh-trend-wrap" role="img" aria-label="Last 7 days milk collection volume chart">
                ${trend
                  .map((d) => {
                    const pct = maxQty > 0 ? Math.max((Number(d.total_quantity || 0) / maxQty) * 100, d.total_quantity > 0 ? 6 : 0) : 0;
                    const isToday = d.date === today;
                    return `<div class="mh-trend-col${isToday ? " is-today" : ""}" title="${mhEscape(d.label)}: ${mhNum(d.total_quantity, 1)} L (${d.unique_members} members)">
                      <span class="mh-trend-val">${d.total_quantity > 0 ? mhNum(d.total_quantity, 0) + "L" : "0"}</span>
                      <div class="mh-trend-bar-track">
                        <div class="mh-trend-bar-fill" style="height:${pct.toFixed(1)}%"></div>
                      </div>
                      <span class="mh-trend-label">${mhEscape(d.day)}</span>
                    </div>`;
                  })
                  .join("")}
              </div>`;
          }
        }

        // Recent collection entries table
        const tbody = document.getElementById("mhRecentEntriesBody");
        if (tbody) {
          const recents = Array.isArray(data.recent_entries) ? data.recent_entries : [];
          if (!recents.length) {
            tbody.innerHTML = `<tr><td colspan="7" class="mh-empty-state" style="padding:28px;">No milk collection entries recorded yet.</td></tr>`;
          } else {
            tbody.innerHTML = recents
              .map((r) => {
                const isPaid = String(r.payment_status).toLowerCase() === "paid";
                return `<tr>
                  <td>
                    <div style="font-weight:600;">${mhEscape(r.user_name)}</div>
                    <div style="font-size:11.5px; color:var(--mh-muted);">${mhEscape(r.user_id)}</div>
                  </td>
                  <td>
                    <div>${mhEscape(r.date)}</div>
                    <span class="mh-badge ${r.shift === "PM" ? "mh-badge-warning" : "mh-badge-primary"}" style="margin-top:2px;">${mhEscape(r.shift)}</span>
                  </td>
                  <td class="num">${mhNum(r.quantity, 2)} L</td>
                  <td class="num">${mhNum(r.fat, 2)}%</td>
                  <td class="num">${mhNum(r.snf, 2)}%</td>
                  <td class="num" style="font-weight:700; color:var(--mh-success);">${mhMoney(r.total_amount)}</td>
                  <td><span class="mh-badge ${isPaid ? "mh-badge-success" : "mh-badge-warning"}">${mhEscape(r.payment_status)}</span></td>
                </tr>`;
              })
              .join("");
          }
        }
      })
      .catch(() => {
        const tbody = document.getElementById("mhRecentEntriesBody");
        if (tbody) {
          tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding:24px; color:var(--mh-muted);">Unable to load collection summary right now.</td></tr>`;
        }
      })
      .finally(() => {
        authorDashInFlight = false;
      });
  };

  // ---------- Farmer Home Dashboard & Mobile Cards ----------
  let farmerDashInFlight = false;
  window.renderFarmerHomeDashboard = function () {
    const uid = localStorage.getItem("user_id");
    const authorId = localStorage.getItem("author_id") || "";
    if (!uid || farmerDashInFlight) return;
    const root = document.getElementById("mhFarmerHomeDash");
    if (!root) return;
    farmerDashInFlight = true;

    const setTxt = (id, v) => {
      const el = document.getElementById(id);
      if (el) el.textContent = v;
    };

    const userName = localStorage.getItem("user_name") || "Farmer";
    setTxt("mhFarmerGreetName", `Welcome, ${userName}`);

    // 1. Summary KPIs from /api/farmer/summary
    fetch(`${mhGetApiBase()}/api/farmer/summary`, { credentials: "include" })
      .then((r) => r.json())
      .then((res) => {
        if (res && res.success && res.data) {
          const d = res.data;
          setTxt("mhFarmerTotalLitres", `${mhNum(d.total_litres, 1)} L`);
          setTxt("mhFarmerTotalMeta", `${d.total_entries || 0} pours (last 30 days)`);
          setTxt("mhFarmerEarnings", mhMoney(d.gross_earnings));
          setTxt("mhFarmerEarningsMeta", `Feed deductions: ${mhMoney(d.total_feed_deductions)}`);
          setTxt("mhFarmerPending", mhMoney(d.pending_payout));
          setTxt("mhFarmerPendingMeta", d.pending_payout > 0 ? "Awaiting settlement" : "All settled");
        }
      })
      .catch(() => {});

    // 2. Today + Recent records for shift split & mobile cards
    fetch(`${mhGetApiBase()}/get_milk_records/${encodeURIComponent(uid)}?author_id=${encodeURIComponent(authorId)}`, {
      credentials: "include"
    })
      .then((r) => r.json())
      .then((res) => {
        const rows = (res && res.success && Array.isArray(res.data)) ? res.data : [];
        const today = mhLocalIsoDate();
        const todayRows = rows.filter((r) => mhParseIsoDate(r.date) === today);
        const todayQty = todayRows.reduce((a, r) => a + Number(r.quantity || 0), 0);
        const todayAmt = todayRows.reduce((a, r) => a + Number(r.total_amount || 0), 0);
        setTxt("mhFarmerTodayMilk", `${mhNum(todayQty, 2)} L`);
        setTxt("mhFarmerTodayMeta", todayRows.length ? `${mhMoney(todayAmt)} earned today` : "No pours today yet");

        const amRows = todayRows.filter((r) => String(r.shift).toUpperCase() === "AM");
        const pmRows = todayRows.filter((r) => String(r.shift).toUpperCase() === "PM");
        const fillShift = (list, prefix) => {
          const q = list.reduce((a, r) => a + Number(r.quantity || 0), 0);
          const amt = list.reduce((a, r) => a + Number(r.total_amount || 0), 0);
          setTxt(`mhFarmer${prefix}Qty`, `${mhNum(q, 2)} L`);
          setTxt(`mhFarmer${prefix}Amt`, mhMoney(amt));
          setTxt(`mhFarmer${prefix}Meta`, list.length ? `${list.length} ${list.length === 1 ? "entry" : "entries"}` : "No supply");
        };
        fillShift(amRows, "AM");
        fillShift(pmRows, "PM");

        // Mirror recent milk history cards (mobile & overview)
        renderMobileMilkCards("mhFarmerRecentCards", rows.slice(0, 6), false);
        renderMobileMilkCards("mhFarmerAllMilkCards", rows, true);
      })
      .catch(() => {})
      .finally(() => {
        farmerDashInFlight = false;
      });
  };

  function renderMobileMilkCards(containerId, rows, showReceipt) {
    const box = document.getElementById(containerId);
    if (!box) return;
    if (!rows || !rows.length) {
      box.innerHTML = `<div class="mh-empty-state"><i class="fa-solid fa-droplet-slash"></i><div class="mh-empty-state-title">No milk records yet</div><p class="mh-empty-state-text">Your poured milk collections will appear here.</p></div>`;
      return;
    }
    box.innerHTML = rows
      .map((r) => {
        const shift = String(r.shift || "AM").toUpperCase();
        const isPM = shift === "PM";
        const isPaid = String(r.payment_status || "").toLowerCase() === "paid";
        const rate = r.per_litre ?? r.price_per_litre ?? 0;
        const dStr = mhHumanDate(r.date);
        return `
          <div class="mh-rec-card">
            <div class="mh-rec-top">
              <div class="mh-rec-left">
                <span class="mh-rec-icon${isPM ? " pm" : ""}">
                  <i class="fa-solid ${isPM ? "fa-moon" : "fa-sun"}"></i>
                </span>
                <div>
                  <div class="mh-rec-date">${mhEscape(dStr)} · ${isPM ? "Evening (PM)" : "Morning (AM)"}</div>
                  <div class="mh-rec-sub">${mhEscape(r.milk_type || "Cow")} Milk</div>
                </div>
              </div>
              <div class="mh-rec-amount">${mhMoney(r.total_amount)}</div>
            </div>
            <div class="mh-rec-grid">
              <div><div class="mh-rec-cell-label">Qty</div><div class="mh-rec-cell-val">${mhNum(r.quantity, 2)} L</div></div>
              <div><div class="mh-rec-cell-label">FAT</div><div class="mh-rec-cell-val">${mhNum(r.fat, 2)}%</div></div>
              <div><div class="mh-rec-cell-label">SNF</div><div class="mh-rec-cell-val">${mhNum(r.snf, 2)}%</div></div>
              <div><div class="mh-rec-cell-label">Rate</div><div class="mh-rec-cell-val">₹${mhNum(rate, 2)}</div></div>
            </div>
            <div class="mh-rec-footer">
              <span class="mh-badge ${isPaid ? "mh-badge-success" : "mh-badge-warning"}">${mhEscape(r.payment_status || "Unpaid")}</span>
              ${
                showReceipt
                  ? `<button type="button" class="mh-btn" style="height:34px; min-height:34px; padding:0 10px; font-size:12px;" onclick="showUserSection('passbookSection'); if (typeof loadFarmerPassbook === 'function') loadFarmerPassbook();"><i class="fa-solid fa-receipt"></i> Passbook</button>`
                  : ""
              }
            </div>
          </div>`;
      })
      .join("");
  }

  // ---------- Wrap showSection & showUserSection cleanly ----------
  function wrapSectionSwitchers(isAuthor) {
    if (isAuthor && typeof window.showSection === "function" && !window.showSection._mhWrapped) {
      const orig = window.showSection;
      window.showSection = function (id) {
        const res = orig.apply(this, arguments);
        syncActiveNavAndTitle(id, true);
        if (id === "home") window.renderAuthorHomeDashboard();
        return res;
      };
      window.showSection._mhWrapped = true;
    }

    if (!isAuthor && typeof window.showUserSection === "function" && !window.showUserSection._mhWrapped) {
      const origU = window.showUserSection;
      window.showUserSection = function (id) {
        const res = origU.apply(this, arguments);
        syncActiveNavAndTitle(id, false);
        if (id === "homeSection" || id === "milkSection") window.renderFarmerHomeDashboard();
        return res;
      };
      window.showUserSection._mhWrapped = true;
    }
  }

  // ---------- Sync sidebar profile footer ----------
  function syncSidebarUserMeta(isAuthor) {
    const nameEl = document.getElementById("mhSidebarUserName");
    const subEl = document.getElementById("mhSidebarUserSub");
    const avEl = document.getElementById("mhSidebarAvatar");
    const name = isAuthor
      ? localStorage.getItem("author_name") || "Centre Operator"
      : localStorage.getItem("user_name") || "Farmer Member";
    const sub = isAuthor
      ? localStorage.getItem("milk_center_name") || "Collection Centre"
      : "ID: " + (localStorage.getItem("user_id") || "");
    if (nameEl) nameEl.textContent = name;
    if (subEl) subEl.textContent = sub;
    if (avEl) avEl.textContent = mhInitials(name);
  }

  // ---------- Prevent accidental double clicks on critical forms ----------
  function guardForms() {
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") closeMoreSheet();
    });
  }

  // ---------- Init ----------
  document.addEventListener("DOMContentLoaded", () => {
    const isAuthor = !!document.getElementById("home") && !!document.getElementById("amcu");
    const isUser = !!document.getElementById("homeSection") && !!document.getElementById("milkSection");

    initOfflineAndPwa();
    guardForms();

    if (!isAuthor && !isUser) return;

    document.body.classList.add("mh-app-body");
    restoreSidebarState();
    enhanceSidebarItems();
    syncSidebarUserMeta(isAuthor);
    buildMobileNavigation(isAuthor);
    wrapSectionSwitchers(isAuthor);
    updateTopbarClock();
    setInterval(updateTopbarClock, 30000);

    // Sync initial active state & load home dashboard
    const initialSec = isAuthor ? "home" : "homeSection";
    syncActiveNavAndTitle(initialSec, isAuthor);
    if (isAuthor) {
      window.renderAuthorHomeDashboard();
    } else {
      window.renderFarmerHomeDashboard();
    }

    // Re-sync sidebar user meta once profile fetch finishes
    setTimeout(() => syncSidebarUserMeta(isAuthor), 1200);
    setTimeout(() => syncSidebarUserMeta(isAuthor), 3000);
  });
})();
