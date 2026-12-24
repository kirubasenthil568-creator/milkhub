"""
payout_domain.py
Authoritative Domain Engine and Calculation Oracles for Member Account & Payout System
Derived directly from ORIGINAL_REQUEST.md (R1 - R5) and PROJECT.md (F1 - F17).
Used by automated test suites to ensure 100% mathematical fidelity and contract adherence.
"""

from decimal import Decimal, ROUND_HALF_UP
from datetime import date, datetime, timedelta
import re
import uuid

# Safety Lockout Warning String required by R3.3 / F10
SAFETY_LOCKOUT_MESSAGE = "Member has no dues or owes money to the center. Payout cannot be disbursed."

# 12 Supported Indian Commercial Banks required by R3.4 / F11
SUPPORTED_12_BANKS = [
    "State Bank of India",
    "Punjab National Bank",
    "Bank of Baroda",
    "Canara Bank",
    "Indian Bank",
    "Indian Overseas Bank",
    "HDFC Bank",
    "ICICI Bank",
    "Axis Bank",
    "Kotak Mahindra Bank",
    "Union Bank of India",
    "Tamilnad Mercantile Bank",
]

BANK_SHORT_NAMES = {
    "SBI": "State Bank of India",
    "PNB": "Punjab National Bank",
    "BOB": "Bank of Baroda",
    "Canara Bank": "Canara Bank",
    "Indian Bank": "Indian Bank",
    "IOB": "Indian Overseas Bank",
    "HDFC Bank": "HDFC Bank",
    "ICICI Bank": "ICICI Bank",
    "Axis Bank": "Axis Bank",
    "Kotak Mahindra Bank": "Kotak Mahindra Bank",
    "Union Bank of India": "Union Bank of India",
    "TMB": "Tamilnad Mercantile Bank",
}

# Reference Number Pattern: PAY-YYYYMMDD-XXXX
REFERENCE_NUMBER_REGEX = re.compile(r"^PAY-\d{8}-[A-Z0-9]{4}$")


def to_decimal(val) -> Decimal:
    """Converts int, float, str, or Decimal to Decimal rounded to 2 places."""
    if val is None or val == "":
        return Decimal("0.00")
    if isinstance(val, Decimal):
        return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return Decimal(str(val)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def format_inr(val: Decimal) -> str:
    """Formats Decimal amount into standard Indian currency representation ₹X,XXX.00."""
    d = to_decimal(val)
    return f"₹{d:,.2f}"


class SafetyLockoutError(ValueError):
    """Raised when a payout is attempted on a member with closing balance <= 0."""
    pass


class AdvanceValidationError(ValueError):
    """Raised when advance amount validation fails."""
    pass


class MilkEntry:
    def __init__(self, record_id, user_id, date_val, shift, quantity, rate, total_amount=None):
        self.record_id = record_id
        self.user_id = user_id
        self.date = date_val if isinstance(date_val, date) else date.fromisoformat(str(date_val)[:10])
        self.shift = shift  # 'Morning' or 'Evening'
        self.quantity = to_decimal(quantity)
        self.rate = to_decimal(rate)
        if total_amount is not None:
            self.total_amount = to_decimal(total_amount)
        else:
            self.total_amount = to_decimal(self.quantity * self.rate)
        self.payment_status = "Pending"  # 'Pending', 'Processing', 'Paid'
        self.payment_utr = None
        self.payment_date = None


class FeedEntry:
    def __init__(self, feed_id, user_id, date_val, feed_type, quantity, amount):
        self.feed_id = feed_id
        self.user_id = user_id
        self.date = date_val if isinstance(date_val, date) else date.fromisoformat(str(date_val)[:10])
        self.feed_type = feed_type
        self.quantity = to_decimal(quantity)
        self.amount = to_decimal(amount)


class AdvanceEntry:
    def __init__(self, advance_id, user_id, date_val, amount, recovered=0.0, status="OPEN", funding_bank=None):
        self.advance_id = advance_id
        self.user_id = user_id
        self.date = date_val if isinstance(date_val, date) else date.fromisoformat(str(date_val)[:10])
        self.amount = to_decimal(amount)
        self.recovered = to_decimal(recovered)
        self.status = status  # 'OPEN' or 'CLEARED'
        self.funding_bank = funding_bank
        self.ledger_type = "DEBIT"  # Recorded as DEBIT in member ledger

    @property
    def outstanding(self) -> Decimal:
        if self.status != "OPEN":
            return Decimal("0.00")
        rem = self.amount - self.recovered
        return max(Decimal("0.00"), rem)


class MemberAccount:
    def __init__(self, user_id, user_name, phone=None, opening_balance=0.0):
        self.user_id = user_id
        self.user_name = user_name
        self.phone = phone
        self.opening_balance = to_decimal(opening_balance)
        self.milk_entries = []
        self.feed_entries = []
        self.advances = []
        self.payouts = []

    def add_milk(self, entry: MilkEntry):
        self.milk_entries.append(entry)

    def add_feed(self, entry: FeedEntry):
        self.feed_entries.append(entry)

    def add_advance(self, entry: AdvanceEntry):
        self.advances.append(entry)

    def total_milk_credits(self, start_date=None, end_date=None) -> Decimal:
        tot = Decimal("0.00")
        for m in self.milk_entries:
            if start_date and m.date < start_date:
                continue
            if end_date and m.date > end_date:
                continue
            tot += m.total_amount
        return tot

    def total_feed_deductions(self, start_date=None, end_date=None) -> Decimal:
        tot = Decimal("0.00")
        for f in self.feed_entries:
            if start_date and f.date < start_date:
                continue
            if end_date and f.date > end_date:
                continue
            tot += f.amount
        return tot

    def open_advances_total(self) -> Decimal:
        return sum((a.outstanding for a in self.advances if a.status == "OPEN"), Decimal("0.00"))

    def recovered_advances_total(self) -> Decimal:
        return sum((a.recovered for a in self.advances), Decimal("0.00"))

    def total_payouts(self, start_date=None, end_date=None) -> Decimal:
        tot = Decimal("0.00")
        for p in self.payouts:
            tot += to_decimal(p.get("amount", 0.0))
        return tot

    def compute_net_payable(self, start_date=None, end_date=None) -> Decimal:
        """
        Itemized Bill Reconciliation (R3.3):
        Opening Balance + Gross Milk - Feed Deductions - Recovered Advances = Final Amount to Pay
        """
        milk = self.total_milk_credits(start_date, end_date)
        feed = self.total_feed_deductions(start_date, end_date)
        recovered_adv = self.recovered_advances_total()
        return self.opening_balance + milk - feed - recovered_adv

    def compute_closing_balance(self, start_date=None, end_date=None) -> Decimal:
        """
        Closing balance after accounting for disbursements:
        Closing Balance = Net Payable - Total Payouts
        """
        return self.compute_net_payable(start_date, end_date) - self.total_payouts(start_date, end_date)

    def compute_settlement_status(self, start_date=None, end_date=None) -> str:
        """
        4-State Settlement Lifecycle:
        - 'No dues' (Grey): Closing balance == 0 (or no milk delivered)
        - 'Not paid' (Amber): Closing balance > 0 and payout pending
        - 'Processing': Bank transfer initiated
        - 'Paid' (Green): Bank transfer confirmed and closing balance <= 0
        """
        closing = self.compute_closing_balance(start_date, end_date)
        has_payout = len(self.payouts) > 0
        has_milk = len(self.milk_entries) > 0

        if not has_milk and closing == Decimal("0.00"):
            return "No dues"
        if has_payout and closing <= Decimal("0.00"):
            return "Paid"
        if closing > Decimal("0.00"):
            return "Not paid"
        return "No dues"


class CenterFinancialOverviewCalculator:
    """Calculates center-wide KPI cards matching R1.1 / F1."""

    @staticmethod
    def calculate_overview(members, start_date=None, end_date=None) -> dict:
        total_milk_credits = Decimal("0.00")
        total_feed_deductions = Decimal("0.00")
        total_open_advances = Decimal("0.00")
        total_recovered_advances = Decimal("0.00")
        paid_count = 0
        unpaid_count = 0

        for m in members:
            m_milk = m.total_milk_credits(start_date, end_date)
            m_feed = m.total_feed_deductions(start_date, end_date)
            m_open_adv = m.open_advances_total()
            m_rec_adv = m.recovered_advances_total()

            total_milk_credits += m_milk
            total_feed_deductions += m_feed
            total_open_advances += m_open_adv
            total_recovered_advances += m_rec_adv

            status = m.compute_settlement_status(start_date, end_date)
            if status == "Paid":
                paid_count += 1
            elif status == "Not paid":
                unpaid_count += 1

        # Total Payable = sum(Milk Credits - Feed Deductions - Recovered Advances)
        total_payable = max(Decimal("0.00"), total_milk_credits - total_feed_deductions - total_recovered_advances)
        paid_ratio_display = f"{paid_count} / {unpaid_count} Paid"

        return {
            "milk_credits": float(total_milk_credits),
            "feed_deductions": float(total_feed_deductions),
            "open_advances": float(total_open_advances),
            "recovered_advances": float(total_recovered_advances),
            "total_payable": float(total_payable),
            "paid_members_count": paid_count,
            "unpaid_members_count": unpaid_count,
            "total_members_count": len(members),
            "paid_ratio_display": paid_ratio_display,
        }


_ref_counter = 0


def generate_payout_reference(date_obj=None, suffix=None) -> str:
    """Generates reference number in exact format: PAY-YYYYMMDD-XXXX."""
    global _ref_counter
    d = date_obj or date.today()
    date_str = d.strftime("%Y%m%d")
    if suffix is None:
        _ref_counter += 1
        c_val = _ref_counter % (36**4)
        chars = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        c_str = ""
        temp = c_val
        for _ in range(4):
            c_str = chars[temp % 36] + c_str
            temp //= 36
        suffix = c_str
    else:
        suffix = str(suffix).upper()[:4].zfill(4)
    ref = f"PAY-{date_str}-{suffix}"
    assert REFERENCE_NUMBER_REGEX.match(ref), f"Generated reference {ref} violates regex!"
    return ref


class PayoutWorkflowEngine:
    """Implements 5-step Make Payment business logic matching R3."""

    @staticmethod
    def execute_payout(member: MemberAccount, amount, bank_name, payment_mode="NET_BANKING", payout_date=None, notes="") -> dict:
        p_amount = to_decimal(amount)
        closing = member.compute_closing_balance()

        # Step 3: Safety Lockout Guard
        if closing <= Decimal("0.00"):
            raise SafetyLockoutError(SAFETY_LOCKOUT_MESSAGE)

        if p_amount <= Decimal("0.00"):
            raise ValueError("Payout amount must be greater than ₹0.")

        # Step 4: Validate Bank Selection from 12-bank grid
        matched_bank = None
        for b in SUPPORTED_12_BANKS:
            if b.lower() == bank_name.strip().lower():
                matched_bank = b
                break
        if not matched_bank:
            if bank_name in BANK_SHORT_NAMES:
                matched_bank = BANK_SHORT_NAMES[bank_name]
            else:
                raise ValueError(f"Bank '{bank_name}' is not in the approved 12-bank net banking grid.")

        # Step 5: Generate Reference Number
        ref_no = generate_payout_reference(payout_date)

        # Clear active advances against payout amount
        cleared_advances_count = 0
        rem_payout = p_amount
        for adv in member.advances:
            if adv.status == "OPEN" and adv.outstanding > 0:
                deduct = min(adv.outstanding, rem_payout)
                adv.recovered += deduct
                if adv.recovered >= adv.amount:
                    adv.status = "CLEARED"
                    cleared_advances_count += 1
                rem_payout -= deduct
                if rem_payout <= Decimal("0.00"):
                    break

        # Transition milk records to Paid
        for m in member.milk_entries:
            m.payment_status = "Paid"
            m.payment_utr = ref_no
            m.payment_date = payout_date or date.today()

        # Record Payout
        payout_rec = {
            "reference_no": ref_no,
            "amount": float(p_amount),
            "bank_name": matched_bank,
            "payment_mode": payment_mode,
            "date": str(payout_date or date.today()),
            "notes": notes,
        }
        member.payouts.append(payout_rec)

        return {
            "status": "success",
            "reference_no": ref_no,
            "amount": float(p_amount),
            "member_status": "Paid",
            "bank_name": matched_bank,
            "cleared_advances_count": cleared_advances_count,
            "message": "Payout successfully disbursed and recorded",
        }


class AdvanceLimitEngine:
    """Enforces dynamic advance ceiling and validation rules matching R4."""

    @staticmethod
    def calculate_ceiling(milk_value_15d, cap_percent=50.0, open_advances=0.0) -> dict:
        m_15d = to_decimal(milk_value_15d)
        cap_pct = to_decimal(cap_percent)
        open_adv = to_decimal(open_advances)

        gross_cap = to_decimal((m_15d * cap_pct) / Decimal("100.00"))
        eligible_ceiling = max(Decimal("0.00"), gross_cap - open_adv)
        is_locked = (open_adv >= gross_cap)

        return {
            "earnings_15d": float(m_15d),
            "cap_percent": float(cap_pct),
            "gross_cap": float(gross_cap),
            "open_advances": float(open_adv),
            "eligible_ceiling": float(eligible_ceiling),
            "is_locked": is_locked,
        }

    @staticmethod
    def validate_request_amount(amount, eligible_ceiling, is_locked=False):
        """
        Validates advance amount request.
        - Blank or zero: "Please enter an amount greater than ₹0."
        - Exceeds ceiling: "Amount exceeds the maximum limit of ₹X,XXX.00."
        - Locked: Prevents overdrafts.
        """
        if is_locked:
            raise AdvanceValidationError("Member has reached maximum advance limit. Input locked.")

        if amount is None or amount == "":
            raise AdvanceValidationError("Please enter an amount greater than ₹0.")

        amt = to_decimal(amount)
        if amt <= Decimal("0.00"):
            raise AdvanceValidationError("Please enter an amount greater than ₹0.")

        ceil = to_decimal(eligible_ceiling)
        if amt > ceil:
            ceil_formatted = format_inr(ceil)
            raise AdvanceValidationError(f"Amount exceeds the maximum limit of {ceil_formatted}.")

        return amt

    @staticmethod
    def issue_advance(member: MemberAccount, amount, funding_bank=None, advance_date=None, cap_percent=50.0) -> AdvanceEntry:
        # 1. Compute 15-day milk revenue
        today = advance_date or date.today()
        fifteen_days_ago = today - timedelta(days=15)
        # For domain member:
        earnings_15d = Decimal("0.00")
        for m in member.milk_entries:
            # Within 15 days window
            diff = (today - m.date).days
            if 0 <= diff <= 15:
                earnings_15d += m.total_amount

        open_adv = member.open_advances_total()
        limit_info = AdvanceLimitEngine.calculate_ceiling(earnings_15d, cap_percent, open_adv)

        # 2. Validate
        valid_amount = AdvanceLimitEngine.validate_request_amount(
            amount, limit_info["eligible_ceiling"], limit_info["is_locked"]
        )

        # 3. Create active advance with status = 'OPEN' and ledger DEBIT
        adv = AdvanceEntry(
            advance_id=len(member.advances) + 1,
            user_id=member.user_id,
            date_val=today,
            amount=valid_amount,
            recovered=0.0,
            status="OPEN",
            funding_bank=funding_bank,
        )
        member.add_advance(adv)
        return adv
