# 1. Update test_client_e2e_payout.py
p1 = 'scripts/test_client_e2e_payout.py'
c1 = open(p1, 'r', encoding='utf-8').read()
c1 = c1.replace('kpis = resp.get_json()["kpis"]', 'kpis = resp.get_json().get("kpi") or resp.get_json().get("kpis")')
c1 = c1.replace('kpis2 = resp.get_json()["kpis"]', 'kpis2 = resp.get_json().get("kpi") or resp.get_json().get("kpis")')
c1 = c1.replace('kpis["paid_count"]', '(kpis.get("paid_members_count") if kpis.get("paid_members_count") is not None else kpis.get("paid_count"))')
c1 = c1.replace('kpis["total_members_with_dues"]', '(kpis.get("unpaid_members_count") if kpis.get("unpaid_members_count") is not None else kpis.get("total_members_with_dues"))')
c1 = c1.replace('kpis2["paid_count"]', '(kpis2.get("paid_members_count") if kpis2.get("paid_members_count") is not None else kpis2.get("paid_count"))')
c1 = c1.replace('kpis2["total_members_with_dues"]', '(kpis2.get("unpaid_members_count") if kpis2.get("unpaid_members_count") is not None else kpis2.get("total_members_with_dues"))')
open(p1, 'w', encoding='utf-8').write(c1)
print('Updated test_client_e2e_payout.py')

# 2. Update frontend/script.js
p2 = 'frontend/script.js'
c2 = open(p2, 'r', encoding='utf-8').read()
old_part = 'if (res.success && res.kpis) {\n        const k = res.kpis;'
new_part = 'if (res.success && (res.kpi || res.kpis)) {\n        const k = res.kpi || res.kpis;'
if old_part in c2:
    c2 = c2.replace(old_part, new_part)
    c2 = c2.replace('if (prEl) prEl.textContent = k.paid_ratio || `${k.paid_count || 0} / ${k.total_members_with_dues || 0} Paid`;', 'const paidCnt = k.paid_members_count !== undefined ? k.paid_members_count : (k.paid_count || 0); const duesCnt = k.unpaid_members_count !== undefined ? k.unpaid_members_count : (k.total_members_with_dues || 0); if (prEl) prEl.textContent = k.paid_ratio_display || k.paid_ratio || `${paidCnt} / ${duesCnt} Paid`;')
    open(p2, 'w', encoding='utf-8').write(c2)
    print('Updated frontend/script.js')
else:
    print('Pattern not matched in script.js')
