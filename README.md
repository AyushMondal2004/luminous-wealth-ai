# 💼 Luminous Wealth — AI Financial Intelligence Dashboard

> Full-stack AI-powered financial platform with Claude AI, ML models, anomaly detection, and a stunning dark glassmorphic UI.

---

## 🗂 Project Structure

```
luminous-wealth-ai/
├── backend/
│   ├── main.py                    # FastAPI entry point
│   ├── requirements.txt
│   ├── .env.example
│   ├── config/
│   │   └── settings.py
│   ├── routers/
│   │   ├── transactions.py
│   │   ├── analytics.py
│   │   ├── ai_advisor.py
│   │   ├── anomaly.py
│   │   ├── goals.py
│   │   └── auth.py
│   ├── models/
│   │   ├── database.py
│   │   ├── schemas.py
│   │   └── ml/
│   │       ├── predictor.py       # LSTM / Linear Regression
│   │       ├── anomaly_detector.py # Isolation Forest
│   │       └── categorizer.py     # NLP categorization
│   ├── services/
│   │   ├── claude_service.py      # Claude AI integration
│   │   └── data_pipeline.py      # Stitch AI workflow simulation
│   └── utils/
│       └── helpers.py
│
├── frontend/
│   ├── index.html                 # Dashboard
│   ├── analytics.html
│   ├── ai-chat.html
│   ├── goals.html
│   ├── alerts.html
│   ├── profile.html
│   ├── css/
│   │   └── design-system.css
│   └── js/
│       ├── app.js
│       ├── charts.js
│       ├── api.js
│       └── ai-chat.js
│
├── docker-compose.yml
├── Dockerfile
└── README.md
```

---

## ⚙️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | HTML5, Tailwind CSS, Vanilla JS, Chart.js |
| Backend | Python 3.11, FastAPI, Uvicorn |
| AI Layer | Claude claude-sonnet-4-20250514 (via Anthropic API) |
| ML Models | scikit-learn, pandas, numpy, statsmodels |
| Database | PostgreSQL + SQLAlchemy ORM |
| Auth | JWT + OAuth2 (Google) |
| Cache | Redis |
| Container | Docker + Docker Compose |
| Deploy | AWS EC2 / Railway / Render |

---

## 🚀 Quick Start (Local)

### 1. Clone & Setup
```bash
git clone https://github.com/yourname/luminous-wealth-ai
cd luminous-wealth-ai
```

### 2. Backend Setup
```bash
cd backend
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Copy env file
cp .env.example .env
# Edit .env with your API keys
```

### 3. Database Setup
```bash
# Start PostgreSQL (or use Docker)
docker run -d --name postgres \
  -e POSTGRES_PASSWORD=luminous123 \
  -e POSTGRES_DB=luminous_wealth \
  -p 5432:5432 postgres:15

# Run migrations
python -c "from models.database import init_db; init_db()"
```

### 4. Start Backend
```bash
uvicorn main:app --reload --port 8000
# API docs: http://localhost:8000/docs
```

### 5. Frontend
```bash
# Open frontend/index.html in browser
# OR use Live Server extension in VSCode
# OR run: python -m http.server 3000 (from frontend/ directory)
```

### 6. Full Stack with Docker
```bash
docker-compose up --build
# Frontend: http://localhost:3000
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

---

## 🔑 Environment Variables (.env)

```env
# Anthropic Claude AI
ANTHROPIC_API_KEY=sk-ant-...

# Database
DATABASE_URL=postgresql://postgres:luminous123@localhost:5432/luminous_wealth

# Redis
REDIS_URL=redis://localhost:6379

# JWT Secret
SECRET_KEY=your-super-secret-jwt-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440

# Google OAuth (optional)
GOOGLE_CLIENT_ID=your-google-client-id
GOOGLE_CLIENT_SECRET=your-google-client-secret

# App Config
APP_ENV=development
DEBUG=true
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8080
```

---

## 📡 API Endpoints

### Auth
- `POST /auth/register` — Register user
- `POST /auth/login` — Login (JWT)
- `GET /auth/me` — Current user

### Transactions
- `GET /transactions/` — List all
- `POST /transactions/` — Add transaction
- `POST /transactions/upload-csv` — Bulk CSV import
- `GET /transactions/categories` — Spending by category
- `GET /transactions/monthly-summary` — Monthly aggregation

### Analytics
- `GET /analytics/spending-trend` — Historical trend data
- `GET /analytics/heatmap` — Daily spending heatmap
- `GET /analytics/category-breakdown` — Pie chart data
- `GET /analytics/predict` — 30-day AI forecast

### AI Advisor
- `POST /ai/chat` — Chat with Claude AI advisor
- `POST /ai/analyze` — Full financial analysis
- `GET /ai/quick-insights` — Auto-generated insights

### Anomaly Detection
- `GET /anomaly/alerts` — All anomaly alerts
- `POST /anomaly/check` — Check a transaction
- `PUT /anomaly/{id}/resolve` — Mark as resolved

### Goals
- `GET /goals/` — All financial goals
- `POST /goals/` — Create goal
- `PUT /goals/{id}` — Update progress
- `DELETE /goals/{id}` — Delete goal

---

## 🧠 ML Models

### 1. Expense Predictor (Linear Regression / LSTM)
- Input: Last 90 days of transactions
- Output: Next 30-day predicted spend per category
- File: `backend/models/ml/predictor.py`

### 2. Anomaly Detector (Isolation Forest)
- Input: Transaction features (amount, time, location, category)
- Output: Anomaly score + classification
- File: `backend/models/ml/anomaly_detector.py`

### 3. Transaction Categorizer (NLP)
- Input: Transaction merchant name / description
- Output: Category (Food, Travel, Bills, Entertainment, etc.)
- File: `backend/models/ml/categorizer.py`

---

## 🚢 Deploy to Railway (Free)

```bash
# Install Railway CLI
npm install -g @railway/cli

# Login and deploy
railway login
railway init
railway up

# Set env vars
railway variables set ANTHROPIC_API_KEY=sk-ant-...
railway variables set DATABASE_URL=...
```

---

## 📋 License
MIT — Build freely, ship boldly.