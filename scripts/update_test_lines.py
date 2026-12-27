lines = open('scripts/test_client_e2e_payout.py', 'r', encoding='utf-8').readlines()
new_lines = lines[:166] + [
    'assert kpis2["paid_members_count"] == 1\n',
    'assert kpis2["unpaid_members_count"] == 1\n',
    'assert kpis2["paid_ratio_display"] == "1 / 1 Paid"\n',
    'assert kpis2["open_advances"] == 0.0\n',
    'assert kpis2["recovered_advances"] == 150.0\n',
    'assert kpis2["total_payable"] == 1050.0\n',
    'print("Post-payout overview assertion PASSED!")\n',
    'print("\\n========================================================")\n',
    'print("ALL 9 CRITICAL E2E MEMBER ACCOUNT AND PAYOUT CHECKS PASSED!")\n',
    'print("========================================================")\n'
]
open('scripts/test_client_e2e_payout.py', 'w', encoding='utf-8').writelines(new_lines)
print('Updated test lines successfully!')
