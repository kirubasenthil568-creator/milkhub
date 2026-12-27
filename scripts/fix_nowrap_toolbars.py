css_nowrap_fix = """
/* Prevent unwanted secondary wrapping on toolbars */
.dispute-filter-controls {
  display: flex !important;
  align-items: center !important;
  gap: 8px !important;
  flex-wrap: nowrap !important;
}

.dispute-search-box {
  width: 180px !important;
}

.directory-toolbar-right {
  display: flex !important;
  align-items: center !important;
  gap: 8px !important;
  flex-wrap: nowrap !important;
}
"""

with open('frontend/style.css', 'a', encoding='utf-8') as f:
    f.write(css_nowrap_fix)

print("Appended nowrap fixes to style.css.")
