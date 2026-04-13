"""
AI Advisor router — Claude-powered financial intelligence
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import List

from models.database import get_db, Transaction, User, Goal, ChatHistory
from models.schemas import (
    ChatRequest, ChatResponse, AnalysisRequest, FinancialAnalysis
)
from services.claude_service import (
    get_financial_advice, explain_prediction, chat_with_advisor,
    generate_quick_insights
)
from models.ml.predictor import predict_next_30_days

router = APIRouter()
DEMO_USER_ID = 1


def get_financial_context(db: Session) -> dict:
    """Build financial context for AI."""
    user = db.query(User).filter(User.id == DEMO_USER_ID).first()
    if not user:
        return {"income": 0, "budget": 6000, "spent": 0, "savings": 0, "top_category": "N/A"}

    since = datetime.utcnow() - timedelta(days=30)
    txns = db.query(Transaction).filter(
        Transaction.user_id == DEMO_USER_ID,
        Transaction.date >= since
    ).all()

    income = sum(t.amount for t in txns if t.type == "income")
    spent  = sum(t.amount for t in txns if t.type == "expense")

    # Category breakdown
    cat_totals: dict = {}
    for t in txns:
        if t.type == "expense":
            cat_totals[t.category] = cat_totals.get(t.category, 0) + t.amount

    top_cat = max(cat_totals, key=cat_totals.get) if cat_totals else "N/A"

    return {
        "income": user.monthly_income or income,
        "budget": user.monthly_budget,
        "spent": spent,
        "savings": max(0, (user.monthly_income or income) - spent),
        "top_category": top_cat,
        "expense_breakdown": cat_totals
    }


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest, db: Session = Depends(get_db)):
    """Multi-turn chat with Claude AI financial advisor."""
    context = get_financial_context(db) if request.include_financial_context else {}

    # Get last 10 messages for context
    history = db.query(ChatHistory).filter(
        ChatHistory.user_id == DEMO_USER_ID
    ).order_by(ChatHistory.created_at.desc()).limit(10).all()
    history_list = [{"role": h.role, "content": h.content} for h in reversed(history)]

    try:
        reply = chat_with_advisor(request.message, context, history_list)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI error: {str(e)}")

    # Save to history
    db.add(ChatHistory(user_id=DEMO_USER_ID, role="user", content=request.message))
    db.add(ChatHistory(user_id=DEMO_USER_ID, role="assistant", content=reply))
    db.commit()

    return ChatResponse(reply=reply, generated_at=datetime.utcnow())


@router.post("/analyze", response_model=FinancialAnalysis)
def full_analysis(request: AnalysisRequest, db: Session = Depends(get_db)):
    """Generate a comprehensive financial analysis using Claude."""
    context = get_financial_context(db)

    # Goals
    goals_list = db.query(Goal).filter(Goal.user_id == DEMO_USER_ID).all()
    goal_names = [g.name for g in goals_list]

    try:
        advice = get_financial_advice(
            income=context["income"],
            expense_breakdown=context["expense_breakdown"],
            savings=context["savings"],
            goals=goal_names
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI error: {str(e)}")

    # Health score: savings rate
    savings_rate = context["savings"] / max(context["income"], 1) * 100
    health_score = min(100, round(savings_rate * 2, 1))  # 50% savings = 100 score

    return FinancialAnalysis(
        summary=advice,
        overspending_areas=[
            cat for cat, amt in sorted(
                context["expense_breakdown"].items(), key=lambda x: -x[1]
            )[:3]
        ],
        savings_suggestions=[
            "Reduce top spending category by 15%",
            "Set up automatic savings transfer",
            "Review recurring subscriptions"
        ],
        budget_allocation={
            "Needs (50%)": context["income"] * 0.5,
            "Wants (30%)": context["income"] * 0.3,
            "Savings (20%)": context["income"] * 0.2
        },
        health_score=health_score
    )


@router.get("/quick-insights")
def quick_insights(db: Session = Depends(get_db)):
    """Generate 3 quick AI insights for the dashboard."""
    context = get_financial_context(db)
    try:
        insights = generate_quick_insights(context)
    except Exception as e:
        insights = [
            "💡 Connect your API key to unlock AI insights",
            "⚠️ Add transactions to get personalized analysis",
            "🎯 Set financial goals to track your progress"
        ]
    return {"insights": insights, "generated_at": datetime.utcnow()}


@router.get("/predict")
def predict_spending(db: Session = Depends(get_db)):
    """ML + AI: predict next 30 days spending."""
    txns = db.query(Transaction).filter(
        Transaction.user_id == DEMO_USER_ID,
        Transaction.date >= datetime.utcnow() - timedelta(days=90)
    ).all()

    txn_list = [
        {
            "amount": t.amount, "category": t.category,
            "type": t.type, "date": t.date.isoformat()
        }
        for t in txns
    ]

    predictions = predict_next_30_days(txn_list)
    total = sum(p["predicted_amount"] for p in predictions)

    # Get historical context
    hist = {}
    for t in txn_list:
        if t["type"] == "expense":
            hist[t["category"]] = hist.get(t["category"], 0) + t["amount"]

    try:
        explanation = explain_prediction(hist, predictions, total)
    except Exception:
        explanation = "Based on your historical patterns, your spending is projected to continue at its current pace."

    return {
        "predictions": predictions,
        "total_predicted": round(total, 2),
        "ai_explanation": explanation,
        "generated_at": datetime.utcnow()
    }