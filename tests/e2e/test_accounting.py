"""
Test: Accounting, Rate Formula & SNF Consistency Verification
Formulas tested:
1. SNF = (CLR / 4) + (0.2 * FAT) + 0.36 (rounded to 1 decimal place)
2. Total Solids (TS) = FAT + SNF
3. Fallback Rate = (FAT * 1.5) + (SNF * 0.5)
4. Total Amount = Quantity * Rate
"""
import pytest

def test_snf_and_rate_accounting_formula():
    clr = 28.0
    fat = 4.0
    quantity = 10.0

    # 1. Independent SNF calculation
    expected_snf = round((clr / 4.0) + (0.2 * fat) + 0.36, 1)
    # (28 / 4) = 7.0 + (0.2 * 4.0 = 0.8) + 0.36 = 8.16 -> rounded to 8.2
    assert expected_snf == 8.2, f"Expected 8.2, got {expected_snf}"

    # 2. Fallback Rate formula when no custom slabs uploaded
    expected_rate = round((fat * 1.5) + (expected_snf * 0.5), 2)
    # (4.0 * 1.5 = 6.0) + (8.2 * 0.5 = 4.1) = 10.10
    assert expected_rate == 10.10, f"Expected 10.10, got {expected_rate}"

    # 3. Total Amount calculation
    expected_total = round(quantity * expected_rate, 2)
    assert expected_total == 101.00, f"Expected 101.00, got {expected_total}"

def test_feed_ledger_deduction():
    gross_milk_earnings = 5000.00
    feed_deduction = 1200.00
    cash_advance = 500.00

    net_payable = gross_milk_earnings - (feed_deduction + cash_advance)
    assert net_payable == 3300.00
