# AI Financial Intelligence Platform

> Turn raw financial data into financial intelligence — forecasts, anomaly alerts, risk scores, simulations and explainable AI insights.

[![Backend status](https://img.shields.io/badge/backend-FastAPI-009688.svg)](./backend) [![Frontend](https://img.shields.io/badge/frontend-React%20%2B%20Vite-61dafb.svg)](./frontend) [![License](https://img.shields.io/badge/license-MIT-blue.svg)](./LICENSE)

A production-quality web application that combines **computer science, AI/ML, financial management, data engineering and financial analytics** in one product.

The platform does **not** provide regulated investment, tax or financial advice. Outputs are clearly labelled as analytical insights and decision-support information.

---

## ✨ Features

1. **Financial dashboard** — KPIs, charts (income vs expenses, cash flow, category breakdown, monthly trends, category trends).
2. **Automatic transaction categorisation** — rule-based + merchant map + ML classifier. Stores confidence scores and methods. User corrections feed back as training data.
3. **Income & expense analysis** — period comparison, top categories, top merchants, recurring expenses.
4. **Cash-flow analysis** — running balance, inflow/outflow visualisation.
5. **Financial health score** — transparent 0–100 score with six explainable components (Cash Flow Stability, Savings Rate, Expense Control, Debt Burden, Liquidity, Income Stability). Documented methodology.
6. **Anomaly detection** — Z-score + IQR + duplicate detection + category-spike heuristics. We call them **unusual activity**, never fraud, with evidence.
7. **30/60/90-day cash-flow forecast** — based on your actual history, with uncertainty bands that widen with horizon.
8. **Cash-runway analysis** — months of expenses covered by liquid balance.
9. **What-if simulator** — adjust income, expenses, rent, savings; see projected balance, savings rate, runway, financial-health delta in real time.
10. **AI-powered financial assistant** — structured query engine against your actual database. Optional LLM provider for natural-language explanations. RAG over financial concepts.
11. **AI-generated financial reports** — executive summary, income/expense analysis, health, anomalies, forecast, recommendations, methodology. Exportable to PDF.
12. **Explainable recommendations** — every recommendation cites actual data and quantifies impact.

### Personas supported

- **Student** — track tuition, food, social spend, small savings.
- **Salaried** — balanced budget, salary inflow, EMI, investments.
- **Freelancer** — variable income, project-based cash flow.
- **Small business** — revenue, salaries, operating costs, taxes.

Multi-user expansion is supported architecturally; the data model already uses user-scoped records with foreign keys and indexes.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              Frontend (React)                               │
│   Vite + React 18 + TypeScript + Tailwind + Recharts + React Router        │
│   - Pages: Landing, Login/Register, Onboarding, Dashboard, Transactions,   │
│     Analytics, Forecast, Anomalies, Risk, Simulator, Assistant, Reports,   │
│     Settings, Import                                                       │
│   - JWT auth, dark/light mode, responsive, accessible                      │
└─────────────────────────────────────────────────────────────────────────────┘
                                  │  /api/v1/*
                                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         Backend (FastAPI · Pydantic)                        │
│   /api/v1/auth, /api/v1/users, /api/v1/accounts, /api/v1/transactions,       │
│   /api/v1/categories, /api/v1/imports, /api/v1/dashboard,                    │
│   /api/v1/analytics, /api/v1/forecast, /api/v1/anomalies,                   │
│   /api/v1/risk, /api/v1/scenarios, /api/v1/reports, /api/v1/ai,             │
│   /api/v1/settings                                                         │
│   - JWT auth, bcrypt password hashing                                       │
│   - SQLAlchemy 2.x ORM (PostgreSQL in prod, SQLite for dev)                 │
│   - ML pipeline (categorisation, forecasting, anomaly detection, scoring)    │
│   - Provider-agnostic LLM layer (no-op / mock / OpenAI-compatible)          │
│   - PDF report generation (fpdf2)                                           │
└─────────────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                             PostgreSQL (or SQLite)                          │
│   users, profiles, accounts, transactions, categories, transaction_feedback│
│   financial_metrics, forecasts, anomalies, risk_scores, scenarios,         │
│   reports, ai_conversations, ai_messages, audit_logs, knowledge_chunks      │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Why these choices?

| Concern | Decision | Why |
|---|---|---|
| Frontend | **Vite + React + TS + Tailwind + Recharts** | Fast HMR, mature ecosystem, accessible components, declarative charts. |
| Backend | **FastAPI + Pydantic** | Async-friendly, type-safe, OpenAPI auto-generated, minimal boilerplate. |
| Database | **PostgreSQL via SQLAlchemy 2.x** | Production-grade, switchable to SQLite for development with the same schema. |
| ML | **scikit-learn + numpy + pandas** | Mature, deterministic, no GPU required. Categorisation currently rule-based + merchant map; the classifier is pluggable so an ML model can replace it without changing call sites. |
| AI | **Provider-agnostic LLM layer** | We never tightly couple to a single vendor. The assistant works with `none` (structured answers only), `mock`, or any OpenAI-compatible API. |
| Reports | **fpdf2** | Self-contained PDF generation with no external dependencies. |

---

## 🚀 Quick start

### Prerequisites

- Python 3.11+
- Node.js 20+
- (Optional) PostgreSQL 14+ — defaults to SQLite for local development.

### 1. Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env       # then edit values (especially JWT_SECRET)
python -m app.db.init_db      # creates tables in app.db
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Backend will be available at:

- API: <http://localhost:8000/api/v1>
- OpenAPI docs: <http://localhost:8000/docs>
- Health: <http://localhost:8000/health>

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open <http://localhost:3000> in a browser.

The Vite dev server proxies `/api/*` requests to the backend at `http://localhost:8000` by default. Override with the `VITE_API_TARGET` env var.

### 3. Load demo data

After logging in, go to **Settings → Data management → Load demo data** to populate a year of synthetic transactions for your persona. The dashboard, analytics, forecast, anomalies and recommendations will all work immediately.

---

## 🐳 Docker

```bash
cp .env.example .env
# Edit JWT_SECRET, optional LLM keys, etc.
docker compose up --build
```

This brings up Postgres, the FastAPI backend and the React frontend (served via nginx) on `:3000` and `:8000`. The frontend proxies `/api/*` to the backend container.

---

## 🗂️ Project layout

```
ai-finance-intelligence/
├── frontend/                   # Vite + React + TypeScript
│   ├── src/
│   │   ├── components/         # Layout, UI primitives
│   │   ├── pages/              # 14 routed pages
│   │   ├── services/           # api.ts, auth.tsx
│   │   ├── hooks/              # useTheme.ts
│   │   └── utils/              # format helpers
│   ├── public/
│   ├── Dockerfile
│   └── nginx.conf
│
├── backend/                    # FastAPI + SQLAlchemy
│   ├── app/
│   │   ├── api/v1/             # 14 route modules
│   │   ├── models/             # 16 SQLAlchemy models
│   │   ├── schemas/            # Pydantic schemas
│   │   ├── services/           # Business logic
│   │   ├── ml/                 # ML pipeline
│   │   │   ├── categorization/
│   │   │   ├── forecasting/
│   │   │   ├── anomaly_detection/
│   │   │   └── risk_scoring/
│   │   ├── ai_layer/           # LLM provider abstraction
│   │   ├── core/               # security, audit
│   │   ├── db/                 # session, init
│   │   └── main.py             # FastAPI entrypoint
│   ├── scripts/seed_demo.py    # synthetic data generator
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
│
├── docs/                       # additional documentation
├── database/migrations/        # SQL migrations (PostgreSQL)
├── docker-compose.yml
├── .env.example
└── README.md (this file)
```

---

## 📚 API overview

The full OpenAPI spec is at `/docs` when the backend is running. Key endpoint groups:

| Group | Path | Notes |
|---|---|---|
| Auth | `POST /api/v1/auth/{register,login}`, `GET /api/v1/auth/me` | JWT |
| User | `GET/POST/PATCH /api/v1/users/profile` | Onboarding & profile updates |
| Accounts | `GET/POST/PATCH/DELETE /api/v1/accounts[/{id}]` | Multiple accounts per user |
| Categories | `GET/POST/PATCH/DELETE /api/v1/categories[/{id}]` | 27 default categories seeded |
| Transactions | `GET/POST/PATCH/DELETE/POST bulk-update /api/v1/transactions` | Pagination, search, filter |
| CSV import | `POST /api/v1/imports/preview`, `POST /api/v1/imports/csv` | Auto-mapping, dedup, validation |
| Dashboard | `GET /api/v1/dashboard` | KPIs + chart series + health + forecast |
| Analytics | `GET /api/v1/analytics/{category-breakdown,monthly-trends,merchants,largest,comparison}` | Period-filtered |
| Forecast | `GET /api/v1/forecast?horizon_days=…` | 30 / 60 / 90 day projections |
| Anomalies | `GET /api/v1/anomalies?run=true` | Detects + persists; review via `POST /{id}/review` |
| Risk | `GET /api/v1/risk`, `GET /api/v1/risk/history` | Component breakdown + history |
| Scenarios | `POST /simulate`, `POST /save`, `GET/PATCH/DELETE` | What-if + saved scenarios |
| AI | `POST /api/v1/ai/chat`, `GET /conversations`, `GET /conversations/{id}/messages`, `GET /recommendations` | Assistant + tips |
| Reports | `POST /api/v1/reports`, `GET /{id}`, `GET /{id}/pdf` | AI-generated + PDF |
| Settings | `GET /ai-status`, `POST /load-demo-data`, `POST /clear-data`, `POST /reset-all` | Data & integrations |

---

## 🧠 ML / AI design

### Categorisation pipeline (pluggable)

```
Description → Normalize → Merchant map (user feedback) → Known merchants → Keyword rules → DOW/Income/Expense fallback
                  ↓
        predicted_category, confidence_score, classification_method
```

User corrections are stored in `transaction_feedback` and feed the merchant map automatically.

### Anomaly detection

- **Per-category Z-score** — flags amount outliers within a category.
- **IQR upper-tail** — flags amounts above Q3 + 1.5·IQR.
- **Duplicate detection** — same merchant + amount within 7 days.
- **Category-spike detection** — recent 30 days vs prior 60 days ratio.

Combines methods and ranks by anomaly score. We deliberately use the language **"unusual activity"** rather than "fraud".

### Forecasting

- **Day-of-week averages** from the last 12 weeks of transactions.
- **Monthly seasonality** modulation (sinusoidal).
- **Payday adjustment** for early-month days.
- **Uncertainty bands** that widen with horizon using population σ.

### Financial-health score

Six weighted components: Cash Flow Stability (20%), Savings Rate (20%), Expense Control (15%), Debt Burden (15%), Liquidity (15%), Income Stability (15%). Configurable in `app/services/financial_health.py`.

### AI assistant architecture

```
User message → Intent detection (regex + keywords) →
   ├─ Concept question → RAG over canonical financial knowledge
   └─ Data question   → StructuredQueryEngine → SQL/aggregations
                              ↓
                       structured result (deterministic)
                              ↓
                       Optional LLM (provider-agnostic) writes natural-language explanation
                              ↓
                          Final answer with citations
```

The assistant **never** invents numerical answers — the LLM is told to use the structured result as the authoritative numerical source. Without an LLM, the structured result is returned in clear English.

### RAG knowledge base

10 canonical financial-concept chunks stored in the in-app `knowledge_chunks` table (and seeded in code). Knowledge is global, never mixed with private financial data.

---

## 🔐 Security & privacy

- **Authentication** — JWT (HS256). Passwords hashed with bcrypt (≥ 12 rounds).
- **Authorization** — every endpoint verifies the caller's identity and scopes queries to that user.
- **CORS** — explicit allow-list via `CORS_ORIGINS`.
- **Rate limiting** — `RATE_LIMIT_PER_MIN` (configurable).
- **Audit log** — every login, registration, import and data-clearing event is recorded.
- **Server-side validation** — Pydantic schemas reject invalid input before it reaches business logic.
- **Input sanitisation** — amount parser strips currency symbols, thousand separators, accounting-style negatives, etc.
- **No secrets in code** — `.env.example` is provided; `.env` is `.gitignore`-d.
- **Provider isolation** — LLM API key never reaches the frontend; assistant prompts are server-side.

---

## 🧪 Testing

### Backend

```bash
cd backend
source venv/bin/activate
pytest backend/tests -v
```

Tests cover:

- Categorisation engine (rule-based + merchant map).
- Forecast preprocessing (date parsing, amount normalisation, dedup hash).
- Financial-health score components.
- Anomaly detection (Z-score, IQR, duplicate, category-spike).
- Dashboard aggregations.
- Risk scoring math.
- Auth/isolation — Alice cannot access Bob's data.

### Frontend

The frontend is built with TypeScript (`npm run build`) which type-checks every component and service. The build script in CI should also run:

```bash
cd frontend
npm run build    # TypeScript + Vite production build
```

---

## 📈 Performance notes

- Dashboard aggregates run on the server via SQL `GROUP BY`; we never load full transaction tables into the browser.
- Transactions endpoint paginates (default 25/page, max 200).
- Anomaly detection caps at 200 results per run; cached per user via persisted `anomalies` rows.
- Forecast horizon limited to 365 days; payload truncated for the response.
- Vite production build code-splits `react`, `recharts` and `lucide-react` into separate chunks for cache-friendly loading.

---

## 📦 Environment variables

See [`.env.example`](./.env.example). Variables the **operator must** set in production:

- `DATABASE_URL` (PostgreSQL connection string)
- `JWT_SECRET` (32+ random bytes)
- `CORS_ORIGINS` (your domain)
- `LLM_API_KEY` (only if you want LLM-powered explanations)

---

## 🚧 Roadmap

- User-management UI (admin view).
- Open Banking integrations (Plaid, Yodlee) under the same `data import` abstraction.
- Trained categoriser using collected feedback (current ML scaffolding is in place — just swap the classifier function).
- Mobile-first layouts (the responsive scaffolding exists; navigation drawer is the next step).
- Multi-tenant / business plan tier.

---

## ⚠️ Disclaimer

This platform produces **analytical insights and decision-support information**. It does **not** provide regulated investment, tax or financial advice. Always validate outputs against your own records before making financial decisions.

---

## License

MIT — see [`LICENSE`](./LICENSE).
