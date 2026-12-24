"""
Seed Data Generator for Milk Hub
Populates realistic initial data for demonstration, validation, and immediate usability.
"""
from datetime import date, timedelta, datetime
import random
from models import db, Farmer, MilkEntry, FeedItem, FeedDistribution, RateChart, CenterSettings, PaymentRecord
from amcu_simulator import AMCUSimulator

def seed_database():
    """Populates default tables if empty"""
    # 1. Center Settings
    if not CenterSettings.query.first():
        settings = CenterSettings(
            center_name="Milk Hub Dairy Center (Erode Union)",
            center_code="MH-ERD-108",
            operator_name="Kavin M",
            operator_phone="9876543210",
            village_district="Perundurai, Erode, Tamil Nadu",
            billing_cycle_days=7,
            currency_symbol="₹",
            amcu_hardware_connected=True
        )
        db.session.add(settings)

    # 2. Rate Charts
    if not RateChart.query.first():
        cow_chart = RateChart(
            milk_type="Cow",
            base_fat=4.0,
            base_snf=8.5,
            base_rate=36.50,
            fat_factor=4.50,
            snf_factor=2.80,
            min_rate=26.0,
            max_rate=55.0,
            is_active=True
        )
        buffalo_chart = RateChart(
            milk_type="Buffalo",
            base_fat=6.5,
            base_snf=9.0,
            base_rate=48.00,
            fat_factor=5.20,
            snf_factor=3.20,
            min_rate=35.0,
            max_rate=80.0,
            is_active=True
        )
        db.session.add_all([cow_chart, buffalo_chart])

    # 3. Feed Items Catalog
    if not FeedItem.query.first():
        feed_items = [
            FeedItem(name="Aavin Elite Dairy Feed", code="FEED-ELITE-50", unit="Bag (50kg)", price_per_unit=1150.0, stock_quantity=150.0, description="High energy balanced cattle feed with 20% protein"),
            FeedItem(name="Standard Dairy Mash", code="FEED-STD-50", unit="Bag (50kg)", price_per_unit=980.0, stock_quantity=200.0, description="Cost-effective balanced feed for lactating dairy cows"),
            FeedItem(name="Bypass Protein Booster", code="FEED-BYPASS-25", unit="Bag (25kg)", price_per_unit=850.0, stock_quantity=80.0, description="Specialized high-yield milk boost nutrition supplement"),
            FeedItem(name="Chelated Mineral Mixture", code="MIN-MIX-5", unit="Bag (5kg)", price_per_unit=380.0, stock_quantity=120.0, description="Improves milk fat percentage and fertility in dairy herds"),
            FeedItem(name="Ionic Liquid Calcium Gel", code="CAL-GEL-1L", unit="Bottle (1L)", price_per_unit=240.0, stock_quantity=60.0, description="Prevents milk fever and strengthens peak yield performance")
        ]
        db.session.add_all(feed_items)

    db.session.commit()

    # 4. Farmers
    if not Farmer.query.first():
        sample_farmers = [
            Farmer(farmer_code="MH-1001", name="Ramasamy K.", phone="9842112345", village="Perundurai", milk_type_preference="Cow", cows_count=4, buffaloes_count=0, bank_name="Canara Bank", account_number="12341010005432", ifsc_code="CNRB0001234", upi_id="ramasamy@oksbi"),
            Farmer(farmer_code="MH-1002", name="Palanisamy M.", phone="9443223456", village="Chennimalai", milk_type_preference="Cow", cows_count=6, buffaloes_count=1, bank_name="State Bank of India", account_number="30876543210", ifsc_code="SBIN0000854", upi_id="palanisamy@sbi"),
            Farmer(farmer_code="MH-1003", name="Kiruba Senthil", phone="9789334567", village="Bhavani", milk_type_preference="Buffalo", cows_count=1, buffaloes_count=5, bank_name="Indian Overseas Bank", account_number="04560100007890", ifsc_code="IOBA0000456", upi_id="kiruba@okaxis"),
            Farmer(farmer_code="MH-1004", name="Madhesh Kumar", phone="9944445678", village="Gobichettipalayam", milk_type_preference="Cow", cows_count=3, buffaloes_count=0, bank_name="Bank of Baroda", account_number="08760200001234", ifsc_code="BARB0PERUND", upi_id="madhesh@ybl"),
            Farmer(farmer_code="MH-1005", name="Lakshmi V.", phone="9655556789", village="Modakurichi", milk_type_preference="Cow", cows_count=5, buffaloes_count=2, bank_name="Indian Bank", account_number="50234567890", ifsc_code="IDIB000M045", upi_id="lakshmi@paytm"),
            Farmer(farmer_code="MH-1006", name="Murugan P.", phone="9786667890", village="Sathyamangalam", milk_type_preference="Buffalo", cows_count=0, buffaloes_count=4, bank_name="State Bank of India", account_number="20345678901", ifsc_code="SBIN0001122", upi_id="murugan@sbi"),
            Farmer(farmer_code="MH-1007", name="Anitha Shanmugam", phone="9894778901", village="Kodumudi", milk_type_preference="Cow", cows_count=3, buffaloes_count=1, bank_name="HDFC Bank", account_number="50100234567890", ifsc_code="HDFC0001298", upi_id="anitha@okhdfcbank"),
            Farmer(farmer_code="MH-1008", name="Selvam Natarajan", phone="9488889012", village="Anthiyur", milk_type_preference="Cow", cows_count=7, buffaloes_count=0, bank_name="Canara Bank", account_number="12342020008765", ifsc_code="CNRB0002234", upi_id="selvam@upi")
        ]
        db.session.add_all(sample_farmers)
        db.session.commit()

        # 5. Seed Historical Milk Entries (past 14 days)
        farmers = Farmer.query.all()
        cow_chart = RateChart.query.filter_by(milk_type="Cow").first()
        buffalo_chart = RateChart.query.filter_by(milk_type="Buffalo").first()

        today = date.today()
        entries = []
        for days_back in range(14, -1, -1):
            entry_date = today - timedelta(days=days_back)
            is_past_cycle = days_back > 7

            for farmer in farmers:
                # Morning Entry
                m_type = farmer.milk_type_preference
                if m_type == 'Cow':
                    qty = round(random.uniform(5.5, 14.0), 1)
                    fat = round(random.uniform(3.8, 4.6), 2)
                    clr = round(random.uniform(28.0, 30.0), 1)
                    snf = AMCUSimulator.calculate_snf(clr, fat)
                    rate = AMCUSimulator.calculate_rate('Cow', fat, snf, cow_chart)
                else:
                    qty = round(random.uniform(6.0, 16.0), 1)
                    fat = round(random.uniform(6.2, 7.6), 2)
                    clr = round(random.uniform(29.5, 31.5), 1)
                    snf = AMCUSimulator.calculate_snf(clr, fat)
                    rate = AMCUSimulator.calculate_rate('Buffalo', fat, snf, buffalo_chart)

                amt = round(qty * rate, 2)
                entries.append(MilkEntry(
                    farmer_id=farmer.id,
                    collection_date=entry_date,
                    shift="Morning",
                    milk_type=m_type,
                    quantity=qty,
                    fat=fat,
                    snf=snf,
                    clr=clr,
                    rate_per_liter=rate,
                    total_amount=amt,
                    source="AMCU_Simulator" if random.random() > 0.3 else "Manual",
                    payment_status="Settled" if is_past_cycle else "Unsettled"
                ))

                # Evening Entry (slightly lower volume)
                if random.random() > 0.15: # 85% farmers supply evening shift too
                    e_qty = round(qty * random.uniform(0.75, 0.95), 1)
                    e_fat = round(fat + random.uniform(-0.15, 0.2), 2)
                    e_clr = round(clr + random.uniform(-0.5, 0.5), 1)
                    e_snf = AMCUSimulator.calculate_snf(e_clr, e_fat)
                    e_rate = AMCUSimulator.calculate_rate(m_type, e_fat, e_snf, cow_chart if m_type == 'Cow' else buffalo_chart)
                    e_amt = round(e_qty * e_rate, 2)

                    entries.append(MilkEntry(
                        farmer_id=farmer.id,
                        collection_date=entry_date,
                        shift="Evening",
                        milk_type=m_type,
                        quantity=e_qty,
                        fat=e_fat,
                        snf=e_snf,
                        clr=e_clr,
                        rate_per_liter=e_rate,
                        total_amount=e_amt,
                        source="AMCU_Simulator",
                        payment_status="Settled" if is_past_cycle else "Unsettled"
                    ))

        db.session.add_all(entries)
        db.session.commit()

        # 6. Seed Feed Distributions
        feed_items = FeedItem.query.all()
        distributions = [
            FeedDistribution(farmer_id=farmers[0].id, feed_item_id=feed_items[0].id, issue_date=today - timedelta(days=10), quantity=2, unit_price=feed_items[0].price_per_unit, total_cost=2*feed_items[0].price_per_unit, deduction_status="Deducted"),
            FeedDistribution(farmer_id=farmers[1].id, feed_item_id=feed_items[1].id, issue_date=today - timedelta(days=9), quantity=2, unit_price=feed_items[1].price_per_unit, total_cost=2*feed_items[1].price_per_unit, deduction_status="Deducted"),
            FeedDistribution(farmer_id=farmers[2].id, feed_item_id=feed_items[2].id, issue_date=today - timedelta(days=8), quantity=1, unit_price=feed_items[2].price_per_unit, total_cost=1*feed_items[2].price_per_unit, deduction_status="Deducted"),
            FeedDistribution(farmer_id=farmers[0].id, feed_item_id=feed_items[3].id, issue_date=today - timedelta(days=3), quantity=1, unit_price=feed_items[3].price_per_unit, total_cost=1*feed_items[3].price_per_unit, deduction_status="Pending_Deduction"),
            FeedDistribution(farmer_id=farmers[3].id, feed_item_id=feed_items[0].id, issue_date=today - timedelta(days=2), quantity=1, unit_price=feed_items[0].price_per_unit, total_cost=1*feed_items[0].price_per_unit, deduction_status="Pending_Deduction"),
            FeedDistribution(farmer_id=farmers[4].id, feed_item_id=feed_items[1].id, issue_date=today - timedelta(days=1), quantity=2, unit_price=feed_items[1].price_per_unit, total_cost=2*feed_items[1].price_per_unit, deduction_status="Pending_Deduction"),
        ]
        db.session.add_all(distributions)
        db.session.commit()

        # 7. Seed Past Settled Payment Records (for the settled cycle)
        start_past = today - timedelta(days=14)
        end_past = today - timedelta(days=8)
        
        for idx, farmer in enumerate(farmers[:4]):
            # Calculate milk total for that week
            past_milk = MilkEntry.query.filter(
                MilkEntry.farmer_id == farmer.id,
                MilkEntry.collection_date >= start_past,
                MilkEntry.collection_date <= end_past
            ).all()
            total_l = sum(m.quantity for m in past_milk)
            gross_m = sum(m.total_amount for m in past_milk)
            feed_amt = 1150.0 if idx == 0 else (980.0 if idx == 1 else 0.0)
            net = round(gross_m - feed_amt, 2)

            bill = PaymentRecord(
                bill_number=f"BILL-2026-W42-{farmer.farmer_code}",
                farmer_id=farmer.id,
                period_start=start_past,
                period_end=end_past,
                total_milk_liters=round(total_l, 2),
                gross_milk_amount=round(gross_m, 2),
                feed_deduction=feed_amt,
                other_deductions=0.0,
                bonus_amount=150.0,
                net_payable=round(net + 150.0, 2),
                payment_status="Paid",
                payment_mode="Direct Bank Transfer",
                transaction_reference=f"NEFT2026102000{random.randint(1000, 9999)}",
                settled_at=datetime.utcnow() - timedelta(days=6)
            )
            db.session.add(bill)
        
        db.session.commit()
