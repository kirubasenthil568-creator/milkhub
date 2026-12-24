"""
test_payout_kpi.py
Comprehensive automated test suite for Center Financial Overview & 5 Summary KPI Cards.
Derived directly from ORIGINAL_REQUEST.md (R1.1) and PROJECT.md (F1).

KPIs Tested:
1. Milk Credits (+): Total monetary credit accumulated from morning and evening milk collections in active billing cycle.
2. Feed Deductions (−): Total accumulated cost of cattle feed bags, silage, and mineral supplements on credit.
3. Open Advances (−): Outstanding unrecovered cash advances currently held by farmers (status = 'OPEN').
4. Total Payable (=): Center-wide net financial obligation: Total Payable = sum(Milk Credits - Feed Deductions - Recovered Advances).
5. Paid / Not Paid Ratio: Count comparing members whose payments have cleared against members with pending dues (e.g. '12 / 18 Paid').

Boundary Conditions:
- Empty cycle / zero members
- Single member variations (zero dues, positive dues, indebted)
- High volume scale with Decimal exactness
- Filter window boundaries (start_date, end_date)
"""

import pytest
from decimal import Decimal
from datetime import date, timedelta
from tests.payout_domain import (
    MilkEntry,
    FeedEntry,
    AdvanceEntry,
    MemberAccount,
    CenterFinancialOverviewCalculator,
    to_decimal,
)


# ==============================================================================
# TIER 1: FEATURE COVERAGE (HAPPY PATH & CORE FORMULA VERIFICATION)
# ==============================================================================

def test_kpi_milk_credits_morning_and_evening_sum():
    """R1.1 / F1: Verifies morning and evening collections across members are aggregated accurately."""
    start_d = date(2026, 11, 1)
    end_d = date(2026, 11, 15)

    m1 = MemberAccount("M101", "Ramesh Kumar")
    m1.add_milk(MilkEntry(1, "M101", start_d, "Morning", 10.0, 40.0, 400.00))
    m1.add_milk(MilkEntry(2, "M101", start_d, "Evening", 12.5, 42.0, 525.00))

    m2 = MemberAccount("M102", "Suresh Patel")
    m2.add_milk(MilkEntry(3, "M102", date(2026, 11, 5), "Morning", 20.0, 41.5, 830.00))
    m2.add_milk(MilkEntry(4, "M102", date(2026, 11, 5), "Evening", 15.0, 41.0, 615.00))

    overview = CenterFinancialOverviewCalculator.calculate_overview([m1, m2], start_d, end_d)

    # Expected: 400.00 + 525.00 + 830.00 + 615.00 = 2370.00
    assert overview["milk_credits"] == 2370.00
    assert overview["feed_deductions"] == 0.00
    assert overview["open_advances"] == 0.00
    assert overview["total_payable"] == 2370.00


def test_kpi_feed_deductions_aggregation():
    """R1.1 / F1: Verifies multiple feed types (pellets, mash, supplements) sum to Feed Deductions."""
    start_d = date(2026, 11, 1)
    end_d = date(2026, 11, 15)

    m1 = MemberAccount("M101", "Ramesh Kumar")
    m1.add_feed(FeedEntry(1, "M101", date(2026, 11, 2), "Cattle Feed Pellet 50kg", 2.0, 1800.00))
    m1.add_feed(FeedEntry(2, "M101", date(2026, 11, 4), "Mineral Mixture 1kg", 3.0, 450.00))

    m2 = MemberAccount("M102", "Suresh Patel")
    m2.add_feed(FeedEntry(3, "M102", date(2026, 11, 7), "Corn Silage Bale", 1.0, 750.00))

    overview = CenterFinancialOverviewCalculator.calculate_overview([m1, m2], start_d, end_d)

    # Expected: 1800.00 + 450.00 + 750.00 = 3000.00
    assert overview["feed_deductions"] == 3000.00


def test_kpi_open_advances_only_status_open_counted():
    """R1.1 / F1: Verifies only unrecovered advances with status = 'OPEN' count in Open Advances KPI."""
    m1 = MemberAccount("M101", "Ramesh Kumar")
    # Fresh unrecovered advance: 3,000.00 (OPEN)
    m1.add_advance(AdvanceEntry(1, "M101", date(2026, 11, 1), 3000.00, recovered=0.00, status="OPEN"))

    m2 = MemberAccount("M102", "Suresh Patel")
    # Partially recovered advance: 5,000.00 with 2,000.00 recovered (OPEN) -> outstanding 3,000.00
    m2.add_advance(AdvanceEntry(2, "M102", date(2026, 11, 2), 5000.00, recovered=2000.00, status="OPEN"))
    # Fully recovered advance: 4,000.00 with 4,000.00 recovered (CLEARED) -> must NOT be counted!
    m2.add_advance(AdvanceEntry(3, "M102", date(2026, 11, 3), 4000.00, recovered=4000.00, status="CLEARED"))

    overview = CenterFinancialOverviewCalculator.calculate_overview([m1, m2])

    # Expected open advances: 3000.00 + (5000.00 - 2000.00) = 6000.00
    assert overview["open_advances"] == 6000.00
    assert overview["recovered_advances"] == 6000.00  # 2000 + 4000


def test_kpi_total_payable_mathematical_formula():
    """
    R1.1 / F1: Proves Total Payable strictly equals sum(Milk Credits - Feed Deductions - Recovered Advances).
    Ensures unrecovered OPEN advances do not reduce center payable until settlement recovery occurs.
    """
    m1 = MemberAccount("M101", "Farmer 1")
    m1.add_milk(MilkEntry(1, "M101", date(2026, 11, 2), "Morning", 100.0, 45.0, 4500.00))
    m1.add_feed(FeedEntry(1, "M101", date(2026, 11, 3), "Feed", 1.0, 800.00))
    # Open advance of 1,000 with 500 recovered
    m1.add_advance(AdvanceEntry(1, "M101", date(2026, 11, 1), 1000.00, recovered=500.00, status="OPEN"))

    m2 = MemberAccount("M102", "Farmer 2")
    m2.add_milk(MilkEntry(2, "M102", date(2026, 11, 4), "Evening", 150.0, 44.0, 6600.00))
    m2.add_feed(FeedEntry(2, "M102", date(2026, 11, 5), "Feed", 2.0, 1600.00))
    # Cleared advance of 1,500
    m2.add_advance(AdvanceEntry(2, "M102", date(2026, 11, 1), 1500.00, recovered=1500.00, status="CLEARED"))

    overview = CenterFinancialOverviewCalculator.calculate_overview([m1, m2])

    milk = 4500.00 + 6600.00  # 11100.00
    feed = 800.00 + 1600.00   # 2400.00
    rec_adv = 500.00 + 1500.00  # 2000.00
    expected_payable = milk - feed - rec_adv  # 11100 - 2400 - 2000 = 6700.00

    assert overview["milk_credits"] == milk
    assert overview["feed_deductions"] == feed
    assert overview["recovered_advances"] == rec_adv
    assert overview["total_payable"] == expected_payable
    assert overview["total_payable"] == 6700.00


def test_kpi_paid_ratio_display_and_counts():
    """
    R1.1 / F1: Verifies Paid / Not Paid ratio reflects settled members vs positive dues members.
    Example: 12 / 18 Paid means 12 settled members and 18 members with pending positive dues.
    """
    members = []
    # 12 members who delivered milk and were settled with a recorded payout
    for i in range(1, 13):
        m = MemberAccount(f"M_PAID_{i}", f"Settled Member {i}")
        m.add_milk(MilkEntry(i, f"M_PAID_{i}", date(2026, 11, 2), "Morning", 50.0, 40.0, 2000.00))
        m.payouts.append({"reference_no": f"PAY-20261105-{i:04d}", "amount": 2000.00})
        # Simulate payment status on milk entries
        m.milk_entries[0].payment_status = "Paid"
        members.append(m)

    # 18 members with positive closing balance dues and no payout
    for i in range(1, 19):
        m = MemberAccount(f"M_UNPAID_{i}", f"Pending Member {i}")
        m.add_milk(MilkEntry(100 + i, f"M_UNPAID_{i}", date(2026, 11, 2), "Morning", 30.0, 40.0, 1200.00))
        members.append(m)

    overview = CenterFinancialOverviewCalculator.calculate_overview(members)

    assert overview["paid_members_count"] == 12
    assert overview["unpaid_members_count"] == 18
    assert overview["total_members_count"] == 30
    assert overview["paid_ratio_display"] == "12 / 18 Paid"


# ==============================================================================
# TIER 2: BOUNDARY & CORNER CASES (EMPTY CYCLE, ZERO DUES, INDEBTED, HIGH SCALE)
# ==============================================================================

def test_kpi_boundary_empty_cycle():
    """R1.1 / F1: Edge Case - Center with zero members or zero entries in billing cycle."""
    overview = CenterFinancialOverviewCalculator.calculate_overview([])

    assert overview["milk_credits"] == 0.00
    assert overview["feed_deductions"] == 0.00
    assert overview["open_advances"] == 0.00
    assert overview["recovered_advances"] == 0.00
    assert overview["total_payable"] == 0.00
    assert overview["paid_members_count"] == 0
    assert overview["unpaid_members_count"] == 0
    assert overview["total_members_count"] == 0
    assert overview["paid_ratio_display"] == "0 / 0 Paid"


def test_kpi_boundary_single_member_zero_dues_no_milk():
    """R1.1 / F1: Corner Case - Member registered but supplied zero milk, zero feed, zero advances."""
    m = MemberAccount("M101", "Inactive Farmer", opening_balance=0.00)
    overview = CenterFinancialOverviewCalculator.calculate_overview([m])

    # Inactive member has 'No dues', thus NOT counted in unpaid dues ratio
    assert overview["milk_credits"] == 0.00
    assert overview["total_payable"] == 0.00
    assert overview["paid_members_count"] == 0
    assert overview["unpaid_members_count"] == 0
    assert overview["paid_ratio_display"] == "0 / 0 Paid"


def test_kpi_boundary_single_member_indebted_overdrawn():
    """
    R1.1 / F1: Corner Case - Member's deductions exceed milk earnings (debt balance).
    Feed deduction = ₹3,000, Milk credits = ₹1,000 -> Closing balance = -₹2,000.
    Center-wide payable for this member must be 0 (cannot owe negative to farmer).
    """
    m = MemberAccount("M101", "Indebted Farmer")
    m.add_milk(MilkEntry(1, "M101", date(2026, 11, 2), "Morning", 25.0, 40.0, 1000.00))
    m.add_feed(FeedEntry(1, "M101", date(2026, 11, 3), "Feed", 3.0, 3000.00))

    overview = CenterFinancialOverviewCalculator.calculate_overview([m])

    assert overview["milk_credits"] == 1000.00
    assert overview["feed_deductions"] == 3000.00
    assert overview["total_payable"] == 0.00  # Non-negative floor
    assert overview["unpaid_members_count"] == 0  # Does not have positive dues owed by center


def test_kpi_boundary_date_filtering_exact_limits():
    """
    R1.1 / F1: Boundary Case - Transactions exactly on start_date, end_date, and out-of-bounds.
    """
    cycle_start = date(2026, 11, 1)
    cycle_end = date(2026, 11, 15)

    m = MemberAccount("M101", "Boundary Farmer")
    # Day before cycle: must NOT be counted
    m.add_milk(MilkEntry(1, "M101", date(2026, 10, 31), "Morning", 10.0, 40.0, 400.00))
    # Exact start date: MUST be counted
    m.add_milk(MilkEntry(2, "M101", cycle_start, "Morning", 10.0, 40.0, 400.00))
    # Exact end date: MUST be counted
    m.add_milk(MilkEntry(3, "M101", cycle_end, "Evening", 10.0, 40.0, 400.00))
    # Day after cycle: must NOT be counted
    m.add_milk(MilkEntry(4, "M101", date(2026, 11, 16), "Morning", 10.0, 40.0, 400.00))

    overview = CenterFinancialOverviewCalculator.calculate_overview([m], cycle_start, cycle_end)

    # Only entries 2 and 3: 400 + 400 = 800.00
    assert overview["milk_credits"] == 800.00
    assert overview["total_payable"] == 800.00


def test_kpi_boundary_high_volume_stress_100_members():
    """
    R1.1 / F1: Stress Test - 100 members with decimal fractions verifying no float drift.
    Total payable must strictly equal sum(milk) - sum(feed) - sum(recovered_advances).
    """
    members = []
    expected_milk = Decimal("0.00")
    expected_feed = Decimal("0.00")
    expected_rec_adv = Decimal("0.00")
    expected_open_adv = Decimal("0.00")

    for i in range(1, 101):
        m = MemberAccount(f"VOL_{i}", f"Farmer Volume {i}")
        # Milk
        qty = Decimal(f"{10 + (i % 25)}.33")
        rate = Decimal(f"{40 + (i % 5)}.67")
        milk_amt = to_decimal(qty * rate)
        m.add_milk(MilkEntry(i, f"VOL_{i}", date(2026, 11, 5), "Morning", qty, rate, milk_amt))
        expected_milk += milk_amt

        # Feed
        feed_amt = to_decimal(Decimal(f"{(i * 13) % 150}.50"))
        if feed_amt > 0:
            m.add_feed(FeedEntry(i, f"VOL_{i}", date(2026, 11, 6), "Feed", 1, feed_amt))
            expected_feed += feed_amt

        # Advance: every 3rd member has open advance
        if i % 3 == 0:
            adv_amt = to_decimal(Decimal("500.00"))
            rec_amt = to_decimal(Decimal("125.00"))
            m.add_advance(AdvanceEntry(i, f"VOL_{i}", date(2026, 11, 1), adv_amt, rec_amt, "OPEN"))
            expected_open_adv += (adv_amt - rec_amt)
            expected_rec_adv += rec_amt

        members.append(m)

    overview = CenterFinancialOverviewCalculator.calculate_overview(members)

    expected_total_payable = expected_milk - expected_feed - expected_rec_adv

    assert to_decimal(overview["milk_credits"]) == expected_milk
    assert to_decimal(overview["feed_deductions"]) == expected_feed
    assert to_decimal(overview["open_advances"]) == expected_open_adv
    assert to_decimal(overview["recovered_advances"]) == expected_rec_adv
    assert to_decimal(overview["total_payable"]) == expected_total_payable
    assert overview["total_members_count"] == 100
