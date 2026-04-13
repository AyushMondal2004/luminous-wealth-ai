"""
SQLAlchemy database models and initialization
"""
from sqlalchemy import (
    create_engine, Column, Integer, String, Float,
    DateTime, Boolean, Text, ForeignKey, Enum
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from datetime import datetime
import enum

from config.settings import settings

engine = create_engine(settings.DATABASE_URL, echo=settings.DEBUG)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# ─── Enums ──────────────────────────────────────────────────────────────────
class TransactionType(str, enum.Enum):
    income  = "income"
    expense = "expense"
    transfer = "transfer"

class AnomalyStatus(str, enum.Enum):
    pending  = "pending"
    resolved = "resolved"
    blocked  = "blocked"

class AnomalySeverity(str, enum.Enum):
    low    = "low"
    medium = "medium"
    high   = "high"
    critical = "critical"


# ─── Models ─────────────────────────────────────────────────────────────────
class User(Base):
    __tablename__ = "users"
    id            = Column(Integer, primary_key=True, index=True)
    name          = Column(String(100))
    email         = Column(String(150), unique=True, index=True)
    hashed_password = Column(String(200))
    monthly_income  = Column(Float, default=0.0)
    monthly_budget  = Column(Float, default=6000.0)
    created_at    = Column(DateTime, default=datetime.utcnow)
    is_active     = Column(Boolean, default=True)


class Transaction(Base):
    __tablename__ = "transactions"
    id          = Column(Integer, primary_key=True, index=True)
    user_id     = Column(Integer, ForeignKey("users.id"))
    amount      = Column(Float, nullable=False)
    type        = Column(Enum(TransactionType), default=TransactionType.expense)
    category    = Column(String(50), default="Uncategorized")
    merchant    = Column(String(150))
    description = Column(Text, nullable=True)
    date        = Column(DateTime, default=datetime.utcnow)
    location    = Column(String(100), nullable=True)
    is_recurring = Column(Boolean, default=False)


class Goal(Base):
    __tablename__ = "goals"
    id           = Column(Integer, primary_key=True, index=True)
    user_id      = Column(Integer, ForeignKey("users.id"))
    name         = Column(String(100))
    target_amount = Column(Float)
    saved_amount  = Column(Float, default=0.0)
    deadline     = Column(DateTime, nullable=True)
    icon         = Column(String(50), default="savings")
    color        = Column(String(20), default="primary")
    created_at   = Column(DateTime, default=datetime.utcnow)


class AnomalyAlert(Base):
    __tablename__ = "anomaly_alerts"
    id             = Column(Integer, primary_key=True, index=True)
    user_id        = Column(Integer, ForeignKey("users.id"))
    transaction_id = Column(Integer, ForeignKey("transactions.id"), nullable=True)
    severity       = Column(Enum(AnomalySeverity))
    status         = Column(Enum(AnomalyStatus), default=AnomalyStatus.pending)
    title          = Column(String(200))
    description    = Column(Text)
    ai_explanation = Column(Text)
    risk_score     = Column(Float, default=0.0)
    detected_at    = Column(DateTime, default=datetime.utcnow)
    resolved_at    = Column(DateTime, nullable=True)


class ChatHistory(Base):
    __tablename__ = "chat_history"
    id         = Column(Integer, primary_key=True, index=True)
    user_id    = Column(Integer, ForeignKey("users.id"))
    role       = Column(String(20))   # "user" or "assistant"
    content    = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


# ─── Init & Dependency ──────────────────────────────────────────────────────
def init_db():
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()