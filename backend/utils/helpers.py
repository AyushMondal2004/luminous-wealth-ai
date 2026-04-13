# utils/helpers.py
from datetime import datetime

def fmt_currency(amount: float) -> str:
    return f"${amount:,.2f}"

def pct(part: float, total: float) -> float:
    if total == 0:
        return 0.0
    return round((part / total) * 100, 1)

def month_label(dt: datetime) -> str:
    return dt.strftime("%b %Y")