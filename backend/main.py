"""
Luminous Wealth AI — FastAPI Backend
Main application entry point
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import uvicorn

from config.settings import settings
from models.database import init_db
from routers import transactions, analytics, ai_advisor, anomaly, goals, auth

app = FastAPI(
    title="Luminous Wealth AI API",
    description="AI-powered financial intelligence platform",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# ─── CORS ───────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Routers ────────────────────────────────────────────────────────────────
app.include_router(auth.router,         prefix="/auth",         tags=["Auth"])
app.include_router(transactions.router, prefix="/transactions",  tags=["Transactions"])
app.include_router(analytics.router,    prefix="/analytics",     tags=["Analytics"])
app.include_router(ai_advisor.router,   prefix="/ai",            tags=["AI Advisor"])
app.include_router(anomaly.router,      prefix="/anomaly",       tags=["Anomaly Detection"])
app.include_router(goals.router,        prefix="/goals",         tags=["Goals"])

# ─── Startup ────────────────────────────────────────────────────────────────
@app.on_event("startup")
async def startup():
    print("🚀 Luminous Wealth AI starting up...")
    init_db()
    print("✅ Database initialized")

@app.get("/", tags=["Health"])
async def root():
    return {
        "status": "online",
        "app": "Luminous Wealth AI",
        "version": "1.0.0",
        "docs": "/docs"
    }

@app.get("/health", tags=["Health"])
async def health():
    return {"status": "healthy"}

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG
    )