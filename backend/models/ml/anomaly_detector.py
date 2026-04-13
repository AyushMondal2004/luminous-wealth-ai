"""
Anomaly Detection — Isolation Forest
Detects unusual financial transactions based on historical patterns.
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import LabelEncoder
from typing import List, Tuple
import warnings
warnings.filterwarnings("ignore")

# Global model state (in production: save/load with joblib)
_model = None
_label_encoder = LabelEncoder()
_trained = False


CATEGORY_LIST = [
    "Food & Dining", "Housing", "Transportation", "Entertainment",
    "Shopping", "Healthcare", "Travel", "Utilities", "Education", "Other"
]
_label_encoder.fit(CATEGORY_LIST)


def _extract_features(txn: dict, historical_stats: dict) -> np.ndarray:
    """
    Extract numerical features from a transaction.
    Features: [amount, hour_of_day, day_of_week, category_encoded, amount_z_score]
    """
    from datetime import datetime

    date = txn.get("date")
    if isinstance(date, str):
        date = datetime.fromisoformat(date)
    elif date is None:
        date = datetime.utcnow()

    amount = float(txn.get("amount", 0))
    hour = date.hour
    dow = date.weekday()

    cat = txn.get("category", "Other")
    if cat not in CATEGORY_LIST:
        cat = "Other"
    cat_encoded = _label_encoder.transform([cat])[0]

    # Z-score relative to historical
    cat_mean = historical_stats.get(cat, {}).get("mean", amount)
    cat_std  = historical_stats.get(cat, {}).get("std", 1) or 1
    z_score  = (amount - cat_mean) / cat_std

    return np.array([[amount, hour, dow, cat_encoded, z_score]])


def train_model(transactions: List[dict]) -> None:
    """Train Isolation Forest on historical transactions."""
    global _model, _trained

    if len(transactions) < 10:
        return  # Not enough data

    from datetime import datetime
    rows = []
    for t in transactions:
        date = t.get("date")
        if isinstance(date, str):
            date = datetime.fromisoformat(date)
        elif date is None:
            date = datetime.utcnow()

        cat = t.get("category", "Other")
        if cat not in CATEGORY_LIST:
            cat = "Other"
        cat_enc = _label_encoder.transform([cat])[0]
        rows.append([
            float(t.get("amount", 0)),
            date.hour,
            date.weekday(),
            cat_enc,
            0  # z_score placeholder
        ])

    X = np.array(rows)

    _model = IsolationForest(
        n_estimators=100,
        contamination=0.05,  # Expect ~5% anomalies
        random_state=42
    )
    _model.fit(X)
    _trained = True


def compute_historical_stats(transactions: List[dict]) -> dict:
    """Compute per-category mean and std for z-score calculation."""
    stats = {}
    df = pd.DataFrame(transactions) if transactions else pd.DataFrame()

    if df.empty or "category" not in df.columns:
        return {}

    for cat in df["category"].unique():
        cat_amounts = df[df["category"] == cat]["amount"].astype(float)
        stats[cat] = {
            "mean": float(cat_amounts.mean()),
            "std":  float(cat_amounts.std() or 1),
            "max":  float(cat_amounts.max()),
            "count": int(len(cat_amounts))
        }
    return stats


def detect_anomaly(
    transaction: dict,
    historical_transactions: List[dict]
) -> Tuple[float, bool, str]:
    """
    Detect if a transaction is anomalous.
    
    Returns:
        (risk_score 0-100, is_anomaly bool, severity "low"|"medium"|"high"|"critical")
    """
    global _model, _trained

    # Train if not trained
    if not _trained and len(historical_transactions) >= 10:
        train_model(historical_transactions)

    historical_stats = compute_historical_stats(historical_transactions)
    features = _extract_features(transaction, historical_stats)

    # Rule-based checks
    amount = float(transaction.get("amount", 0))
    cat = transaction.get("category", "Other")
    cat_stats = historical_stats.get(cat, {})
    cat_mean = cat_stats.get("mean", amount)
    cat_std  = cat_stats.get("std", 1)

    risk_score = 0.0

    # Rule 1: Amount > 3 standard deviations
    if cat_std > 0:
        z = abs(amount - cat_mean) / cat_std
        if z > 3:
            risk_score += 40
        elif z > 2:
            risk_score += 20

    # Rule 2: Very large absolute amount
    if amount > 5000:
        risk_score += 25
    elif amount > 2000:
        risk_score += 10

    # Rule 3: Unknown/suspicious location
    location = str(transaction.get("location", "")).lower()
    suspicious_locations = ["nigeria", "anonymous", "unknown", "tor", "vpn"]
    if any(s in location for s in suspicious_locations):
        risk_score += 30

    # Rule 4: ML model score (if trained)
    if _trained and _model:
        score = _model.decision_function(features)[0]
        # Isolation Forest: negative = more anomalous, convert to risk contribution
        ml_risk = max(0, min(30, int(-score * 100)))
        risk_score += ml_risk

    risk_score = min(100, round(risk_score, 1))
    is_anomaly = risk_score >= 50

    if risk_score >= 80:
        severity = "critical"
    elif risk_score >= 60:
        severity = "high"
    elif risk_score >= 40:
        severity = "medium"
    else:
        severity = "low"

    return risk_score, is_anomaly, severity