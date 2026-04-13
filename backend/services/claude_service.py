"""
Claude AI service — all Anthropic API interactions
"""
import anthropic
from typing import List, Optional
from config.settings import settings

client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
MODEL = "claude-sonnet-4-20250514"


def get_financial_advice(
    income: float,
    expense_breakdown: dict,
    savings: float,
    goals: list,
    query: Optional[str] = None
) -> str:
    """Generate personalized financial advice."""

    categories_text = "\n".join(
        f"  - {cat}: ${amount:.2f}" for cat, amount in expense_breakdown.items()
    )
    goals_text = ", ".join(goals) if goals else "Not specified"

    prompt = f"""You are a professional financial advisor for a premium wealth management app called Luminous Wealth.

USER FINANCIAL DATA:
- Monthly Income: ${income:,.2f}
- Total Expenses This Month: ${sum(expense_breakdown.values()):,.2f}
- Expense Breakdown:
{categories_text}
- Current Savings This Month: ${savings:,.2f}
- Financial Goals: {goals_text}

TASK:
{f'Answer this specific question: {query}' if query else '''Provide a comprehensive financial analysis:
1. Identify the top 2-3 overspending areas
2. Give 3 specific, actionable ways to save more money
3. Recommend an ideal budget allocation (50/30/20 rule or customize)
4. Share one key insight about their financial health'''}

Keep your response:
- Concise but insightful (max 250 words)
- Use specific numbers and percentages
- Practical and actionable
- Friendly but professional tone
- Use bullet points where appropriate
"""

    message = client.messages.create(
        model=MODEL,
        max_tokens=600,
        messages=[{"role": "user", "content": prompt}]
    )
    return message.content[0].text


def explain_prediction(
    historical_data: dict,
    predictions: list,
    total_predicted: float
) -> str:
    """Explain ML spending predictions in plain English."""

    hist_text = "\n".join(f"  - {k}: ${v:.2f}" for k, v in historical_data.items())
    pred_text = "\n".join(
        f"  - {p['category']}: ${p['predicted_amount']:.2f} ({p['trend']})"
        for p in predictions
    )

    prompt = f"""You are an AI financial analyst. Explain the following spending forecast in simple, clear language.

HISTORICAL SPENDING (last 30 days):
{hist_text}

PREDICTED SPENDING (next 30 days):
{pred_text}
TOTAL PREDICTED: ${total_predicted:,.2f}

Explain in 3-4 sentences:
1. The overall trend (are they spending more or less?)
2. Which category is the biggest driver of change
3. One concrete action they can take to improve

Be direct and helpful. Avoid jargon."""

    message = client.messages.create(
        model=MODEL,
        max_tokens=300,
        messages=[{"role": "user", "content": prompt}]
    )
    return message.content[0].text


def explain_anomaly(
    transaction: dict,
    avg_amount: float,
    user_history_summary: str,
    risk_score: float
) -> str:
    """Generate AI explanation for a detected anomaly."""

    prompt = f"""You are a fraud detection and financial security expert.

SUSPICIOUS TRANSACTION:
- Amount: ${transaction.get('amount', 0):,.2f}
- Merchant: {transaction.get('merchant', 'Unknown')}
- Location: {transaction.get('location', 'Unknown')}
- Category: {transaction.get('category', 'Unknown')}

USER CONTEXT:
- Typical spend in this category: ${avg_amount:,.2f}
- History: {user_history_summary}
- Anomaly Risk Score: {risk_score:.0f}/100

Provide a clear explanation:
1. Why this transaction is suspicious (1-2 sentences)
2. Risk level: {"CRITICAL" if risk_score > 80 else "HIGH" if risk_score > 60 else "MEDIUM"}
3. Recommended action (1 sentence)

Keep it under 100 words. Be direct."""

    message = client.messages.create(
        model=MODEL,
        max_tokens=200,
        messages=[{"role": "user", "content": prompt}]
    )
    return message.content[0].text


def chat_with_advisor(
    message: str,
    financial_context: dict,
    chat_history: List[dict]
) -> str:
    """Multi-turn chat with the AI financial advisor."""

    system_prompt = f"""You are Obsidian, an elite AI financial advisor for Luminous Wealth — a premium financial intelligence platform.

USER'S CURRENT FINANCIAL SNAPSHOT:
- Monthly Income: ${financial_context.get('income', 0):,.2f}
- Monthly Budget: ${financial_context.get('budget', 0):,.2f}
- Total Spent This Month: ${financial_context.get('spent', 0):,.2f}
- Savings This Month: ${financial_context.get('savings', 0):,.2f}
- Top Spending Category: {financial_context.get('top_category', 'N/A')}

RULES:
- Always base answers on the user's actual financial data above
- Be concise (max 150 words unless asked for detail)
- Use specific numbers when relevant
- If you suggest an action, make it immediately actionable
- Maintain a sophisticated but friendly tone
- You can answer general finance questions too"""

    messages = chat_history[-10:] + [{"role": "user", "content": message}]

    response = client.messages.create(
        model=MODEL,
        max_tokens=400,
        system=system_prompt,
        messages=messages
    )
    return response.content[0].text


def generate_quick_insights(financial_summary: dict) -> List[str]:
    """Generate 3 quick AI insights for the dashboard."""

    prompt = f"""Based on this financial data, generate exactly 3 short, specific insights.

Data: {financial_summary}

Format your response as exactly 3 lines, each starting with an emoji:
💡 [insight 1]
⚠️ [insight 2]  
🎯 [insight 3]

Each insight must be under 15 words and reference a specific number or percentage."""

    message = client.messages.create(
        model=MODEL,
        max_tokens=150,
        messages=[{"role": "user", "content": prompt}]
    )
    text = message.content[0].text
    lines = [l.strip() for l in text.strip().split("\n") if l.strip()]
    return lines[:3]