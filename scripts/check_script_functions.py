with open('frontend/script.js', 'r', encoding='utf-8') as f:
    text = f.read()

import re

for fn in ['switchPortalTab', 'showSettingsTab', 'filterOverallReportTable', 'filterAdminFeedOrders', 'filterFeedCatalogTable']:
    pos = text.find(f'function {fn}(')
    print(f"{fn}: {'Found at ' + str(pos) if pos != -1 else 'NOT FOUND'}")
