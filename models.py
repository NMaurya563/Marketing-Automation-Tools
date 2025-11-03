from sqlalchemy import create_engine, Column, Integer, String, DateTime, Boolean, Text, ForeignKey, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import os
from dotenv import load_dotenv
import mysql.connector
import pytz

# Load environment variables
load_dotenv()

"""
Database configuration with automatic SQLite fallback for local development.

Priority:
1) If USE_SQLITE=1 (or true), use local SQLite file `app.db`.
2) Else, if all MySQL env vars are present, use MySQL.
3) Else, default to SQLite for easier local hosting.
"""

USE_SQLITE = os.getenv('USE_SQLITE', '1').lower() in ('1', 'true', 'yes')

DB_HOST = os.getenv('DB_HOST')
DB_PORT = os.getenv('DB_PORT')
DB_NAME = os.getenv('DB_NAME')
DB_USER = os.getenv('DB_USER')
DB_PASSWORD = os.getenv('DB_PASSWORD')

engine = None

if not USE_SQLITE and all([DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD]):
    # Try MySQL first if explicitly requested and fully configured
    DATABASE_URL = (
        f"mysql+mysqlconnector://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}?charset=utf8mb4"
    )
    try:
        engine = create_engine(
            DATABASE_URL,
            pool_pre_ping=True,
            pool_recycle=3600,
            echo=True,
        )
    except Exception:
        engine = None

if engine is None:
    # Fall back to SQLite local file for frictionless local runs
    SQLITE_URL = os.getenv('SQLITE_URL', 'sqlite:///app.db')
    engine = create_engine(
        SQLITE_URL,
        echo=True,
    )

# Create session
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create base class
Base = declarative_base()

# Helper function to get current time in IST

def get_current_time_ist():
    # Get current UTC time
    utc_now = datetime.utcnow()
    # Create UTC timezone object
    utc_tz = pytz.UTC
    # Localize the UTC time
    utc_now = utc_tz.localize(utc_now)
    # Convert to IST
    ist_tz = pytz.timezone('Asia/Kolkata')
    ist_now = utc_now.astimezone(ist_tz)
    # Return naive datetime in IST
    return ist_now.replace(tzinfo=None)


def drop_tables():
    """Drop all tables"""
    Base.metadata.drop_all(bind=engine)


def recreate_tables():
    """Drop and recreate all tables"""
    print("Dropping all tables...")
    drop_tables()
    print("Creating tables...")
    create_tables()
    print("Tables recreated successfully")


class EmailRecord(Base):
    __tablename__ = "email_records"

    id = Column(Integer, primary_key=True, index=True)
    recipient_email = Column(String(255), nullable=False)
    company_name = Column(String(255))
    contact_person = Column(String(255))
    mobile_number = Column(String(20))
    profile = Column(Text)
    sector = Column(String(100))
    state = Column(String(100))
    sent_at = Column(DateTime, default=get_current_time_ist)
    success = Column(Boolean, default=True)
    error_message = Column(Text, nullable=True)
    attachment_name = Column(String(255), nullable=True)

    # Relationships
    tracking = relationship("OpenTracking", back_populates="email_record", uselist=False)
    open_events = relationship("EmailOpenEvent", back_populates="email_record")
    click_events = relationship("EmailClickEvent", back_populates="email_record")


class ScheduledEmail(Base):
    __tablename__ = 'scheduled_emails'

    id = Column(Integer, primary_key=True)
    scheduled_time = Column(DateTime(timezone=True), nullable=False)
    recipient_csv_data = Column(Text, nullable=False)  # Store CSV data as JSON string
    ai_prompt = Column(Text)
    sector = Column(String(255))
    state = Column(String(255))
    attachment_path = Column(String(255))
    status = Column(String(50), default='pending')  # pending, completed, failed
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(pytz.UTC))
    
    def to_dict(self):
        return {
            'id': self.id,
            'scheduled_time': self.scheduled_time.isoformat(),
            'sector': self.sector,
            'state': self.state,
            'status': self.status,
            'created_at': self.created_at.isoformat()
        }


# Trackable token per email to link pixel loads back to an EmailRecord
class OpenTracking(Base):
    __tablename__ = 'open_tracking'

    id = Column(Integer, primary_key=True)
    token = Column(String(64), unique=True, index=True, nullable=False)
    email_record_id = Column(Integer, ForeignKey('email_records.id'), nullable=False)
    created_at = Column(DateTime, default=get_current_time_ist)

    email_record = relationship("EmailRecord", back_populates="tracking")

    __table_args__ = (
        UniqueConstraint('token', name='uq_open_tracking_token'),
    )


# Individual open events for analytics and deduplication if needed
class EmailOpenEvent(Base):
    __tablename__ = 'email_open_events'

    id = Column(Integer, primary_key=True)
    email_record_id = Column(Integer, ForeignKey('email_records.id'), nullable=False)
    opened_at = Column(DateTime, default=get_current_time_ist)
    user_agent = Column(Text)
    ip_address = Column(String(64))

    email_record = relationship("EmailRecord", back_populates="open_events")


# Track individual links with tokens and destination URL
class ClickTracking(Base):
    __tablename__ = 'click_tracking'

    id = Column(Integer, primary_key=True)
    token = Column(String(64), unique=True, index=True, nullable=False)
    email_record_id = Column(Integer, ForeignKey('email_records.id'), nullable=False)
    destination_url = Column(Text, nullable=False)
    created_at = Column(DateTime, default=get_current_time_ist)

    __table_args__ = (
        UniqueConstraint('token', name='uq_click_tracking_token'),
    )


class EmailClickEvent(Base):
    __tablename__ = 'email_click_events'

    id = Column(Integer, primary_key=True)
    email_record_id = Column(Integer, ForeignKey('email_records.id'), nullable=False)
    clicked_at = Column(DateTime, default=get_current_time_ist)
    user_agent = Column(Text)
    ip_address = Column(String(64))
    token = Column(String(64), nullable=False)

    email_record = relationship("EmailRecord", back_populates="click_events")


# SMS Record Model
class SMSRecord(Base):
    __tablename__ = "sms_records"

    id = Column(Integer, primary_key=True, index=True)
    recipient_phone = Column(String(20), nullable=False)
    company_name = Column(String(255))
    contact_person = Column(String(255))
    mobile_number = Column(String(20))
    profile = Column(Text)
    sector = Column(String(100))
    state = Column(String(100))
    sent_at = Column(DateTime, default=get_current_time_ist)
    success = Column(Boolean, default=True)
    error_message = Column(Text, nullable=True)
    message_content = Column(Text)


# WhatsApp Record Model
class WhatsAppRecord(Base):
    __tablename__ = "whatsapp_records"

    id = Column(Integer, primary_key=True, index=True)
    recipient_phone = Column(String(20), nullable=False)
    company_name = Column(String(255))
    contact_person = Column(String(255))
    mobile_number = Column(String(20))
    profile = Column(Text)
    sector = Column(String(100))
    state = Column(String(100))
    sent_at = Column(DateTime, default=get_current_time_ist)
    success = Column(Boolean, default=True)
    error_message = Column(Text, nullable=True)
    message_content = Column(Text)


# Scheduled SMS Model
class ScheduledSMS(Base):
    __tablename__ = 'scheduled_sms'

    id = Column(Integer, primary_key=True)
    scheduled_time = Column(DateTime(timezone=True), nullable=False)
    recipient_csv_data = Column(Text, nullable=False)
    ai_prompt = Column(Text)
    sector = Column(String(255))
    state = Column(String(255))
    status = Column(String(50), default='pending')
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(pytz.UTC))
    
    def to_dict(self):
        return {
            'id': self.id,
            'scheduled_time': self.scheduled_time.isoformat(),
            'sector': self.sector,
            'state': self.state,
            'status': self.status,
            'created_at': self.created_at.isoformat()
        }


# Scheduled WhatsApp Model
class ScheduledWhatsApp(Base):
    __tablename__ = 'scheduled_whatsapp'

    id = Column(Integer, primary_key=True)
    scheduled_time = Column(DateTime(timezone=True), nullable=False)
    recipient_csv_data = Column(Text, nullable=False)
    ai_prompt = Column(Text)
    sector = Column(String(255))
    state = Column(String(255))
    status = Column(String(50), default='pending')
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(pytz.UTC))
    
    def to_dict(self):
        return {
            'id': self.id,
            'scheduled_time': self.scheduled_time.isoformat(),
            'sector': self.sector,
            'state': self.state,
            'status': self.status,
            'created_at': self.created_at.isoformat()
        }


# Function to create database tables

def create_tables():
    Base.metadata.create_all(bind=engine)

# Dependency to get database session

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close() 