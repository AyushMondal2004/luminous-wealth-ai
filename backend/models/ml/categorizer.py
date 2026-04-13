"""
Transaction Categorizer — Rule-based NLP with keyword matching
In production, replace with a fine-tuned text classification model.
"""
import re
from typing import Optional

# ─── Keyword → Category mapping ─────────────────────────────────────────────
CATEGORY_RULES = {
    "Food & Dining": [
        "restaurant", "cafe", "coffee", "starbucks", "mcdonalds", "kfc",
        "pizza", "burger", "sushi", "food", "dining", "eat", "lunch",
        "dinner", "breakfast", "bakery", "doordash", "ubereats", "zomato",
        "swiggy", "dominos", "subway", "chipotle", "taco", "noodle",
        "biryani", "hotel restaurant", "bar", "pub", "diner"
    ],
    "Housing": [
        "rent", "mortgage", "apartment", "landlord", "housing", "lease",
        "property tax", "maintenance", "repairs", "home depot", "ikea",
        "furniture", "cleaning", "plumber", "electrician"
    ],
    "Transportation": [
        "uber", "lyft", "ola", "taxi", "cab", "bus", "metro", "train",
        "flight", "airline", "airport", "fuel", "petrol", "gas station",
        "parking", "toll", "rapido", "auto", "rickshaw", "indigo", "spicejet"
    ],
    "Entertainment": [
        "netflix", "spotify", "amazon prime", "hulu", "disney", "youtube",
        "movie", "cinema", "theatre", "concert", "game", "steam", "ps5",
        "xbox", "gaming", "book", "kindle", "audible", "hotstar"
    ],
    "Shopping": [
        "amazon", "flipkart", "myntra", "ajio", "nykaa", "meesho", "ebay",
        "walmart", "target", "zara", "h&m", "apple store", "samsung",
        "electronics", "clothing", "shoes", "fashion", "gadget"
    ],
    "Healthcare": [
        "hospital", "doctor", "clinic", "pharmacy", "medical", "health",
        "dental", "dentist", "medicine", "lab", "test", "insurance health",
        "apollo", "fortis", "manipal", "medplus", "1mg", "netmeds"
    ],
    "Travel": [
        "hotel", "airbnb", "booking.com", "makemytrip", "goibibo",
        "holiday", "trip", "resort", "hostel", "travel", "visa",
        "passport", "tour", "vacation", "oyo", "treebo"
    ],
    "Utilities": [
        "electricity", "water", "gas bill", "internet", "wifi", "broadband",
        "jio", "airtel", "bsnl", "vodafone", "mobile bill", "recharge",
        "utility", "dtv", "tatasky", "dish tv", "cable"
    ],
    "Education": [
        "school", "college", "university", "course", "udemy", "coursera",
        "fee", "tuition", "books", "stationery", "exam", "certification",
        "coaching", "byju", "unacademy", "vedantu"
    ],
    "Investments": [
        "zerodha", "groww", "upstox", "mutual fund", "sip", "stock",
        "crypto", "bitcoin", "binance", "coinbase", "gold", "fd",
        "fixed deposit", "ppf", "nps", "insurance premium"
    ],
}


def auto_categorize(merchant: str, description: str = "") -> str:
    """
    Categorize a transaction by matching merchant/description keywords.
    
    Args:
        merchant: Merchant name
        description: Transaction description
        
    Returns:
        Category string
    """
    text = f"{merchant} {description}".lower()
    text = re.sub(r"[^a-z0-9\s&]", " ", text)

    best_category = "Other"
    best_score = 0

    for category, keywords in CATEGORY_RULES.items():
        score = sum(1 for kw in keywords if kw in text)
        if score > best_score:
            best_score = score
            best_category = category

    return best_category


def batch_categorize(transactions: list) -> list:
    """Categorize a batch of transactions."""
    for txn in transactions:
        if not txn.get("category") or txn["category"] == "Uncategorized":
            txn["category"] = auto_categorize(
                txn.get("merchant", ""),
                txn.get("description", "")
            )
    return transactions