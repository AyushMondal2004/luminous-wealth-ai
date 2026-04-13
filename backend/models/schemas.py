"""
Pydantic schemas for request validation and response serialization
"""
from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime
from enum import Enum


# ─── Auth ───────────────────────────────────────────────────────────────────
class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str
    monthly_income: float = 0.0
    monthly_budget: float = 6000.0

class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    monthly_income: float
    monthly_budget: float
    created_at: datetime
    class Config: from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class LoginRequest(BaseModel):
    email: EmailStr
    password: str


# ─── Transactions ────────────────────────────────────────────────────────────
class TransactionCreate(BaseModel):
    amount: float
    type: str = "expense"    # income | expense | transfer
    merchant: str
    description: Optional[str] = None
    category: Optional[str] = None
    date: Optional[datetime] = None
    location: Optional[str] = None
    is_recurring: bool = False

class TransactionResponse(BaseModel):
    id: int
    amount: float
    type: str
    category: str
    merchant: str
    description: Optional[str]
    date: datetime
    location: Optional[str]
    is_recurring: bool
    class Config: from_attributes = True

class CategorySummary(BaseModel):
    category: str
    total: float
    count: int
    percentage: float

class MonthlySummary(BaseModel):
    month: str
    total_income: float
    total_expense: float
    net: float
    savings_rate: float


# ─── Analytics ───────────────────────────────────────────────────────────────
class SpendingTrend(BaseModel):
    date: str
    amount: float
    category: Optional[str]

class PredictionResult(BaseModel):
    category: str
    predicted_amount: float
    confidence: float
    trend: str   # "up" | "down" | "stable"

class PredictionResponse(BaseModel):
    predictions: List[PredictionResult]
    total_predicted: float
    ai_explanation: str
    generated_at: datetime


# ─── AI Advisor ──────────────────────────────────────────────────────────────
class ChatRequest(BaseModel):
    message: str
    include_financial_context: bool = True

class ChatResponse(BaseModel):
    reply: str
    suggestions: Optional[List[str]] = []
    generated_at: datetime

class AnalysisRequest(BaseModel):
    period_days: int = 30

class FinancialAnalysis(BaseModel):
    summary: str
    overspending_areas: List[str]
    savings_suggestions: List[str]
    budget_allocation: dict
    health_score: float


# ─── Anomaly ─────────────────────────────────────────────────────────────────
class AnomalyResponse(BaseModel):
    id: int
    severity: str
    status: str
    title: str
    description: str
    ai_explanation: str
    risk_score: float
    detected_at: datetime
    class Config: from_attributes = True

class AnomalyCheck(BaseModel):
    amount: float
    merchant: str
    location: Optional[str]
    category: Optional[str]


# ─── Goals ───────────────────────────────────────────────────────────────────
class GoalCreate(BaseModel):
    name: str
    target_amount: float
    saved_amount: float = 0.0
    deadline: Optional[datetime] = None
    icon: str = "savings"
    color: str = "primary"

class GoalResponse(BaseModel):
    id: int
    name: str
    target_amount: float
    saved_amount: float
    deadline: Optional[datetime]
    icon: str
    color: str
    progress_percentage: float
    class Config: from_attributes = True