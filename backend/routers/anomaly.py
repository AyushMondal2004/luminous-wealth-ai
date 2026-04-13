"""
Anomaly Detection router — real-time fraud + unusual spending detection
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import List

from models.database import get_db, Transaction, AnomalyAlert
from models.schemas import AnomalyResponse, AnomalyCheck
from models.ml.anomaly_detector import detect_anomaly
from services.claude_service import explain_anomaly

router = APIRouter()
DEMO_USER_ID = 1


@router.get("/alerts", response_model=List[AnomalyResponse])
def get_alerts(status: str = None, db: Session = Depends(get_db)):
    """Get all anomaly alerts, optionally filtered by status."""
    query = db.query(AnomalyAlert).filter(AnomalyAlert.user_id == DEMO_USER_ID)
    if status:
        query = query.filter(AnomalyAlert.status == status)
    return query.order_by(AnomalyAlert.detected_at.desc()).limit(20).all()


@router.post("/check")
def check_transaction(data: AnomalyCheck, db: Session = Depends(get_db)):
    """
    Check if a new transaction is anomalous.
    Called automatically when a transaction is added.
    """
    # Get historical transactions for context
    since = datetime.utcnow() - timedelta(days=90)
    history = db.query(Transaction).filter(
        Transaction.user_id == DEMO_USER_ID,
        Transaction.date >= since
    ).all()

    history_list = [
        {
            "amount": t.amount, "category": t.category,
            "type": t.type, "date": t.date.isoformat(),
            "merchant": t.merchant
        }
        for t in history
    ]

    txn_dict = {
        "amount": data.amount,
        "merchant": data.merchant,
        "location": data.location,
        "category": data.category or "Other",
        "date": datetime.utcnow().isoformat()
    }

    risk_score, is_anomaly, severity = detect_anomaly(txn_dict, history_list)

    if is_anomaly:
        # Get average for this category
        cat_txns = [t for t in history_list if t.get("category") == data.category]
        avg = sum(t["amount"] for t in cat_txns) / len(cat_txns) if cat_txns else data.amount

        # Get AI explanation
        try:
            ai_explanation = explain_anomaly(
                transaction=txn_dict,
                avg_amount=avg,
                user_history_summary=f"{len(history_list)} transactions in last 90 days",
                risk_score=risk_score
            )
        except Exception:
            ai_explanation = f"This transaction deviates significantly from your typical spending pattern. Risk score: {risk_score:.0f}/100."

        # Save alert
        alert = AnomalyAlert(
            user_id=DEMO_USER_ID,
            severity=severity,
            status="pending",
            title=f"Unusual {data.category or 'Transaction'}: {data.merchant}",
            description=f"${data.amount:,.2f} transaction flagged at {data.merchant}",
            ai_explanation=ai_explanation,
            risk_score=risk_score
        )
        db.add(alert)
        db.commit()
        db.refresh(alert)

        return {
            "is_anomaly": True,
            "risk_score": risk_score,
            "severity": severity,
            "alert_id": alert.id,
            "ai_explanation": ai_explanation
        }

    return {"is_anomaly": False, "risk_score": risk_score, "severity": severity}


@router.put("/{alert_id}/resolve")
def resolve_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.query(AnomalyAlert).filter(
        AnomalyAlert.id == alert_id,
        AnomalyAlert.user_id == DEMO_USER_ID
    ).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    alert.status = "resolved"
    alert.resolved_at = datetime.utcnow()
    db.commit()
    return {"message": "Alert resolved"}


@router.put("/{alert_id}/block")
def block_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.query(AnomalyAlert).filter(
        AnomalyAlert.id == alert_id,
        AnomalyAlert.user_id == DEMO_USER_ID
    ).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    alert.status = "blocked"
    alert.resolved_at = datetime.utcnow()
    db.commit()
    return {"message": "Transaction blocked"}


@router.get("/stats")
def anomaly_stats(db: Session = Depends(get_db)):
    alerts = db.query(AnomalyAlert).filter(
        AnomalyAlert.user_id == DEMO_USER_ID
    ).all()
    return {
        "total": len(alerts),
        "pending": sum(1 for a in alerts if a.status == "pending"),
        "resolved": sum(1 for a in alerts if a.status == "resolved"),
        "blocked": sum(1 for a in alerts if a.status == "blocked"),
        "critical": sum(1 for a in alerts if a.severity == "critical"),
        "high": sum(1 for a in alerts if a.severity == "high")
    }