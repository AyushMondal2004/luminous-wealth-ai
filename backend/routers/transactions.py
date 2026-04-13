"""
Transactions router — CRUD, CSV import, categorization
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy import func, extract
from typing import List, Optional
from datetime import datetime, timedelta
import pandas as pd
import io

from models.database import get_db, Transaction, User
from models.schemas import TransactionCreate, TransactionResponse, CategorySummary, MonthlySummary
from models.ml.categorizer import auto_categorize

router = APIRouter()

DEMO_USER_ID = 1  # Replace with JWT auth in production


def get_demo_user(db: Session) -> User:
    user = db.query(User).filter(User.id == DEMO_USER_ID).first()
    if not user:
        # Create demo user if none exists
        user = User(
            id=1, name="Alex Sterling", email="alex@luminous.io",
            hashed_password="demo", monthly_income=8000, monthly_budget=6000
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


@router.get("/", response_model=List[TransactionResponse])
def list_transactions(
    limit: int = 50,
    offset: int = 0,
    category: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Transaction).filter(Transaction.user_id == DEMO_USER_ID)
    if category:
        query = query.filter(Transaction.category == category)
    return query.order_by(Transaction.date.desc()).offset(offset).limit(limit).all()


@router.post("/", response_model=TransactionResponse, status_code=201)
def create_transaction(data: TransactionCreate, db: Session = Depends(get_db)):
    get_demo_user(db)

    # Auto-categorize if no category provided
    category = data.category or auto_categorize(data.merchant, data.description or "")

    txn = Transaction(
        user_id=DEMO_USER_ID,
        amount=data.amount,
        type=data.type,
        merchant=data.merchant,
        description=data.description,
        category=category,
        date=data.date or datetime.utcnow(),
        location=data.location,
        is_recurring=data.is_recurring
    )
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return txn


@router.post("/upload-csv")
async def upload_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """
    CSV format: date,merchant,amount,type,description
    """
    get_demo_user(db)
    contents = await file.read()
    df = pd.read_csv(io.StringIO(contents.decode("utf-8")))

    required_cols = {"date", "merchant", "amount"}
    if not required_cols.issubset(df.columns.str.lower()):
        raise HTTPException(status_code=400, detail=f"CSV must have columns: {required_cols}")

    created = 0
    for _, row in df.iterrows():
        category = auto_categorize(str(row.get("merchant", "")), str(row.get("description", "")))
        txn = Transaction(
            user_id=DEMO_USER_ID,
            amount=float(row["amount"]),
            type=str(row.get("type", "expense")),
            merchant=str(row["merchant"]),
            description=str(row.get("description", "")),
            category=category,
            date=pd.to_datetime(row["date"]),
        )
        db.add(txn)
        created += 1

    db.commit()
    return {"message": f"✅ Imported {created} transactions successfully"}


@router.get("/categories", response_model=List[CategorySummary])
def spending_by_category(days: int = 30, db: Session = Depends(get_db)):
    since = datetime.utcnow() - timedelta(days=days)
    results = (
        db.query(
            Transaction.category,
            func.sum(Transaction.amount).label("total"),
            func.count(Transaction.id).label("count")
        )
        .filter(Transaction.user_id == DEMO_USER_ID)
        .filter(Transaction.date >= since)
        .filter(Transaction.type == "expense")
        .group_by(Transaction.category)
        .all()
    )
    total_all = sum(r.total for r in results) or 1
    return [
        CategorySummary(
            category=r.category,
            total=round(r.total, 2),
            count=r.count,
            percentage=round((r.total / total_all) * 100, 1)
        )
        for r in results
    ]


@router.get("/monthly-summary", response_model=List[MonthlySummary])
def monthly_summary(months: int = 6, db: Session = Depends(get_db)):
    since = datetime.utcnow() - timedelta(days=months * 30)
    txns = (
        db.query(Transaction)
        .filter(Transaction.user_id == DEMO_USER_ID)
        .filter(Transaction.date >= since)
        .all()
    )

    from collections import defaultdict
    monthly: dict = defaultdict(lambda: {"income": 0, "expense": 0})
    for t in txns:
        key = t.date.strftime("%Y-%m")
        if t.type == "income":
            monthly[key]["income"] += t.amount
        else:
            monthly[key]["expense"] += t.amount

    summaries = []
    for month, data in sorted(monthly.items()):
        inc = data["income"]
        exp = data["expense"]
        net = inc - exp
        summaries.append(MonthlySummary(
            month=month,
            total_income=round(inc, 2),
            total_expense=round(exp, 2),
            net=round(net, 2),
            savings_rate=round((net / inc * 100) if inc > 0 else 0, 1)
        ))
    return summaries


@router.delete("/{txn_id}")
def delete_transaction(txn_id: int, db: Session = Depends(get_db)):
    txn = db.query(Transaction).filter(
        Transaction.id == txn_id,
        Transaction.user_id == DEMO_USER_ID
    ).first()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")
    db.delete(txn)
    db.commit()
    return {"message": "Deleted"}