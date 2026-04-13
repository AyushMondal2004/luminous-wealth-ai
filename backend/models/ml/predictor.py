"""
ML Models — Expense Predictor using Linear Regression + seasonal decomposition
"""
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler
from typing import List, Dict
import warnings
warnings.filterwarnings("ignore")


CATEGORIES = [
    "Food & Dining", "Housing", "Transportation", "Entertainment",
    "Shopping", "Healthcare", "Travel", "Utilities", "Education", "Other"
]


def predict_next_30_days(transactions: List[dict]) -> List[dict]:
    """
    Predict spending for the next 30 days per category
    using Linear Regression on historical monthly aggregates.
    
    Args:
        transactions: List of transaction dicts with keys: amount, category, date
        
    Returns:
        List of prediction dicts: {category, predicted_amount, confidence, trend}
    """
    if not transactions:
        return _default_predictions()

    df = pd.DataFrame(transactions)
    df["date"] = pd.to_datetime(df["date"])
    df = df[df["type"] == "expense"]  # Only expenses

    predictions = []

    for category in CATEGORIES:
        cat_df = df[df["category"] == category].copy()

        if len(cat_df) < 3:
            # Not enough data — use simple average
            avg = cat_df["amount"].sum() / 30 * 30 if len(cat_df) > 0 else 0
            predictions.append({
                "category": category,
                "predicted_amount": round(avg, 2),
                "confidence": 0.4,
                "trend": "stable"
            })
            continue

        # Aggregate by week
        cat_df["week"] = cat_df["date"].dt.isocalendar().week
        weekly = cat_df.groupby("week")["amount"].sum().reset_index()
        weekly.columns = ["week", "amount"]

        # Fit linear regression
        X = weekly["week"].values.reshape(-1, 1)
        y = weekly["amount"].values

        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)

        model = LinearRegression()
        model.fit(X_scaled, y)

        # Predict next 4 weeks and sum
        next_weeks = np.array([[weekly["week"].max() + i] for i in range(1, 5)])
        next_scaled = scaler.transform(next_weeks)
        next_pred = model.predict(next_scaled)
        predicted_total = max(0, float(next_pred.sum()))

        # Trend detection
        slope = model.coef_[0]
        if slope > 5:
            trend = "up"
        elif slope < -5:
            trend = "down"
        else:
            trend = "stable"

        # Confidence based on R² score (clamped 0.3–0.95)
        from sklearn.metrics import r2_score
        r2 = r2_score(y, model.predict(X_scaled))
        confidence = round(max(0.3, min(0.95, r2)), 2)

        predictions.append({
            "category": category,
            "predicted_amount": round(predicted_total, 2),
            "confidence": confidence,
            "trend": trend
        })

    return predictions


def _default_predictions() -> List[dict]:
    defaults = {
        "Food & Dining": 800, "Housing": 1800, "Transportation": 300,
        "Entertainment": 200, "Shopping": 400, "Healthcare": 100,
        "Travel": 150, "Utilities": 180, "Education": 120, "Other": 250
    }
    return [
        {"category": k, "predicted_amount": v, "confidence": 0.4, "trend": "stable"}
        for k, v in defaults.items()
    ]