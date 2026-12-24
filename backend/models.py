"""
Milk Hub - Database Configuration & Models
Supports SQLite by default for zero-friction local execution,
with seamless fallback and MySQL compatibility via SQLAlchemy.
"""
from datetime import datetime, date
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Farmer(db.Model):
    __tablename__ = 'farmers'
    
    id = db.Column(db.Integer, primary_key=True)
    farmer_code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), unique=True, nullable=False, index=True)
    village = db.Column(db.String(100), default='Erode')
    milk_type_preference = db.Column(db.String(20), default='Cow') # 'Cow' or 'Buffalo'
    cows_count = db.Column(db.Integer, default=3)
    buffaloes_count = db.Column(db.Integer, default=0)
    bank_name = db.Column(db.String(100), default='State Bank of India')
    account_number = db.Column(db.String(50), default='30981234567')
    ifsc_code = db.Column(db.String(20), default='SBIN0001234')
    upi_id = db.Column(db.String(100), default='')
    status = db.Column(db.String(20), default='Active')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    milk_entries = db.relationship('MilkEntry', backref='farmer', lazy='dynamic', cascade='all, delete-orphan')
    feed_distributions = db.relationship('FeedDistribution', backref='farmer', lazy='dynamic', cascade='all, delete-orphan')
    payments = db.relationship('PaymentRecord', backref='farmer', lazy='dynamic', cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'farmer_code': self.farmer_code,
            'name': self.name,
            'phone': self.phone,
            'village': self.village,
            'milk_type_preference': self.milk_type_preference,
            'cows_count': self.cows_count,
            'buffaloes_count': self.buffaloes_count,
            'bank_name': self.bank_name,
            'account_number': self.account_number,
            'ifsc_code': self.ifsc_code,
            'upi_id': self.upi_id,
            'status': self.status,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else ''
        }


class MilkEntry(db.Model):
    __tablename__ = 'milk_entries'
    
    id = db.Column(db.Integer, primary_key=True)
    farmer_id = db.Column(db.Integer, db.ForeignKey('farmers.id'), nullable=False, index=True)
    collection_date = db.Column(db.Date, default=date.today, nullable=False, index=True)
    shift = db.Column(db.String(20), nullable=False) # 'Morning' or 'Evening'
    milk_type = db.Column(db.String(20), nullable=False) # 'Cow' or 'Buffalo'
    quantity = db.Column(db.Float, nullable=False) # Liters
    fat = db.Column(db.Float, nullable=False) # Percentage (e.g. 4.2)
    snf = db.Column(db.Float, nullable=False) # Percentage (e.g. 8.6)
    clr = db.Column(db.Float, default=28.0) # Lactometer reading
    rate_per_liter = db.Column(db.Float, nullable=False) # INR / L
    total_amount = db.Column(db.Float, nullable=False) # quantity * rate
    source = db.Column(db.String(50), default='Manual') # 'AMCU_Simulator', 'Manual', 'Excel_Upload'
    payment_status = db.Column(db.String(20), default='Unsettled') # 'Unsettled', 'Settled'
    payment_record_id = db.Column(db.Integer, db.ForeignKey('payment_records.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'farmer_id': self.farmer_id,
            'farmer_code': self.farmer.farmer_code if self.farmer else '',
            'farmer_name': self.farmer.name if self.farmer else '',
            'farmer_phone': self.farmer.phone if self.farmer else '',
            'collection_date': self.collection_date.strftime('%Y-%m-%d') if self.collection_date else '',
            'shift': self.shift,
            'milk_type': self.milk_type,
            'quantity': round(self.quantity, 2),
            'fat': round(self.fat, 2),
            'snf': round(self.snf, 2),
            'clr': round(self.clr, 1),
            'rate_per_liter': round(self.rate_per_liter, 2),
            'total_amount': round(self.total_amount, 2),
            'source': self.source,
            'payment_status': self.payment_status,
            'payment_record_id': self.payment_record_id,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else ''
        }


class FeedItem(db.Model):
    __tablename__ = 'feed_items'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    code = db.Column(db.String(20), unique=True, nullable=False)
    unit = db.Column(db.String(20), default='Bag (50kg)') # 'Bag (50kg)', 'Bag (25kg)', 'Kg'
    price_per_unit = db.Column(db.Float, nullable=False)
    stock_quantity = db.Column(db.Float, default=100.0)
    description = db.Column(db.String(255), default='')

    distributions = db.relationship('FeedDistribution', backref='feed_item', lazy='dynamic')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'code': self.code,
            'unit': self.unit,
            'price_per_unit': round(self.price_per_unit, 2),
            'stock_quantity': round(self.stock_quantity, 1),
            'description': self.description
        }


class FeedDistribution(db.Model):
    __tablename__ = 'feed_distributions'
    
    id = db.Column(db.Integer, primary_key=True)
    farmer_id = db.Column(db.Integer, db.ForeignKey('farmers.id'), nullable=False, index=True)
    feed_item_id = db.Column(db.Integer, db.ForeignKey('feed_items.id'), nullable=False)
    issue_date = db.Column(db.Date, default=date.today, nullable=False, index=True)
    quantity = db.Column(db.Float, nullable=False)
    unit_price = db.Column(db.Float, nullable=False)
    total_cost = db.Column(db.Float, nullable=False)
    deduction_status = db.Column(db.String(30), default='Pending_Deduction') # 'Pending_Deduction', 'Deducted'
    payment_record_id = db.Column(db.Integer, db.ForeignKey('payment_records.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'farmer_id': self.farmer_id,
            'farmer_code': self.farmer.farmer_code if self.farmer else '',
            'farmer_name': self.farmer.name if self.farmer else '',
            'feed_item_id': self.feed_item_id,
            'feed_name': self.feed_item.name if self.feed_item else '',
            'issue_date': self.issue_date.strftime('%Y-%m-%d') if self.issue_date else '',
            'quantity': round(self.quantity, 1),
            'unit_price': round(self.unit_price, 2),
            'total_cost': round(self.total_cost, 2),
            'deduction_status': self.deduction_status,
            'payment_record_id': self.payment_record_id,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else ''
        }


class PaymentRecord(db.Model):
    __tablename__ = 'payment_records'
    
    id = db.Column(db.Integer, primary_key=True)
    bill_number = db.Column(db.String(30), unique=True, nullable=False)
    farmer_id = db.Column(db.Integer, db.ForeignKey('farmers.id'), nullable=False, index=True)
    period_start = db.Column(db.Date, nullable=False)
    period_end = db.Column(db.Date, nullable=False)
    total_milk_liters = db.Column(db.Float, default=0.0)
    gross_milk_amount = db.Column(db.Float, default=0.0)
    feed_deduction = db.Column(db.Float, default=0.0)
    other_deductions = db.Column(db.Float, default=0.0)
    bonus_amount = db.Column(db.Float, default=0.0)
    net_payable = db.Column(db.Float, default=0.0)
    payment_status = db.Column(db.String(20), default='Pending') # 'Pending', 'Processing', 'Paid'
    payment_mode = db.Column(db.String(30), default='Direct Bank Transfer') # 'Direct Bank Transfer', 'UPI', 'Cash'
    transaction_reference = db.Column(db.String(100), default='')
    settled_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    milk_entries = db.relationship('MilkEntry', backref='payment_record', lazy='dynamic')
    feed_distributions = db.relationship('FeedDistribution', backref='payment_record', lazy='dynamic')

    def to_dict(self):
        return {
            'id': self.id,
            'bill_number': self.bill_number,
            'farmer_id': self.farmer_id,
            'farmer_code': self.farmer.farmer_code if self.farmer else '',
            'farmer_name': self.farmer.name if self.farmer else '',
            'farmer_phone': self.farmer.phone if self.farmer else '',
            'period_start': self.period_start.strftime('%Y-%m-%d') if self.period_start else '',
            'period_end': self.period_end.strftime('%Y-%m-%d') if self.period_end else '',
            'total_milk_liters': round(self.total_milk_liters, 2),
            'gross_milk_amount': round(self.gross_milk_amount, 2),
            'feed_deduction': round(self.feed_deduction, 2),
            'other_deductions': round(self.other_deductions, 2),
            'bonus_amount': round(self.bonus_amount, 2),
            'net_payable': round(self.net_payable, 2),
            'payment_status': self.payment_status,
            'payment_mode': self.payment_mode,
            'transaction_reference': self.transaction_reference,
            'settled_at': self.settled_at.strftime('%Y-%m-%d %H:%M') if self.settled_at else '',
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else ''
        }


class RateChart(db.Model):
    __tablename__ = 'rate_charts'
    
    id = db.Column(db.Integer, primary_key=True)
    milk_type = db.Column(db.String(20), nullable=False) # 'Cow' or 'Buffalo'
    base_fat = db.Column(db.Float, default=4.0)
    base_snf = db.Column(db.Float, default=8.5)
    base_rate = db.Column(db.Float, default=36.0) # INR / L
    fat_factor = db.Column(db.Float, default=4.5) # per 1% change
    snf_factor = db.Column(db.Float, default=2.8) # per 1% change
    min_rate = db.Column(db.Float, default=25.0)
    max_rate = db.Column(db.Float, default=70.0)
    is_active = db.Column(db.Boolean, default=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'milk_type': self.milk_type,
            'base_fat': self.base_fat,
            'base_snf': self.base_snf,
            'base_rate': self.base_rate,
            'fat_factor': self.fat_factor,
            'snf_factor': self.snf_factor,
            'min_rate': self.min_rate,
            'max_rate': self.max_rate,
            'is_active': self.is_active,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M') if self.updated_at else ''
        }


class CenterSettings(db.Model):
    __tablename__ = 'center_settings'
    
    id = db.Column(db.Integer, primary_key=True)
    center_name = db.Column(db.String(150), default='Milk Hub Dairy Center (Erode Union)')
    center_code = db.Column(db.String(50), default='MH-ERD-108')
    operator_name = db.Column(db.String(100), default='Kavin M')
    operator_phone = db.Column(db.String(20), default='9876543210')
    village_district = db.Column(db.String(100), default='Erode, Tamil Nadu')
    billing_cycle_days = db.Column(db.Integer, default=7) # 7 (weekly), 10, 15, or 30
    currency_symbol = db.Column(db.String(10), default='₹')
    amcu_hardware_connected = db.Column(db.Boolean, default=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'center_name': self.center_name,
            'center_code': self.center_code,
            'operator_name': self.operator_name,
            'operator_phone': self.operator_phone,
            'village_district': self.village_district,
            'billing_cycle_days': self.billing_cycle_days,
            'currency_symbol': self.currency_symbol,
            'amcu_hardware_connected': self.amcu_hardware_connected
        }
