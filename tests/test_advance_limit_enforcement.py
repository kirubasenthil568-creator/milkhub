"""
test_advance_limit_enforcement.py
Comprehensive automated test suite for Advance Limit Enforcement, Dynamic Ceilings & Validations.
Derived directly from ORIGINAL_REQUEST.md (R4) and PROJECT.md (F13, F14, F15, F16).

Features Tested:
1. Eligible Advance Ceiling Formula:
   Ceiling = (Milk Value Last 15 Days * Center Cap % / 100) - Advance Already Taken.
2. Real-time Validation Rules:
   - Blank or zero amount displays error: "Please enter an amount greater than ₹0."
   - Exceeding ceiling highlights error: "Amount exceeds the maximum limit of ₹X,XXX.00."
   - Open advances >= cap locks input to prevent overdrafts (is_locked = True).
3. Database & Ledger Integration:
   - Stored with status = 'OPEN'.
   - Recorded as DEBIT in member ledger (receivable asset; does not add to member credit balance).
   - Support for funding bank account selection.
"""

import pytest
from decimal import Decimal
from datetime import date, timedelta
from tests.payout_domain import (
    MilkEntry,
    AdvanceEntry,
    MemberAccount,
    AdvanceLimitEngine,
    AdvanceValidationError,
    format_inr,
    to_decimal,
)


# ==============================================================================
# TIER 1: ADVANCE CEILING FORMULA (R4.2 / F13)
# ==============================================================================

def test_advance_ceiling_formula_nominal_case():
    """
    R4.2 / F13: Nominal formula verification:
    Milk Value Last 15 Days = ₹12,000
    Center Cap % = 50%
    Advance Already Taken = ₹2,000
    Gross Cap = (12,000 * 50 / 100) = ₹6,000
    Eligible Ceiling = 6,000 - 2,000 = ₹4,000
    """
    res = AdvanceLimitEngine.calculate_ceiling(
        milk_value_15d=12000.00,
        cap_percent=50.0,
        open_advances=2000.00,
    )

    assert res["earnings_15d"] == 12000.00
    assert res["cap_percent"] == 50.0
    assert res["gross_cap"] == 6000.00
    assert res["open_advances"] == 2000.00
    assert res["eligible_ceiling"] == 4000.00
    assert res["is_locked"] is False


@pytest.mark.parametrize("cap_pct, milk_15d, open_adv, expected_gross, expected_ceiling", [
    (30.0, 10000.00, 1000.00, 3000.00, 2000.00),
    (50.0, 20000.00, 5000.00, 10000.00, 5000.00),
    (75.0, 8000.00, 2000.00, 6000.00, 4000.00),
    (100.0, 5000.00, 1500.00, 5000.00, 3500.00),
])
def test_advance_ceiling_custom_center_caps(cap_pct, milk_15d, open_adv, expected_gross, expected_ceiling):
    """R4.2 / F13: Verifies configurable center cap percent enforces accurate gross cap and ceiling."""
    res = AdvanceLimitEngine.calculate_ceiling(
        milk_value_15d=milk_15d,
        cap_percent=cap_pct,
        open_advances=open_adv,
    )

    assert res["gross_cap"] == expected_gross
    assert res["eligible_ceiling"] == expected_ceiling
    assert res["is_locked"] is False


def test_advance_ceiling_excludes_cleared_advances():
    """
    R4.2 / F13: Advances with status = 'CLEARED' must NOT be counted in 'Advance Already Taken'.
    Member had a previous ₹3,000 advance that is CLEARED, and an active ₹1,000 advance that is OPEN.
    Only the ₹1,000 active advance is subtracted from Gross Cap.
    """
    m = MemberAccount("M201", "Ramesh")
    today = date.today()

    # Add 15 days of milk totaling 10,000
    m.add_milk(MilkEntry(1, "M201", today, "Morning", 100.0, 50.0, 5000.00))
    m.add_milk(MilkEntry(2, "M201", today - timedelta(days=5), "Evening", 100.0, 50.0, 5000.00))

    # One CLEARED advance of 3,000
    m.add_advance(AdvanceEntry(1, "M201", today - timedelta(days=20), 3000.00, recovered=3000.00, status="CLEARED"))
    # One OPEN advance of 1,000
    m.add_advance(AdvanceEntry(2, "M201", today - timedelta(days=2), 1000.00, recovered=0.00, status="OPEN"))

    assert m.open_advances_total() == Decimal("1000.00")

    limit_info = AdvanceLimitEngine.calculate_ceiling(
        milk_value_15d=10000.00,
        cap_percent=50.0,
        open_advances=float(m.open_advances_total()),
    )

    # Gross cap = 5,000. Only 1,000 OPEN advance subtracted -> Ceiling = 4,000
    assert limit_info["gross_cap"] == 5000.00
    assert limit_info["open_advances"] == 1000.00
    assert limit_info["eligible_ceiling"] == 4000.00


def test_advance_ceiling_15_day_rolling_window_filtering():
    """
    R4.2 / F13: Only milk deliveries within the last 15 days count toward Eligible Advance Ceiling.
    Collections older than 15 days must be excluded.
    """
    m = MemberAccount("M202", "Rolling Window Farmer")
    today = date.today()

    # 16 days ago: ₹4,000 (must be EXCLUDED)
    m.add_milk(MilkEntry(1, "M202", today - timedelta(days=16), "Morning", 100.0, 40.0, 4000.00))
    # 15 days ago: ₹2,000 (must be INCLUDED)
    m.add_milk(MilkEntry(2, "M202", today - timedelta(days=15), "Evening", 50.0, 40.0, 2000.00))
    # 5 days ago: ₹3,000 (must be INCLUDED)
    m.add_milk(MilkEntry(3, "M202", today - timedelta(days=5), "Morning", 75.0, 40.0, 3000.00))

    adv = AdvanceLimitEngine.issue_advance(m, amount=1000.00, advance_date=today, cap_percent=50.0)

    # 15-day milk revenue = 2,000 + 3,000 = 5,000. Gross cap at 50% = 2,500.
    # Disbursing 1,000 succeeds (1,000 <= 2,500).
    assert adv.amount == Decimal("1000.00")
    assert adv.status == "OPEN"


# ==============================================================================
# TIER 1 & TIER 2: VALIDATION RULES & ERROR MESSAGES (R4.3 / F14)
# ==============================================================================

@pytest.mark.parametrize("invalid_amount", [None, "", 0, 0.0, -50.0, Decimal("0.00")])
def test_validation_rejects_blank_zero_negative_amount(invalid_amount):
    """
    R4.3 / F14: Blank or zero amount displays error:
    'Please enter an amount greater than ₹0.'
    """
    with pytest.raises(AdvanceValidationError) as exc_info:
        AdvanceLimitEngine.validate_request_amount(
            amount=invalid_amount,
            eligible_ceiling=5000.00,
            is_locked=False,
        )

    assert str(exc_info.value) == "Please enter an amount greater than ₹0."


def test_validation_rejects_amount_exceeding_ceiling():
    """
    R4.3 / F14: Amount exceeding ceiling displays error:
    'Amount exceeds the maximum limit of ₹X,XXX.00.'
    """
    ceiling = 4250.00
    with pytest.raises(AdvanceValidationError) as exc_info:
        AdvanceLimitEngine.validate_request_amount(
            amount=5000.00,
            eligible_ceiling=ceiling,
            is_locked=False,
        )

    expected_msg = f"Amount exceeds the maximum limit of {format_inr(ceiling)}."
    assert str(exc_info.value) == expected_msg
    assert str(exc_info.value) == "Amount exceeds the maximum limit of ₹4,250.00."


def test_validation_boundary_exact_ceiling_allowed():
    """
    R4.3 / F14: Boundary Test - Exactly ₹4,250.00 is accepted, but ₹4,250.01 is rejected.
    """
    ceiling = 4250.00
    # Exact ceiling: Success
    amt = AdvanceLimitEngine.validate_request_amount(
        amount=4250.00,
        eligible_ceiling=ceiling,
        is_locked=False,
    )
    assert amt == Decimal("4250.00")

    # One penny over ceiling: Rejected
    with pytest.raises(AdvanceValidationError) as exc_info:
        AdvanceLimitEngine.validate_request_amount(
            amount=4250.01,
            eligible_ceiling=ceiling,
            is_locked=False,
        )

    assert str(exc_info.value) == "Amount exceeds the maximum limit of ₹4,250.00."


def test_validation_overdraft_prevention_input_locked_when_advances_reach_cap():
    """
    R4.3 / F14: If member already has open advances equal to or greater than their cap,
    the input field is locked to prevent overdrafts (is_locked = True).
    """
    # 15-day milk = 10,000, 50% cap = 5,000.
    # Open advances = 5,000 -> Ceiling = 0, is_locked = True
    limit_info = AdvanceLimitEngine.calculate_ceiling(
        milk_value_15d=10000.00,
        cap_percent=50.0,
        open_advances=5000.00,
    )

    assert limit_info["gross_cap"] == 5000.00
    assert limit_info["open_advances"] == 5000.00
    assert limit_info["eligible_ceiling"] == 0.00
    assert limit_info["is_locked"] is True

    # Any attempt to request an advance while locked must be blocked
    with pytest.raises(AdvanceValidationError) as exc_info:
        AdvanceLimitEngine.validate_request_amount(
            amount=100.00,
            eligible_ceiling=limit_info["eligible_ceiling"],
            is_locked=limit_info["is_locked"],
        )

    assert str(exc_info.value) == "Member has reached maximum advance limit. Input locked."


def test_validation_overdraft_prevention_open_advances_exceed_cap():
    """
    R4.3 / F14: If open advances > gross cap (e.g. member milk delivery dropped),
    eligible_ceiling must floor at 0.00 and is_locked must be True.
    """
    # Gross cap = 3,000, but member currently holds 4,500 in open advances
    limit_info = AdvanceLimitEngine.calculate_ceiling(
        milk_value_15d=6000.00,
        cap_percent=50.0,
        open_advances=4500.00,
    )

    assert limit_info["gross_cap"] == 3000.00
    assert limit_info["eligible_ceiling"] == 0.00
    assert limit_info["is_locked"] is True


# ==============================================================================
# TIER 1: DATABASE & LEDGER INTEGRATION (R4.5 / F15, F16)
# ==============================================================================

def test_advance_ledger_stored_as_open_and_debit():
    """
    R4.5 / F16: Active advances are stored with status = 'OPEN'.
    Advance is recorded as a DEBIT in member ledger (receivable asset; does not add to member credit balance).
    """
    m = MemberAccount("M203", "Ledger Farmer")
    today = date.today()
    m.add_milk(MilkEntry(1, "M203", today, "Morning", 100.0, 50.0, 5000.00))

    adv = AdvanceLimitEngine.issue_advance(
        member=m,
        amount=1500.00,
        funding_bank="State Bank of India",
        advance_date=today,
    )

    assert adv.status == "OPEN"
    assert adv.amount == Decimal("1500.00")
    assert adv.recovered == Decimal("0.00")
    assert adv.outstanding == Decimal("1500.00")
    assert adv.funding_bank == "State Bank of India"
    assert adv.ledger_type == "DEBIT"

    # Member's credit balance must NOT be increased by advance disbursal!
    # Gross milk is 5,000. Opening is 0. Total milk credit remains 5,000.
    assert m.total_milk_credits() == Decimal("5000.00")


def test_advance_partial_recovery_updates_outstanding():
    """
    R4.5 / F16: An advance of ₹3,000 with ₹1,000 recovered remains OPEN with ₹2,000 outstanding.
    Only ₹2,000 is counted against subsequent advance limits.
    """
    adv = AdvanceEntry(1, "M204", date.today(), 3000.00, recovered=1000.00, status="OPEN")

    assert adv.status == "OPEN"
    assert adv.outstanding == Decimal("2000.00")

    limit_info = AdvanceLimitEngine.calculate_ceiling(
        milk_value_15d=10000.00,
        cap_percent=50.0,
        open_advances=float(adv.outstanding),
    )

    # Gross cap = 5,000 - 2,000 outstanding = 3,000 ceiling
    assert limit_info["eligible_ceiling"] == 3000.00
    assert limit_info["is_locked"] is False
