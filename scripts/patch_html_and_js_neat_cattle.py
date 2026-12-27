import re

# 1. Update frontend/author.html
with open("frontend/author.html", "r", encoding="utf-8") as f:
    author_html = f.read()

target_author_bar = """                <div class="animals-header-bar">
                  <div>
                    <h3 class="erp-card-title"><i class="fa-solid fa-cow"></i> All Center Livestock Herd</h3>
                    <small class="animals-sub-text">Filter cattle by member, species, or lactation stage.</small>
                  </div>
                  <div class="animals-filter-actions">
                    <select id="authorAnimalMemberFilter" class="input-field animals-filter-select" onchange="loadAuthorAnimals(this.value)" title="Filter by Member">
                      <option value="">-- All Center Members --</option>
                    </select>
                    <select id="authorAnimalStatusFilter" class="input-field animals-filter-select" onchange="loadAuthorAnimals()" title="Filter by Status">
                      <option value="">All Statuses</option>
                      <option value="MILKING">Milking</option>
                      <option value="DRY">Dry</option>
                      <option value="PREGNANT">Pregnant</option>
                      <option value="SOLD">Sold</option>
                      <option value="DEAD">Dead</option>
                    </select>
                    <select id="authorAnimalSpeciesFilter" class="input-field animals-filter-select" onchange="loadAuthorAnimals()" title="Filter by Species">
                      <option value="">All Species</option>
                      <option value="COW">Cow</option>
                      <option value="BUFFALO">Buffalo</option>
                    </select>
                    <button type="button" class="btn-primary animals-add-btn" onclick="openAuthorAnimalModal()">
                      <i class="fa-solid fa-plus"></i> Register Animal
                    </button>
                  </div>
                </div>"""

replacement_author_bar = """                <div class="animals-header-bar">
                  <div class="animals-header-info">
                    <div class="animals-header-title-row">
                      <div class="animals-header-icon-box">
                        <i class="fa-solid fa-cow"></i>
                      </div>
                      <div>
                        <div style="display:flex; align-items:center; gap:8px;">
                          <h3 class="animals-main-title">All Center Livestock Herd</h3>
                          <span id="authorCattleCountBadge" class="animals-count-badge">0 Head</span>
                        </div>
                        <small class="animals-sub-text">Filter cattle by member, species, or lactation stage.</small>
                      </div>
                    </div>
                  </div>
                  <div class="animals-filter-actions">
                    <select id="authorAnimalMemberFilter" class="animals-filter-select" onchange="loadAuthorAnimals(this.value)" title="Filter by Member">
                      <option value="">-- All Center Members --</option>
                    </select>
                    <select id="authorAnimalStatusFilter" class="animals-filter-select" onchange="loadAuthorAnimals()" title="Filter by Status">
                      <option value="">All Statuses</option>
                      <option value="MILKING">Milking</option>
                      <option value="DRY">Dry</option>
                      <option value="PREGNANT">Pregnant</option>
                      <option value="SOLD">Sold</option>
                      <option value="DEAD">Dead</option>
                    </select>
                    <select id="authorAnimalSpeciesFilter" class="animals-filter-select" onchange="loadAuthorAnimals()" title="Filter by Species">
                      <option value="">All Species</option>
                      <option value="COW">Cow</option>
                      <option value="BUFFALO">Buffalo</option>
                    </select>
                    <button type="button" class="btn-primary animals-add-btn" onclick="openAuthorAnimalModal()">
                      <i class="fa-solid fa-plus"></i> Register Animal
                    </button>
                  </div>
                </div>"""

if target_author_bar in author_html:
    author_html = author_html.replace(target_author_bar, replacement_author_bar)
    print("Replaced animals-header-bar in author.html")
else:
    print("Target animals-header-bar not found in author.html, checking fuzzy match...")
    pattern = r'<div class="animals-header-bar">.*?<button type="button" class="btn-primary animals-add-btn"[^>]*>.*?</button>\s*</div>\s*</div>'
    match = re.search(pattern, author_html, re.DOTALL)
    if match:
        author_html = author_html[:match.start()] + replacement_author_bar + author_html[match.end():]
        print("Fuzzy replaced animals-header-bar in author.html")

# Bump cache buster in author.html
author_html = author_html.replace("style.css?v=20261102_11", "style.css?v=20261102_12")
author_html = author_html.replace("script.js?v=20261102_11", "script.js?v=20261102_12")
with open("frontend/author.html", "w", encoding="utf-8") as f:
    f.write(author_html)


# 2. Update frontend/user.html
with open("frontend/user.html", "r", encoding="utf-8") as f:
    user_html = f.read()

target_user_bar = """              <div class="animals-header-bar">
                <div>
                  <h2 class="erp-card-title"><i class="fa-solid fa-cow"></i> My Cattle & Animal Profiles</h2>
                  <p class="animals-sub-text">Track your milking cows & buffalos, calving dates, and lactation stages.</p>
                </div>
                <div class="animals-filter-actions">
                  <select id="userAnimalStatusFilter" class="input-field animals-filter-select" onchange="loadFarmerAnimals()" title="Filter by Status">
                    <option value="">All Statuses</option>
                    <option value="MILKING">Milking</option>
                    <option value="DRY">Dry</option>
                    <option value="PREGNANT">Pregnant</option>
                    <option value="SOLD">Sold</option>
                    <option value="DEAD">Dead</option>
                  </select>
                  <select id="userAnimalSpeciesFilter" class="input-field animals-filter-select" onchange="loadFarmerAnimals()" title="Filter by Species">
                    <option value="">All Species</option>
                    <option value="COW">Cow</option>
                    <option value="BUFFALO">Buffalo</option>
                  </select>
                  <button type="button" class="btn-primary animals-add-btn" onclick="openFarmerAnimalModal()">
                    <i class="fa-solid fa-plus"></i> Add Cattle
                  </button>
                </div>
              </div>"""

replacement_user_bar = """              <div class="animals-header-bar">
                <div class="animals-header-info">
                  <div class="animals-header-title-row">
                    <div class="animals-header-icon-box">
                      <i class="fa-solid fa-cow"></i>
                    </div>
                    <div>
                      <h2 class="animals-main-title">My Cattle &amp; Livestock Profiles</h2>
                      <p class="animals-sub-text">Track your milking cows &amp; buffalos, calving dates, and lactation stages.</p>
                    </div>
                  </div>
                </div>
                <div class="animals-filter-actions">
                  <select id="userAnimalStatusFilter" class="animals-filter-select" onchange="loadFarmerAnimals()" title="Filter by Status">
                    <option value="">All Statuses</option>
                    <option value="MILKING">Milking</option>
                    <option value="DRY">Dry</option>
                    <option value="PREGNANT">Pregnant</option>
                    <option value="SOLD">Sold</option>
                    <option value="DEAD">Dead</option>
                  </select>
                  <select id="userAnimalSpeciesFilter" class="animals-filter-select" onchange="loadFarmerAnimals()" title="Filter by Species">
                    <option value="">All Species</option>
                    <option value="COW">Cow</option>
                    <option value="BUFFALO">Buffalo</option>
                  </select>
                  <button type="button" class="btn-primary animals-add-btn" onclick="openFarmerAnimalModal()">
                    <i class="fa-solid fa-plus"></i> Add Cattle
                  </button>
                </div>
              </div>"""

if target_user_bar in user_html:
    user_html = user_html.replace(target_user_bar, replacement_user_bar)
    print("Replaced animals-header-bar in user.html")
else:
    print("Target user-bar not found, checking fuzzy match...")
    pattern_user = r'<div class="animals-header-bar">.*?<button type="button" class="btn-primary animals-add-btn"[^>]*>.*?</button>\s*</div>\s*</div>'
    match_u = re.search(pattern_user, user_html, re.DOTALL)
    if match_u:
        user_html = user_html[:match_u.start()] + replacement_user_bar + user_html[match_u.end():]
        print("Fuzzy replaced animals-header-bar in user.html")

user_html = user_html.replace("style.css?v=20261102_11", "style.css?v=20261102_12")
user_html = user_html.replace("script.js?v=20261102_11", "script.js?v=20261102_12")
with open("frontend/user.html", "w", encoding="utf-8") as f:
    f.write(user_html)


# 3. Update frontend/index.html cache busters
with open("frontend/index.html", "r", encoding="utf-8") as f:
    idx_html = f.read()
idx_html = idx_html.replace("style.css?v=20261102_11", "style.css?v=20261102_12")
idx_html = idx_html.replace("script.js?v=20261102_11", "script.js?v=20261102_12")
with open("frontend/index.html", "w", encoding="utf-8") as f:
    f.write(idx_html)


# 4. Update frontend/script.js
with open("frontend/script.js", "r", encoding="utf-8") as f:
    js = f.read()

# In renderAnimalCardHtml: ensure status class is added to animal-card
js = js.replace('<div class="animal-card">', '<div class="animal-card status-${(a.status || \'milking\').toLowerCase()}">')

# In loadAuthorAnimals: update noticeEl and empty state
old_notice = 'noticeEl.innerHTML = `<span style="background:#eff6ff; border:1px solid #bfdbfe; color:#1e40af; padding:5px 12px; border-radius:6px; font-size:0.85rem; font-weight:600; display:inline-flex; align-items:center; gap:8px;"><i class="fa-solid fa-filter"></i> Showing cattle for Member #${escapeHtml(memberFilter)} <button type="button" onclick="clearAuthorAnimalFilter()" style="border:none; background:transparent; color:#dc2626; cursor:pointer; font-weight:700; margin-left:4px;" title="Clear member filter">&times; Clear</button></span>`;'
new_notice = 'noticeEl.innerHTML = `<div class="cattle-active-filter-banner"><i class="fa-solid fa-filter"></i> Showing cattle for Member <b>#${escapeHtml(memberFilter)}</b> <button type="button" class="cattle-clear-filter-btn" onclick="clearAuthorAnimalFilter()" title="Clear member filter"><i class="fa-solid fa-xmark"></i> Clear</button></div>`;'
if old_notice in js:
    js = js.replace(old_notice, new_notice)
    print("Updated noticeEl in script.js")

old_empty_author = """      if (currentAuthorAnimalsList.length === 0) {
        grid.innerHTML = `
          <div class="animals-empty-state">
            <i class="fa-solid fa-cow icon-empty-cow"></i>
            <h4 class="empty-title">No animals found</h4>
            <p class="empty-sub">${memberFilter ? `No cattle registered for Member #${escapeHtml(memberFilter)} yet.` : 'Click "+ Register Animal" above to add cattle for your collection center members.'}</p>
            ${memberFilter ? `<button type="button" class="btn-outline" onclick="clearAuthorAnimalFilter()" style="margin-top:10px;"><i class="fa-solid fa-arrows-rotate"></i> Show All Members' Cattle</button>` : ''}
          </div>
        `;
        return;
      }"""

new_empty_author = """      if (currentAuthorAnimalsList.length === 0) {
        grid.innerHTML = `
          <div class="animals-empty-state">
            <div class="empty-state-icon-wrapper">
              <i class="fa-solid fa-cow"></i>
            </div>
            <h4 class="empty-title">No Cattle Profiles Found</h4>
            <p class="empty-sub">${memberFilter ? `No cattle registered for Member #${escapeHtml(memberFilter)} matching current filters.` : 'No cattle found matching the selected filter criteria. You can reset filters or register a new animal.'}</p>
            <div class="empty-state-actions">
              ${memberFilter || statusFilter || speciesFilter ? `
                <button type="button" class="empty-action-btn btn-outline" onclick="resetAllAuthorAnimalFilters()">
                  <i class="fa-solid fa-arrows-rotate"></i> Reset Filters
                </button>` : ''}
              <button type="button" class="empty-action-btn btn-primary" onclick="openAuthorAnimalModal(${memberFilter ? `null, '${escapeJsArg(memberFilter)}'` : ''})">
                <i class="fa-solid fa-plus"></i> Register Animal
              </button>
            </div>
          </div>
        `;
        return;
      }"""

if old_empty_author in js:
    js = js.replace(old_empty_author, new_empty_author)
    print("Updated empty state in loadAuthorAnimals in script.js")

old_empty_farmer = """      if (currentFarmerAnimalsList.length === 0) {
        grid.innerHTML = `
          <div class="animals-empty-state">
            <i class="fa-solid fa-cow icon-empty-cow"></i>
            <h4 class="empty-title">No animals registered yet</h4>
            <p class="empty-sub">Add your dairy cattle to track calving dates and lactation stages.</p>
          </div>
        `;
        return;
      }"""

new_empty_farmer = """      if (currentFarmerAnimalsList.length === 0) {
        grid.innerHTML = `
          <div class="animals-empty-state">
            <div class="empty-state-icon-wrapper">
              <i class="fa-solid fa-cow"></i>
            </div>
            <h4 class="empty-title">No Cattle Profiles Found</h4>
            <p class="empty-sub">Add your dairy cows and buffalos to easily track lactation cycles, days in milk, and calving records.</p>
            <div class="empty-state-actions">
              ${statusFilter || speciesFilter ? `
                <button type="button" class="empty-action-btn btn-outline" onclick="resetAllFarmerAnimalFilters()">
                  <i class="fa-solid fa-arrows-rotate"></i> Reset Filters
                </button>` : ''}
              <button type="button" class="empty-action-btn btn-primary" onclick="openFarmerAnimalModal()">
                <i class="fa-solid fa-plus"></i> Add New Cattle
              </button>
            </div>
          </div>
        `;
        return;
      }"""

if old_empty_farmer in js:
    js = js.replace(old_empty_farmer, new_empty_farmer)
    print("Updated empty state in loadFarmerAnimals in script.js")

# Add reset filter helper functions if not present
reset_helpers = """
function resetAllAuthorAnimalFilters() {
  const mf = document.getElementById("authorAnimalMemberFilter");
  const sf = document.getElementById("authorAnimalStatusFilter");
  const spf = document.getElementById("authorAnimalSpeciesFilter");
  if (mf) mf.value = "";
  if (sf) sf.value = "";
  if (spf) spf.value = "";
  loadAuthorAnimals("");
}

function resetAllFarmerAnimalFilters() {
  const sf = document.getElementById("userAnimalStatusFilter");
  const spf = document.getElementById("userAnimalSpeciesFilter");
  if (sf) sf.value = "";
  if (spf) spf.value = "";
  loadFarmerAnimals();
}
"""

if "function resetAllAuthorAnimalFilters" not in js:
    js += "\n" + reset_helpers
    print("Added reset filter helper functions to script.js")

with open("frontend/script.js", "w", encoding="utf-8") as f:
    f.write(js)

print("All frontend files updated successfully!")
