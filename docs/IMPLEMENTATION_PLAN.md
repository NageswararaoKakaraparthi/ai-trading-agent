# Implementation Plan
**Project:** QuantAgent AI — AI-Powered Trading Decision Agent

---

## Phase 1: Project Scaffolding & Configuration
- **Deliverables:** Directory structure (`backend/app/{routes,agents,models,services,strategies,risk,utils}`, `backend/{datasets,saved_models,tests}`, `frontend/src/{components,pages,services}`), `backend/requirements.txt`, `backend/.env.example`, `.gitignore`.
- **Key Decisions:**
  - `pydantic-settings` (`config.py`) with `_resolve_relative_paths` validator so file paths always resolve relative to `backend/` regardless of working directory.
  - Strict separation of `.env` secrets from git history.

## Phase 2: Market Data, Technical Indicators & Risk Engine
- **Deliverables:** `market_data.py`, `indicators.py`, `risk_manager.py`.
- **Implementation Steps:**
  1. Build `yfinance` loader with MultiIndex flattening, schema validation, and local Yahoo CSV cache fallback.
  2. Implement SMA(20/50), EMA(12/26), Wilder RSI(14), MACD(12,26,9), Bollinger Bands(20,2), volume ratio, and 18 causal ML features.
  3. Implement deterministic risk controls (stop-loss, take-profit, position sizing, portfolio exposure cap, daily loss limit, no short selling).

## Phase 3: Machine Learning Model & AI Trading Agent
- **Deliverables:** `ml_model.py`, `trading_agent.py`.
- **Implementation Steps:**
  1. Build chronological 80/20 dataset builder with 5-day embargo gap across 6 NSE blue-chip stocks (`RELIANCE.NS`, `TCS.NS`, `INFY.NS`, `HDFCBANK.NS`, `ICICIBANK.NS`, `SBIN.NS`).
  2. Train and tune `RandomForestClassifier`, save `rf_trading_model.joblib` and `model_metrics.json`.
  3. Implement the 10-step `AITradingAgent.run_pipeline()` combining ML probabilities, technical score, risk gatekeeper, and `google-genai` explanation with model fallback + deterministic backup.

## Phase 4: Paper Trading Simulator & Backtesting Engine
- **Deliverables:** `paper_trading.py`, `backtester.py`, FastAPI routes (`market.py`, `agent.py`, `trading.py`, `analytics.py`, `main.py`).
- **Implementation Steps:**
  1. Build SQLite-backed virtual ledger initialized to ₹1,00,000 with transaction cost accounting and realized/unrealized PnL tracking.
  2. Implement leak-free historical backtester (`t` close signal $\rightarrow$ `t+1` open execution) with intraday stop-loss/take-profit, Sharpe ratio, max drawdown, and Buy & Hold benchmark.
  3. Wire all FastAPI routes and Pydantic request/response schemas (`schemas.py`).

## Phase 5: React Trading Terminal Frontend (8 Pages)
- **Deliverables:** Vite + Tailwind + Recharts SPA in `frontend/src/`.
- **Implementation Steps:**
  1. Build `Layout.jsx`, `SignalBadge.jsx`, and `api.js` client proxied via `/api` to FastAPI `:8000`.
  2. Implement all 8 interactive pages: Dashboard, Market Analysis, AI Trading Agent, Portfolio Management, Paper Trading, Backtesting, Model Performance, and Settings.

## Phase 6: Streamlit Cloud Edition & Documentation
- **Deliverables:** `streamlit_app.py`, `.streamlit/config.toml`, root `requirements.txt`, `README.md`, and `docs/`.
- **Implementation Steps:**
  1. Create `streamlit_app.py` mirroring all 8 pages with Plotly visualizations and `st.secrets` bridging for `streamlit.app`.
  2. Write PRD, TRD, Implementation Plan, Testing Strategy, and Deployment Plan.

## Phase 7: End-to-End Verification & Release
- **Deliverables:** Verified `pytest` suite, Vite production build, live FastAPI + React proxy checks, and Streamlit `AppTest` verification.
