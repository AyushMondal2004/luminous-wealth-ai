"""
Analytics router — spending trends, heatmaps, forecasts
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from collections import defaultdict
from typing import List

from models.database import get_db, Transaction

router = APIRouter()
DEMO_USER_ID = 1


@router.get("/spending-trend")
def spending_trend(days: int = 30, db: Session = Depends(get_db)):
    """Daily spending amounts for the past N days."""
    since = datetime.utcnow() - timedelta(days=days)
    txns = db.query(Transaction).filter(
        Transaction.user_id == DEMO_USER_ID,
        Transaction.date >= since,
        Transaction.type == "expense"
    ).all()

    daily: dict = defaultdict(float)
    for t in txns:
        day = t.date.strftime("%Y-%m-%d")
        daily[day] += t.amount

    # Fill missing days with 0
    result = []
    for i in range(days):
        day = (datetime.utcnow() - timedelta(days=days - i)).strftime("%Y-%m-%d")
        result.append({"date": day, "amount": round(daily.get(day, 0), 2)})

    return result


@router.get("/heatmap")
def spending_heatmap(db: Session = Depends(get_db)):
    """Spending by hour and day of week for heatmap visualization."""
    since = datetime.utcnow() - timedelta(days=90)
    txns = db.query(Transaction).filter(
        Transaction.user_id == DEMO_USER_ID,
        Transaction.date >= since,
        Transaction.type == "expense"
    ).all()

    heatmap = [[0] * 24 for _ in range(7)]  # 7 days x 24 hours
    for t in txns:
        dow = t.date.weekday()
        hour = t.date.hour
        heatmap[dow][hour] += t.amount

    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    return {
        "data": heatmap,
        "days": days,
        "hours": list(range(24))
    }


@router.get("/category-breakdown")
def category_breakdown(days: int = 30, db: Session = Depends(get_db)):
    """Category breakdown with colors for pie/donut chart."""
    since = datetime.utcnow() - timedelta(days=days)
    txns = db.query(Transaction).filter(
        Transaction.user_id == DEMO_USER_ID,
        Transaction.date >= since,
        Transaction.type == "expense"
    ).all()

    cat_totals: dict = defaultdict(float)
    for t in txns:
        cat_totals[t.category] += t.amount

    total = sum(cat_totals.values()) or 1
    colors = [
        "#6e9bff", "#00e475", "#e1cfff", "#ff716c", "#92b2ff",
        "#00d46c", "#c8b1f0", "#2778fe", "#62ff96", "#d6beff"
    ]

    result = []
    for i, (cat, amt) in enumerate(sorted(cat_totals.items(), key=lambda x: -x[1])):
        result.append({
            "category": cat,
            "amount": round(amt, 2),
            "percentage": round(amt / total * 100, 1),
            "color": colors[i % len(colors)]
        })

    return result


@router.get("/dashboard-summary")
def dashboard_summary(db: Session = Depends(get_db)):
    """Full dashboard KPI summary."""
    since_30 = datetime.utcnow() - timedelta(days=30)
    since_7  = datetime.utcnow() - timedelta(days=7)

    txns_30 = db.query(Transaction).filter(
        Transaction.user_id == DEMO_USER_ID,
        Transaction.date >= since_30
    ).all()

    income_30  = sum(t.amount for t in txns_30 if t.type == "income")
    expense_30 = sum(t.amount for t in txns_30 if t.type == "expense")
    savings_30 = income_30 - expense_30

    # Week over week
    txns_7 = [t for t in txns_30 if t.date >= since_7]
    expense_7 = sum(t.amount for t in txns_7 if t.type == "expense")

    return {
        "monthly_income":  round(income_30, 2),
        "monthly_expense": round(expense_30, 2),
        "monthly_savings": round(savings_30, 2),
        "savings_rate":    round((savings_30 / income_30 * 100) if income_30 > 0 else 0, 1),
        "weekly_expense":  round(expense_7, 2),
        "transaction_count": len(txns_30)
    }