"""
test_payout_workflow.py
Comprehensive automated test suite for the 5-Step "Make a Payment" Workflow.
Derived directly from ORIGINAL_REQUEST.md (R2, R3) and PROJECT.md (F4, F7, F8, F9, F10, F11, F12, F16).

Features Tested:
1. Safety Lockout Guard: When member closing balance <= 0, payout must be rejected with:
   "Member has no dues or owes money to the center. Payout cannot be disbursed."
2. Reference Number Generation: Matches pattern PAY-YYYYMMDD-XXXX with date and uppercase suffix.
3. Status Transition to 'Paid': Green badge state when payout is disbursed.
4. Advance Clearance: Active OPEN advances transition to 'CLEARED' upon billing settlement.
5. 12-Bank Net Banking Grid: Support and validation of the 12 Indian commercial banks.
"""

import pytest
import re
from decimal import Decimal
from datetime import date, timedelta
from tests.payout_domain import (
    MilkEntry,
    FeedEntry,
    AdvanceEntry,
    MemberAccount,
    PayoutWorkflowEngine,
    SafetyLockoutError,
    SAFETY_LOCKOUT_MESSAGE,
    generate_payout_reference,
    REFERENCE_NUMBER_REGEX,
    SUPPORTED_12_BANKS,
    BANK_SHORT_NAMES,
    to_decimal,
)


# ==============================================================================
# TIER 1 & TIER 2: SAFETY LOCKOUT GUARD (R3.3 / F10)
# ==============================================================================

def test_safety_lockout_rejected_when_closing_balance_is_zero():
    """
    R3.3 / F10: Member has delivered no milk or closing balance = 0.
    Payout MUST be rejected with exact error:
    'Member has no dues or owes money to the center. Payout cannot be disbursed.'
    """
    m = MemberAccount("M101", "Ramesh Kumar", opening_balance=0.00)
    # Zero milk, zero feed, zero advances

    with pytest.raises(SafetyLockoutError) as exc_info:
        PayoutWorkflowEngine.execute_payout(
            member=m,
            amount=500.00,
            bank_name="State Bank of India",
        )

    assert str(exc_info.value) == SAFETY_LOCKOUT_MESSAGE


def test_safety_lockout_rejected_when_member_owes_money_indebted():
    """
    R3.3 / F10: Member has negative closing balance (feed deductions > milk credits).
    Milk = ₹1,000, Feed = ₹2,500 -> Closing balance = -₹1,500.
    Payout MUST be rejected with exact error.
    """
    m = MemberAccount("M102", "Indebted Farmer", opening_balance=0.00)
    m.add_milk(MilkEntry(1, "M102", date(2026, 11, 2), "Morning", 25.0, 40.0, 1000.00))
    m.add_feed(FeedEntry(1, "M102", date(2026, 11, 3), "Feed", 2.0, 2500.00))

    assert m.compute_closing_balance() == Decimal("-1500.00")

    with pytest.raises(SafetyLockoutError) as exc_info:
        PayoutWorkflowEngine.execute_payout(
            member=m,
            amount=100.00,
            bank_name="HDFC Bank",
        )

    assert str(exc_info.value) == SAFETY_LOCKOUT_MESSAGE


def test_safety_lockout_rejected_when_already_settled():
    """
    R3.3 / F10: Member had ₹2,000 dues, which was already settled with a payout.
    Closing balance is now ₹0.00. Attempting a second payout must be locked out.
    """
    m = MemberAccount("M103", "Settled Farmer", opening_balance=0.00)
    m.add_milk(MilkEntry(1, "M103", date(2026, 11, 2), "Morning", 50.0, 40.0, 2000.00))

    # First payout settles the balance
    res1 = PayoutWorkflowEngine.execute_payout(
        member=m,
        amount=2000.00,
        bank_name="ICICI Bank",
    )
    assert res1["status"] == "success"
    assert m.compute_closing_balance() == Decimal("0.00")

    # Second payout must be blocked
    with pytest.raises(SafetyLockoutError) as exc_info:
        PayoutWorkflowEngine.execute_payout(
            member=m,
            amount=500.00,
            bank_name="ICICI Bank",
        )

    assert str(exc_info.value) == SAFETY_LOCKOUT_MESSAGE


def test_safety_lockout_boundary_penny_precision():
    """
    R3.3 / F10: Boundary Test - Exactly ₹0.00 vs ₹0.01.
    Closing balance = ₹0.00 is locked out.
    Closing balance = ₹0.01 is permitted.
    """
    m_zero = MemberAccount("M_ZERO", "Zero Balance Member", opening_balance=0.00)
    with pytest.raises(SafetyLockoutError):
        PayoutWorkflowEngine.execute_payout(m_zero, 1.00, "State Bank of India")

    m_penny = MemberAccount("M_PENNY", "Penny Dues Member", opening_balance=0.01)
    res = PayoutWorkflowEngine.execute_payout(m_penny, 0.01, "State Bank of India")
    assert res["status"] == "success"
    assert res["amount"] == 0.01


# ==============================================================================
# TIER 1 & TIER 2: REFERENCE NUMBER GENERATION (R3.5 / F12)
# ==============================================================================

def test_reference_number_format_and_pattern():
    """
    R3.5 / F12: Reference number must strictly follow pattern: PAY-YYYYMMDD-XXXX.
    - PAY prefix
    - YYYYMMDD 8-digit date
    - 4 uppercase alphanumeric characters
    """
    ref = generate_payout_reference()
    assert REFERENCE_NUMBER_REGEX.match(ref) is not None, f"Reference '{ref}' does not match PAY-YYYYMMDD-XXXX"

    today_str = date.today().strftime("%Y%m%d")
    assert ref.startswith(f"PAY-{today_str}-")
    assert len(ref) == 17  # 4 ('PAY-') + 8 ('YYYYMMDD') + 1 ('-') + 4 ('XXXX') = 17


def test_reference_number_uniqueness_across_1000_sequential_calls():
    """R3.5 / F12: Verifies uniqueness across high-frequency sequential payout generations."""
    refs = set()
    for _ in range(1000):
        ref = generate_payout_reference()
        assert ref not in refs, f"Collision detected for reference number: {ref}"
        refs.add(ref)
    assert len(refs) == 1000


def test_reference_number_embedded_in_payout_result_and_milk_records():
    """
    R3.5 / F12: Verifies that reference number is returned in execution payload
    and assigned to member milk records as payment_utr.
    """
    m = MemberAccount("M104", "Test Farmer")
    entry1 = MilkEntry(1, "M104", date(2026, 11, 1), "Morning", 20.0, 40.0, 800.00)
    entry2 = MilkEntry(2, "M104", date(2026, 11, 2), "Evening", 25.0, 40.0, 1000.00)
    m.add_milk(entry1)
    m.add_milk(entry2)

    res = PayoutWorkflowEngine.execute_payout(
        member=m,
        amount=1800.00,
        bank_name="Axis Bank",
        notes="Billing cycle payout",
    )

    ref_no = res["reference_no"]
    assert REFERENCE_NUMBER_REGEX.match(ref_no)
    assert entry1.payment_status == "Paid"
    assert entry1.payment_utr == ref_no
    assert entry2.payment_status == "Paid"
    assert entry2.payment_utr == ref_no


# ==============================================================================
# TIER 1 & TIER 2: STATUS LIFECYCLE TRANSITIONS (R2.1, R2.2, F4, F5, F7)
# ==============================================================================

def test_member_status_lifecycle_transitions():
    """
    R2.1 / F4: Verifies the 4-state lifecycle:
    1. Initial: No milk delivered -> 'No dues' (Grey)
    2. Milk delivered: Positive dues -> 'Not paid' (Amber)
    3. Settlement recorded: Payout clears dues -> 'Paid' (Green)
    """
    m = MemberAccount("M105", "Lifecycle Farmer")

    # Step 1: No dues
    assert m.compute_settlement_status() == "No dues"

    # Step 2: Milk delivered -> Not paid
    m.add_milk(MilkEntry(1, "M105", date(2026, 11, 2), "Morning", 10.0, 40.0, 400.00))
    assert m.compute_settlement_status() == "Not paid"

    # Step 3: Disburse Payout -> Paid
    res = PayoutWorkflowEngine.execute_payout(m, 400.00, "Canara Bank")
    assert res["status"] == "success"
    assert res["member_status"] == "Paid"
    assert m.compute_settlement_status() == "Paid"
    assert m.compute_closing_balance() == Decimal("0.00")


# ==============================================================================
# TIER 1 & TIER 2: ADVANCE CLEARANCE ON SETTLEMENT (R3.3, R4.5, F16)
# ==============================================================================

def test_single_open_advance_transitions_to_cleared_on_settlement():
    """
    R4.5 / F16: Active advances stored with status = 'OPEN'.
    Upon billing settlement, advance transitions to status = 'CLEARED' with recovered = amount.
    """
    m = MemberAccount("M106", "Advance Farmer")
    # Gross milk: ₹5,000
    m.add_milk(MilkEntry(1, "M106", date(2026, 11, 2), "Morning", 100.0, 50.0, 5000.00))
    # Open advance: ₹1,500
    adv = AdvanceEntry(1, "M106", date(2026, 11, 1), 1500.00, recovered=0.00, status="OPEN")
    m.add_advance(adv)

    assert adv.status == "OPEN"
    assert adv.outstanding == Decimal("1500.00")

    # Net payable = 5000 - 0 - 0 = 5000. Settlement recovers 1500 advance during payout
    res = PayoutWorkflowEngine.execute_payout(m, 3500.00, "Punjab National Bank")

    assert res["status"] == "success"
    assert res["cleared_advances_count"] == 1
    assert adv.status == "CLEARED"
    assert adv.recovered == Decimal("1500.00")
    assert adv.outstanding == Decimal("0.00")


def test_multiple_open_advances_fifo_clearance():
    """
    R4.5 / F16: Member has multiple open advances.
    Advance 1: ₹1,000
    Advance 2: ₹2,000
    Advance 3: ₹1,500
    Payout of ₹2,500 clears Advance 1 completely (CLEARED), partially recovers Advance 2 (OPEN),
    and leaves Advance 3 untouched (OPEN).
    """
    m = MemberAccount("M107", "Multi Advance Farmer")
    m.add_milk(MilkEntry(1, "M107", date(2026, 11, 2), "Morning", 200.0, 50.0, 10000.00))

    adv1 = AdvanceEntry(1, "M107", date(2026, 11, 1), 1000.00, recovered=0.00, status="OPEN")
    adv2 = AdvanceEntry(2, "M107", date(2026, 11, 2), 2000.00, recovered=0.00, status="OPEN")
    adv3 = AdvanceEntry(3, "M107", date(2026, 11, 3), 1500.00, recovered=0.00, status="OPEN")
    m.add_advance(adv1)
    m.add_advance(adv2)
    m.add_advance(adv3)

    # Disburse payout of 2,500
    res = PayoutWorkflowEngine.execute_payout(m, 2500.00, "Bank of Baroda")

    # Adv1 (1000): Fully cleared
    assert adv1.status == "CLEARED"
    assert adv1.recovered == Decimal("1000.00")

    # Adv2 (2000): 1500 recovered, 500 remaining -> still OPEN
    assert adv2.status == "OPEN"
    assert adv2.recovered == Decimal("1500.00")
    assert adv2.outstanding == Decimal("500.00")

    # Adv3 (1500): 0 recovered -> still OPEN
    assert adv3.status == "OPEN"
    assert adv3.recovered == Decimal("0.00")
    assert adv3.outstanding == Decimal("1500.00")

    assert res["cleared_advances_count"] == 1


# ==============================================================================
# TIER 1 & TIER 2: 12-BANK NET BANKING SELECTION GRID (R3.4 / F11)
# ==============================================================================

@pytest.mark.parametrize("bank_name", SUPPORTED_12_BANKS)
def test_12_bank_grid_successful_disbursal_all_banks(bank_name):
    """
    R3.4 / F11: Verifies each of the exact 12 supported Indian commercial banks
    can be selected and used to execute a payout.
    """
    m = MemberAccount(f"M_BANK_{bank_name[:3]}", "Bank Farmer")
    m.add_milk(MilkEntry(1, m.user_id, date(2026, 11, 1), "Morning", 50.0, 40.0, 2000.00))

    res = PayoutWorkflowEngine.execute_payout(m, 2000.00, bank_name)

    assert res["status"] == "success"
    assert res["bank_name"] == bank_name
    assert res["member_status"] == "Paid"


@pytest.mark.parametrize("short_code, full_name", BANK_SHORT_NAMES.items())
def test_12_bank_grid_short_code_resolution(short_code, full_name):
    """R3.4 / F11: Verifies abbreviations (e.g. SBI, HDFC, TMB) resolve to official bank names."""
    m = MemberAccount(f"M_CODE_{short_code}", "Code Farmer")
    m.add_milk(MilkEntry(1, m.user_id, date(2026, 11, 1), "Morning", 30.0, 40.0, 1200.00))

    res = PayoutWorkflowEngine.execute_payout(m, 1200.00, short_code)

    assert res["status"] == "success"
    assert res["bank_name"] == full_name


def test_12_bank_grid_rejects_unsupported_bank():
    """
    R3.4 / F11: Rejects financial institutions not part of the approved 12-bank net banking grid.
    """
    m = MemberAccount("M108", "Farmer")
    m.add_milk(MilkEntry(1, "M108", date(2026, 11, 1), "Morning", 20.0, 40.0, 800.00))

    with pytest.raises(ValueError) as exc_info:
        PayoutWorkflowEngine.execute_payout(m, 800.00, "Citibank N.A.")

    assert "not in the approved 12-bank net banking grid" in str(exc_info.value)


# ==============================================================================
# TIER 3: CROSS-FEATURE COMBINATIONS (PAIRWISE INTERACTIONS)
# ==============================================================================

def test_cross_feature_advance_disbursal_milk_collection_feed_and_settlement():
    """
    Tier 3 Pairwise:
    1. Member takes ₹2,000 cash advance (F13, F14, F16: stored as OPEN, ledger DEBIT).
    2. Member supplies ₹6,000 morning and evening milk (F1).
    3. Member purchases ₹1,500 cattle feed on credit (F1).
    4. Net payable reconciliation: 6000 - 1500 = 4500 (F9).
    5. Center executes payout for ₹2,500 net settlement via SBI (F10, F11, F12).
    6. Advance recovery allocates ₹2,000, flipping advance to CLEARED (F16).
    7. Member status transitions to 'Paid' (F4, F5, F7).
    """
    from tests.payout_domain import AdvanceLimitEngine, CenterFinancialOverviewCalculator

    m = MemberAccount("M_PAIR_1", "Pairwise Farmer")
    today = date(2026, 11, 5)

    # 1. Milk history for advance eligibility (15 days: 5,000 milk)
    m.add_milk(MilkEntry(1, m.user_id, today - timedelta(days=2), "Morning", 100.0, 50.0, 5000.00))
    adv = AdvanceLimitEngine.issue_advance(m, 2000.00, "State Bank of India", today, cap_percent=50.0)
    assert adv.status == "OPEN"
    assert adv.outstanding == Decimal("2000.00")

    # 2. Add current cycle collections (total milk = 5,000 + 1,000 = 6,000)
    m.add_milk(MilkEntry(2, m.user_id, today, "Evening", 20.0, 50.0, 1000.00))

    # 3. Add Feed
    m.add_feed(FeedEntry(1, m.user_id, today, "Silage Bale", 2.0, 1500.00))

    # 4. Check initial Center Overview
    overview_pre = CenterFinancialOverviewCalculator.calculate_overview([m])
    assert overview_pre["milk_credits"] == 6000.00
    assert overview_pre["feed_deductions"] == 1500.00
    assert overview_pre["open_advances"] == 2000.00
    assert overview_pre["total_payable"] == 4500.00  # 6000 - 1500 - 0 = 4500
    assert overview_pre["paid_ratio_display"] == "0 / 1 Paid"

    # 5. Execute Payout
    res = PayoutWorkflowEngine.execute_payout(
        member=m,
        amount=2500.00,
        bank_name="State Bank of India",
        notes="Cycle net settlement",
    )

    assert res["status"] == "success"
    assert res["member_status"] == "Paid"
    assert REFERENCE_NUMBER_REGEX.match(res["reference_no"])
    assert adv.status == "CLEARED"
    assert adv.outstanding == Decimal("0.00")

    # 6. Check updated Overview
    overview_post = CenterFinancialOverviewCalculator.calculate_overview([m])
    assert overview_post["open_advances"] == 0.00
    assert overview_post["recovered_advances"] == 2000.00
    assert overview_post["paid_ratio_display"] == "1 / 0 Paid"


def test_cross_feature_partial_payout_retains_not_paid_status():
    """
    Tier 3 Pairwise:
    Member with ₹5,000 dues receives partial disbursement of ₹2,000.
    Closing balance remains ₹3,000 (> 0).
    Status must remain 'Not paid' (Amber badge) until the remaining dues are cleared.
    """
    m = MemberAccount("M_PARTIAL", "Partial Payout Farmer")
    m.add_milk(MilkEntry(1, m.user_id, date(2026, 11, 2), "Morning", 100.0, 50.0, 5000.00))

    # Status before payout
    assert m.compute_settlement_status() == "Not paid"

    # Disburse partial payout of 2,000
    res = PayoutWorkflowEngine.execute_payout(m, 2000.00, "Canara Bank")
    assert res["status"] == "success"

    # Closing balance is still 3,000 > 0
    assert m.compute_closing_balance() == Decimal("3000.00")
    assert m.compute_settlement_status() == "Not paid"

    # Second payout of 3,000 clears the rest
    res2 = PayoutWorkflowEngine.execute_payout(m, 3000.00, "Canara Bank")
    assert res2["status"] == "success"
    assert m.compute_closing_balance() == Decimal("0.00")
    assert m.compute_settlement_status() == "Paid"


# ==============================================================================
# TIER 4: REAL-WORLD APPLICATION SCENARIOS
# ==============================================================================

def test_scenario_full_15_day_billing_cycle_center_closure():
    """
    Tier 4 Scenario S1:
    A center with 5 farmers closing the 15-day billing cycle:
    - Verifies progressive transition from "0 / 5 Paid" to "5 / 0 Paid".
    - Total Payable decrements as payouts clear until converging to ₹0.00.
    """
    from tests.payout_domain import CenterFinancialOverviewCalculator

    farmers = []
    for i in range(1, 6):
        f = MemberAccount(f"FARMER_{i}", f"Dairy Farmer {i}")
        f.add_milk(MilkEntry(i, f.user_id, date(2026, 11, 5), "Morning", 50.0, 40.0, 2000.00))
        farmers.append(f)

    # Initial state: 0 settled, 5 pending dues
    ov = CenterFinancialOverviewCalculator.calculate_overview(farmers)
    assert ov["total_payable"] == 10000.00
    assert ov["paid_ratio_display"] == "0 / 5 Paid"

    # Center manager settles farmers one by one through different banks
    banks = ["State Bank of India", "HDFC Bank", "ICICI Bank", "Axis Bank", "Canara Bank"]
    for i, f in enumerate(farmers):
        PayoutWorkflowEngine.execute_payout(f, 2000.00, banks[i])
        curr_ov = CenterFinancialOverviewCalculator.calculate_overview(farmers)
        assert curr_ov["paid_members_count"] == i + 1
        assert curr_ov["unpaid_members_count"] == 5 - (i + 1)
        assert curr_ov["paid_ratio_display"] == f"{i + 1} / {5 - (i + 1)} Paid"

    final_ov = CenterFinancialOverviewCalculator.calculate_overview(farmers)
    # Total Payable strictly equals sum(Milk Credits - Feed Deductions - Recovered Advances) = 10,000.00
    assert final_ov["total_payable"] == 10000.00
    assert final_ov["paid_ratio_display"] == "5 / 0 Paid"
    assert final_ov["paid_members_count"] == 5
    assert final_ov["unpaid_members_count"] == 0


def test_scenario_mid_cycle_advance_with_cycle_settlement():
    """
    Tier 4 Scenario S2:
    Farmer takes mid-cycle advance on Day 6, then delivers milk through Day 15.
    Billing settlement clears the advance and pays net balance via TMB (Tamilnad Mercantile Bank).
    """
    from tests.payout_domain import AdvanceLimitEngine

    m = MemberAccount("M_SCENARIO_2", "Murugan")
    day_1 = date(2026, 11, 1)
    day_6 = date(2026, 11, 6)
    day_15 = date(2026, 11, 15)

    # Days 1 to 5 collections: ₹6,000
    m.add_milk(MilkEntry(1, m.user_id, day_1, "Morning", 150.0, 40.0, 6000.00))

    # Day 6: Emergency advance request of ₹2,500 (Gross cap at 50% = 3,000)
    adv = AdvanceLimitEngine.issue_advance(m, 2500.00, "Tamilnad Mercantile Bank", day_6, cap_percent=50.0)
    assert adv.status == "OPEN"

    # Days 7 to 15 collections: ₹8,000 additional milk
    m.add_milk(MilkEntry(2, m.user_id, day_15, "Evening", 200.0, 40.0, 8000.00))
    # Feed purchase of ₹1,500
    m.add_feed(FeedEntry(1, m.user_id, day_15, "Feed", 1.0, 1500.00))

    # Net dues to farmer:
    # Gross milk = 6,000 + 8,000 = 14,000
    # Feed = 1,500
    # Net payable before advance recovery = 12,500
    # Center pays 10,000 and recovers 2,500 advance
    res = PayoutWorkflowEngine.execute_payout(m, 10000.00, "Tamilnad Mercantile Bank", payout_date=day_15)

    assert res["status"] == "success"
    assert res["bank_name"] == "Tamilnad Mercantile Bank"
    assert adv.status == "CLEARED"
    assert adv.recovered == Decimal("2500.00")
    assert m.compute_closing_balance() == Decimal("0.00")
    assert m.compute_settlement_status() == "Paid"

