from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime, date
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

# User Model for Authentication
class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(50), default='midwife')  # admin, midwife, nurse, doctor
    barangay_assigned = db.Column(db.String(100))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Patient(db.Model):
    __tablename__ = 'patients'
    
    id = db.Column(db.Integer, primary_key=True)
    patient_number = db.Column(db.String(20), unique=True)  # Auto-generated
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    middle_name = db.Column(db.String(100))
    birth_date = db.Column(db.Date, nullable=False)
    gender = db.Column(db.String(10), nullable=False)
    address = db.Column(db.String(200))
    barangay = db.Column(db.String(100))
    contact_number = db.Column(db.String(20))
    emergency_contact = db.Column(db.String(100))
    emergency_phone = db.Column(db.String(20))
    blood_type = db.Column(db.String(5))
    philhealth_id = db.Column(db.String(50))
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    consultations = db.relationship('Consultation', backref='patient', lazy=True)
    immunizations = db.relationship('Immunization', backref='patient', lazy=True)
    maternal_records = db.relationship('MaternalRecord', backref='patient', lazy=True)
    appointments = db.relationship('Appointment', backref='patient', lazy=True)
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"
    
    @property
    def age(self):
        today = datetime.now().date()
        return today.year - self.birth_date.year - ((today.month, today.day) < (self.birth_date.month, self.birth_date.day))

class Consultation(db.Model):
    __tablename__ = 'consultations'
    
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id'), nullable=False)
    consultation_date = db.Column(db.DateTime, default=datetime.utcnow)
    consultation_type = db.Column(db.String(50))  # prenatal, postnatal, child health, adult
    chief_complaint = db.Column(db.Text)
    diagnosis = db.Column(db.String(200))
    blood_pressure = db.Column(db.String(20))
    temperature = db.Column(db.Float)
    weight = db.Column(db.Float)
    height = db.Column(db.Float)
    respiratory_rate = db.Column(db.Integer)
    heart_rate = db.Column(db.Integer)
    prescription = db.Column(db.Text)
    laboratory_findings = db.Column(db.Text)
    treatment_given = db.Column(db.Text)
    physician_name = db.Column(db.String(100))
    referred_to = db.Column(db.String(100))  # If referred to hospital
    follow_up_date = db.Column(db.Date)
    notes = db.Column(db.Text)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))

class Immunization(db.Model):
    __tablename__ = 'immunizations'
    
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id'), nullable=False)
    vaccine_name = db.Column(db.String(100), nullable=False)
    dose_number = db.Column(db.Integer, nullable=False)
    date_given = db.Column(db.Date, nullable=False)
    next_dose_date = db.Column(db.Date)
    administered_by = db.Column(db.String(100))
    site = db.Column(db.String(50))
    batch_number = db.Column(db.String(50))
    manufacturer = db.Column(db.String(100))
    adverse_reaction = db.Column(db.Text)
    consent_obtained = db.Column(db.Boolean, default=True)

class MaternalRecord(db.Model):
    __tablename__ = 'maternal_records'
    
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id'), nullable=False)
    lmp = db.Column(db.Date)
    edc = db.Column(db.Date)
    gravida = db.Column(db.Integer)
    para = db.Column(db.Integer)
    prenatal_visits = db.Column(db.Integer, default=0)
    high_risk = db.Column(db.Boolean, default=False)
    risk_factors = db.Column(db.Text)
    tetanus_immunization = db.Column(db.Boolean, default=False)
    iron_supplement = db.Column(db.Boolean, default=False)
    birth_plan = db.Column(db.Text)
    birth_attendant = db.Column(db.String(100))
    delivery_date = db.Column(db.Date)
    delivery_type = db.Column(db.String(50))  # normal, c-section, assisted
    baby_weight = db.Column(db.Float)
    baby_gender = db.Column(db.String(10))
    postnatal_visits = db.Column(db.Integer, default=0)
    notes = db.Column(db.Text)

class Inventory(db.Model):
    __tablename__ = 'inventory'
    
    id = db.Column(db.Integer, primary_key=True)
    item_name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50))  # Medicine, Vaccine, Equipment, Supply
    generic_name = db.Column(db.String(100))
    dosage = db.Column(db.String(50))
    quantity = db.Column(db.Integer, default=0)
    unit = db.Column(db.String(20))
    unit_price = db.Column(db.Float)
    expiry_date = db.Column(db.Date)
    batch_number = db.Column(db.String(50))
    supplier = db.Column(db.String(100))
    reorder_level = db.Column(db.Integer, default=10)
    location = db.Column(db.String(50))  # storage location
    last_updated = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    updated_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    @property
    def is_low_stock(self):
        return self.quantity <= self.reorder_level
    
    @property
    def is_expired(self):
        return self.expiry_date and self.expiry_date < datetime.now().date()

class InventoryTransaction(db.Model):
    __tablename__ = 'inventory_transactions'
    
    id = db.Column(db.Integer, primary_key=True)
    inventory_id = db.Column(db.Integer, db.ForeignKey('inventory.id'), nullable=False)
    transaction_type = db.Column(db.String(20))  # IN, OUT, ADJUST
    quantity = db.Column(db.Integer)
    reason = db.Column(db.String(200))
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id'))
    transaction_date = db.Column(db.DateTime, default=datetime.utcnow)
    performed_by = db.Column(db.Integer, db.ForeignKey('users.id'))

class Appointment(db.Model):
    __tablename__ = 'appointments'
    
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id'), nullable=False)
    appointment_date = db.Column(db.Date, nullable=False)
    appointment_time = db.Column(db.String(20))  # Format: "09:00 AM"
    appointment_type = db.Column(db.String(50))  # Consultation, Vaccination, Prenatal, Postnatal
    purpose = db.Column(db.Text)
    status = db.Column(db.String(20), default='Scheduled')  # Scheduled, Completed, Cancelled, No Show
    priority = db.Column(db.String(20), default='Normal')  # Normal, Urgent, Emergency
    notes = db.Column(db.Text)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship
    patient = db.relationship('Patient', backref=db.backref('appointments', lazy=True))

class BarangayHealthWorker(db.Model):
    __tablename__ = 'barangay_health_workers'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    barangay = db.Column(db.String(100), nullable=False)
    years_of_service = db.Column(db.Integer)
    training_completed = db.Column(db.Text)
    active = db.Column(db.Boolean, default=True)